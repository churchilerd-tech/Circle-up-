import { getAccessToken } from "./authApi";

const baseUrl = (import.meta.env.VITE_GROUP_SERVICE_URL || "").replace(/\/$/, "");
let currentUserId = null;
const sentInvitations = new Map();

async function request(path, options = {}) {
  const token = getAccessToken();
  const response = await fetch(`${baseUrl}${path}`, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
      ...options.headers,
    },
  });
  const body = response.status === 204 ? null : await response.json().catch(() => null);
  if (!response.ok) {
    const detail = typeof body?.detail === "string" ? body.detail : body?.message;
    throw new Error(detail || `Group Service request failed (${response.status}).`);
  }
  return body;
}

const json = (method, data) => ({ method, body: JSON.stringify(data) });
const settingsPayload = (data) => ({
  max_members: Number(data.capacity),
  allow_member_invites: data.settings.membersCanInvite,
  allow_member_leave: data.settings.membersCanLeave,
  allow_member_edit_details: data.settings.membersCanEdit,
});

function invitation(item) {
  return {
    id: item.invitation_id,
    groupId: item.group_id,
    groupName: item.group_name || `Group ${item.group_id}`,
    userId: item.invitee_user_id,
    userName: item.invitee_email,
    invitedBy: item.invited_by_user_id == null ? "Unknown" : `User ${item.invited_by_user_id}`,
    status: String(item.invitation_status || "").toUpperCase(),
    canRespond: Boolean(item.can_respond),
    displayMessage: item.display_message,
    approvalStatus: item.parent_approval_status,
  };
}

async function getGroup(id) {
  const [group, settings] = await Promise.all([
    request(`/view-group/${id}`),
    request(`/groups/${id}/settings`),
  ]);
  return {
    id: group.group_id,
    name: group.group_name || `Group ${group.group_id}`,
    description: group.description || "",
    picture: group.profile_image_url || null,
    color: "#7463a8",
    capacity: settings.max_members,
    settings: {
      membersCanInvite: settings.allow_member_invites,
      membersCanLeave: settings.allow_member_leave,
      membersCanEdit: settings.allow_member_edit_details,
    },
    members: (group.members || []).map((member) => ({
      id: member.user_id,
      name: `User ${member.user_id}`,
      role: String(member.role || "MEMBER").toUpperCase(),
      isCurrent: member.user_id === currentUserId,
      status: "ACTIVE",
    })),
    invitations: [...sentInvitations.values()].filter((item) => item.groupId === group.group_id),
  };
}

export const liveGroupServiceApi = {
  async getGroups() {
    const result = await request("/my-groups");
    currentUserId = result.user_id;
    return Promise.all((result.groups || []).map((group) => getGroup(group.group_id)));
  },
  getGroup,
  async createGroup(data) {
    if (currentUserId == null) await this.getGroups();
    const result = await request("/create-group", json("POST", {
      group_name: data.name,
      created_by: currentUserId,
      description: data.description,
      profile_image_url: data.picture,
      ...settingsPayload(data),
    }));
    return getGroup(result.group_id);
  },
  async updateGroup(id, data) {
    await request(`/update-group/${id}`, json("PUT", {
      group_name: data.name,
      description: data.description,
      profile_image_url: data.picture,
    }));
    if (data.settings) {
      await request(`/groups/${id}/settings`, json("PUT", settingsPayload(data)));
    }
    return getGroup(id);
  },
  deleteGroup: (id) => request(`/delete-group/${id}`, { method: "DELETE" }),
  changeMemberRole: (id, memberId, role) => request(
    role === "OWNER" ? `/promote-member/${id}/${memberId}` : `/demote-owner/${id}/${memberId}`,
    { method: "PUT" },
  ),
  removeMember: (id, memberId) => request(`/remove-member/${id}/${memberId}`, { method: "DELETE" }),
  leaveGroup: (id) => request(`/leave-group/${id}`, { method: "DELETE" }),
  async inviteUser(groupId, email) {
    const result = await request("/send-invitation", json("POST", {
      group_id: groupId, invitee_email: email,
    }));
    const item = invitation(result);
    sentInvitations.set(item.id, item);
    return item;
  },
  async cancelInvitation(id) {
    const result = await request(`/cancel-invitation/${id}`, { method: "DELETE" });
    sentInvitations.delete(id);
    return result;
  },
  async getPersonalInvitations() {
    const result = await request("/received-invitations");
    return result.map(invitation);
  },
  respondToInvitation: (id, status) => request(
    `/invitations/${id}/${status === "ACCEPTED" ? "accept" : "decline"}`, { method: "POST" },
  ),
  getApprovalRequests: () => request("/parent-approval-requests"),
  respondToApproval: (id, decision) => request(
    `/parent-approval-requests/${id}?decision=${encodeURIComponent(decision)}`, { method: "POST" },
  ),
};
