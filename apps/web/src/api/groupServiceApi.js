import {
  currentUser,
  initialGroups,
  initialPersonalInvitations,
  initialRegisteredUsers,
  initialApproval,
} from "../data/mockData";

import { liveGroupServiceApi } from "./liveGroupServiceApi";

const storageKey = "circleup.groups";
const invitationKey = "circleup.groupInvitations";
const approvalKey = "circleup.parentApproval";
const serviceUrl = (import.meta.env.VITE_GROUP_SERVICE_URL || "").replace(/\/$/, "");

const wait = (milliseconds = 320) =>
  new Promise((resolve) => window.setTimeout(resolve, milliseconds));

function read(key, fallback) {
  try {
    const value = window.localStorage.getItem(key);
    return value ? JSON.parse(value) : fallback;
  } catch {
    window.localStorage.removeItem(key);
    return fallback;
  }
}

function write(key, value) {
  window.localStorage.setItem(key, JSON.stringify(value));
}

function clone(value) {
  return JSON.parse(JSON.stringify(value));
}

function mockGroups() {
  return read(storageKey, clone(initialGroups));
}

function mockInvitations() {
  return read(invitationKey, clone(initialPersonalInvitations));
}

function groupMember(group, userId = currentUser.id) {
  return group.members.find((member) => member.id === userId);
}

function normalizeGroup(group) {
  return {
    ...group,
    capacity: Number(group.capacity || 50),
    settings: {
      membersCanInvite: true,
      membersCanLeave: true,
      membersCanEdit: false,
      ...(group.settings || {}),
    },
  };
}

async function request(path, options = {}) {
  if (!serviceUrl) throw new Error("Group Service URL is not configured.");
  const response = await fetch(`${serviceUrl}${path}`, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...(options.headers || {}),
    },
  });
  if (!response.ok) {
    const body = await response.json().catch(() => null);
    throw new Error(body?.message || `Group Service request failed (${response.status}).`);
  }
  return response.status === 204 ? null : response.json();
}

const mockApi = {
  async getGroups() {
    await wait();
    return mockGroups();
  },
  async getGroup(groupId) {
    await wait();
    const group = mockGroups().find((item) => item.id === groupId);
    if (!group) throw new Error("Group not found.");
    const invitations = mockInvitations()
      .filter((item) => item.groupId === groupId)
      .map((item) => ({
        ...item,
        userName: initialRegisteredUsers.find((user) => user.id === item.userId)?.name || item.userId,
      }));
    return clone({ ...group, invitations });
  },
  async createGroup(data) {
    await wait();
    const groups = mockGroups();
    const group = normalizeGroup({
      id: `g-${Date.now()}`,
      name: data.name,
      description: data.description,
      picture: data.picture || null,
      color: "#7463a8",
      capacity: data.capacity,
      settings: data.settings,
      members: [{ id: currentUser.id, name: currentUser.name, role: "OWNER", status: "ACTIVE" }],
    });
    write(storageKey, [...groups, group]);
    return clone(group);
  },
  async updateGroup(groupId, data) {
    await wait();
    const groups = mockGroups();
    const index = groups.findIndex((item) => item.id === groupId);
    if (index < 0) throw new Error("Group not found.");
    const group = normalizeGroup({ ...groups[index], ...data });
    groups[index] = group;
    write(storageKey, groups);
    return clone(group);
  },
  async deleteGroup(groupId) {
    await wait();
    write(storageKey, mockGroups().filter((item) => item.id !== groupId));
  },
  async changeMemberRole(groupId, memberId, role) {
    await wait();
    const groups = mockGroups();
    const group = groups.find((item) => item.id === groupId);
    if (!group) throw new Error("Group not found.");
    if (memberId === currentUser.id) throw new Error("You cannot change your own role.");
    group.members = group.members.map((member) =>
      member.id === memberId ? { ...member, role } : member
    );
    write(storageKey, groups);
    return clone(group);
  },
  async removeMember(groupId, memberId) {
    await wait();
    const groups = mockGroups();
    const group = groups.find((item) => item.id === groupId);
    if (!group) throw new Error("Group not found.");
    if (memberId === currentUser.id) throw new Error("Use Leave Group to remove yourself.");
    group.members = group.members.filter((member) => member.id !== memberId);
    write(storageKey, groups);
    return clone(group);
  },
  async leaveGroup(groupId) {
    await wait();
    const groups = mockGroups();
    const group = groups.find((item) => item.id === groupId);
    if (!group) throw new Error("Group not found.");
    const owners = group.members.filter((member) => member.role === "OWNER");
    if (groupMember(group)?.role === "OWNER" && owners.length === 1) {
      throw new Error("The last owner cannot leave. Promote another owner first.");
    }
    group.members = group.members.filter((member) => member.id !== currentUser.id);
    write(storageKey, groups);
  },
  async searchUsers(query) {
    await wait(180);
    const term = query.trim().toLowerCase();
    return initialRegisteredUsers.filter((user) =>
      !term || user.name.toLowerCase().includes(term) || user.email.toLowerCase().includes(term)
    );
  },
  async inviteUser(groupId, userId) {
    await wait();
    const group = mockGroups().find((item) => item.id === groupId);
    if (!group) throw new Error("Group not found.");
    if (group.members.some((member) => member.id === userId)) {
      throw new Error("This user is already a member.");
    }
    const invitations = mockInvitations();
    if (invitations.some((item) => item.groupId === groupId && item.userId === userId && item.status === "PENDING")) {
      throw new Error("A pending invitation already exists.");
    }
    const invitation = {
      id: `pi-${Date.now()}`,
      groupId,
      groupName: group.name,
      userId,
      invitedBy: currentUser.name,
      status: "PENDING",
      expiresAt: new Date(Date.now() + 7 * 24 * 60 * 60 * 1000).toISOString(),
    };
    write(invitationKey, [...invitations, invitation]);
    return invitation;
  },
  async cancelInvitation(invitationId) {
    await wait();
    const invitations = mockInvitations();
    const invitation = invitations.find((item) => item.id === invitationId);
    if (!invitation) throw new Error("Invitation not found.");
    invitation.status = "CANCELLED";
    write(invitationKey, invitations);
    return clone(invitation);
  },
  async getPersonalInvitations() {
    await wait();
    return mockInvitations();
  },
  async respondToInvitation(invitationId, status) {
    await wait();
    const invitations = mockInvitations();
    const invitation = invitations.find((item) => item.id === invitationId);
    if (!invitation) throw new Error("Invitation not found.");
    invitation.status = status;
    write(invitationKey, invitations);
    return clone(invitation);
  },
  async getApproval() {
    await wait();
    return read(approvalKey, clone(initialApproval));
  },
};

const existingGroupServiceApi = {
  async getGroups() {
    return serviceUrl ? request("/api/groups") : mockApi.getGroups();
  },
  async getGroup(groupId) {
    return serviceUrl ? request(`/api/groups/${groupId}`) : mockApi.getGroup(groupId);
  },
  async createGroup(data) {
    return serviceUrl
      ? request("/api/groups", { method: "POST", body: JSON.stringify(data) })
      : mockApi.createGroup(data);
  },
  async updateGroup(groupId, data) {
    return serviceUrl
      ? request(`/api/groups/${groupId}`, { method: "PATCH", body: JSON.stringify(data) })
      : mockApi.updateGroup(groupId, data);
  },
  async deleteGroup(groupId) {
    return serviceUrl
      ? request(`/api/groups/${groupId}`, { method: "DELETE" })
      : mockApi.deleteGroup(groupId);
  },
  async changeMemberRole(groupId, memberId, role) {
    return serviceUrl
      ? request(`/api/groups/${groupId}/members/${memberId}/role`, {
          method: "PATCH",
          body: JSON.stringify({ role }),
        })
      : mockApi.changeMemberRole(groupId, memberId, role);
  },
  async removeMember(groupId, memberId) {
    return serviceUrl
      ? request(`/api/groups/${groupId}/members/${memberId}`, { method: "DELETE" })
      : mockApi.removeMember(groupId, memberId);
  },
  async leaveGroup(groupId) {
    return serviceUrl
      ? request(`/api/groups/${groupId}/leave`, { method: "POST" })
      : mockApi.leaveGroup(groupId);
  },
  async searchUsers(query) {
    return serviceUrl
      ? request(`/api/users/search?q=${encodeURIComponent(query)}`)
      : mockApi.searchUsers(query);
  },
  async inviteUser(groupId, userId) {
    return serviceUrl
      ? request(`/api/groups/${groupId}/invitations`, {
          method: "POST",
          body: JSON.stringify({ userId }),
        })
      : mockApi.inviteUser(groupId, userId);
  },
  async cancelInvitation(invitationId) {
    return serviceUrl
      ? request(`/api/group-invitations/${invitationId}/cancel`, { method: "POST" })
      : mockApi.cancelInvitation(invitationId);
  },
  async getPersonalInvitations() {
    return serviceUrl
      ? request("/api/users/me/group-invitations")
      : mockApi.getPersonalInvitations();
  },
  async respondToInvitation(invitationId, status) {
    return serviceUrl
      ? request(`/api/group-invitations/${invitationId}/response`, {
          method: "POST",
          body: JSON.stringify({ status }),
        })
      : mockApi.respondToInvitation(invitationId, status);
  },
  async getApproval() {
    return serviceUrl
      ? request("/api/users/me/parent-approval")
      : mockApi.getApproval();
  },
};

export const groupServiceApi = serviceUrl ? liveGroupServiceApi : existingGroupServiceApi;
export const groupServiceIsLive = Boolean(serviceUrl);
