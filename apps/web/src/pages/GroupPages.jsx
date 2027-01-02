import { useEffect, useState } from "react";
import UserAvatar from "../components/UserAvatar";
import { groupServiceApi, groupServiceIsLive } from "../api/groupServiceApi";
import { currentUser } from "../data/mockData";

function PageHeading({ eyebrow, title, description, action }) {
  return (
    <div className="page-heading">
      <div><p className="eyebrow">{eyebrow}</p><h1>{title}</h1><p className="subtitle">{description}</p></div>
      {action}
    </div>
  );
}

function Loading({ label = "Loading CircleUp data..." }) {
  return <div className="state-card" role="status">{label}</div>;
}

function ErrorMessage({ message }) {
  return message ? <p className="state-card state-card--error" role="alert">{message}</p> : null;
}

function GroupImage({ group, size = "medium" }) {
  return group.picture
    ? <img className={`group-image group-image--${size}`} src={group.picture} alt={`${group.name} profile`} />
    : <span className={`group-avatar group-avatar--${size}`} style={{ background: group.color }}>{group.name.charAt(0)}</span>;
}

function readImage(file, onLoad, onError) {
  if (!file) return;
  const reader = new FileReader();
  reader.onload = () => onLoad(reader.result);
  reader.onerror = () => onError("The selected image could not be read.");
  reader.readAsDataURL(file);
}

function GroupForm({ initial = {}, onSubmit, onCancel, submitLabel, canEditSettings = true }) {
  const [form, setForm] = useState({
    name: initial.name || "",
    description: initial.description || "",
    picture: initial.picture || null,
    capacity: initial.capacity || 50,
    settings: {
      membersCanInvite: initial.settings?.membersCanInvite ?? true,
      membersCanLeave: initial.settings?.membersCanLeave ?? true,
      membersCanEdit: initial.settings?.membersCanEdit ?? false,
    },
  });
  const [error, setError] = useState("");

  function submit(event) {
    event.preventDefault();
    if (!form.name.trim()) {
      setError("Please enter a group name.");
      return;
    }
    const capacity = Number(form.capacity);
    if (capacity < 1 || capacity > 50) {
      setError("Group capacity must be between 1 and 50.");
      return;
    }
    if (initial.members?.length && capacity < initial.members.length) {
      setError(`Capacity cannot be lower than the current ${initial.members.length} members.`);
      return;
    }
    setError("");
    onSubmit({ ...form, name: form.name.trim(), description: form.description.trim(), capacity });
  }

  return (
    <form className="panel group-form" onSubmit={submit}>
      <h2>{submitLabel === "Create Group" ? "Create a group" : "Edit group"}</h2>
      <ErrorMessage message={error} />
      <fieldset className="group-info-fieldset">
        <legend>Group Information</legend>
        <label htmlFor="group-name">Group Name <span className="required-text">(required)</span></label>
        <input id="group-name" value={form.name} onChange={(event) => setForm({ ...form, name: event.target.value })} required />
        <label htmlFor="group-description">Group Description <span className="optional-text">(optional)</span></label>
        <textarea id="group-description" value={form.description} onChange={(event) => setForm({ ...form, description: event.target.value })} />
        <span id="group-picture-description" className="field-label">
          Group Profile Image <span className="optional-text">(optional)</span>
        </span>
        <div className="group-picture-field">
          <GroupImage group={{ name: form.name || "Group", picture: form.picture, color: "#7463a8" }} />
          <label className="upload-button" htmlFor="group-picture">
            Choose profile image
            <input id="group-picture" type="file" accept="image/*" aria-describedby="group-picture-description" onChange={(event) =>
              readImage(event.target.files?.[0], (picture) => setForm({ ...form, picture }), setError)
            } />
          </label>
        </div>
      </fieldset>
      {canEditSettings && (
        <fieldset className="settings-fieldset">
          <legend>Group Rules</legend>
          <label htmlFor="group-capacity">Maximum Members <span className="field-help">(1-50, including owners)</span></label>
          <input id="group-capacity" type="number" min="1" max="50" value={form.capacity} onChange={(event) => setForm({ ...form, capacity: event.target.value })} required />
          {[
            ["membersCanInvite", "Allow Members to Send Invitations"],
            ["membersCanLeave", "Allow Members to Leave the Group"],
            ["membersCanEdit", "Allow Members to Edit Group Details"],
          ].map(([key, label]) => (
            <label className="settings-toggle" key={key}>
              <span>{label}</span>
              <input
                type="checkbox"
                role="switch"
                checked={form.settings[key]}
                aria-label={`${label}: ${form.settings[key] ? "On" : "Off"}`}
                onChange={(event) =>
                setForm({ ...form, settings: { ...form.settings, [key]: event.target.checked } })
                }
              />
              <span className="toggle-track" aria-hidden="true" />
              <span className="toggle-value" aria-hidden="true">{form.settings[key] ? "On" : "Off"}</span>
            </label>
          ))}
        </fieldset>
      )}
      <div className="form-actions">
        <button type="submit">{submitLabel}</button>
        <button className="secondary-button" type="button" onClick={onCancel}>Cancel</button>
      </div>
    </form>
  );
}

function MemberRow({ member, currentRole, onRole, onRemove, onOpenChat }) {
  const isCurrent = member.isCurrent || member.id === currentUser.id;
  const canManage = currentRole === "OWNER";
  const canPromote = canManage && !isCurrent && member.role === "MEMBER";
  const canDemote = canManage && !isCurrent && member.role === "OWNER";
  const canRemove = canManage && !isCurrent;

  return (
    <div className="member-row">
      <UserAvatar name={member.name} picture={member.picture} size="small" />
      <span><strong>{member.name}</strong><small>{member.role === "OWNER" ? "Owner" : "Member"}</small></span>
      <div className="member-actions">
        <button className="text-button" type="button" onClick={() => onOpenChat?.("direct", member.name)}>Message</button>
        {canPromote && <button className="text-button" type="button" onClick={() => onRole(member.id, "OWNER")}>Promote to Owner</button>}
        {canDemote && <button className="text-button" type="button" onClick={() => onRole(member.id, "MEMBER")}>Demote to Member</button>}
        {canRemove && <button className="text-button danger-text" type="button" onClick={() => onRemove(member.id)}>Remove Member</button>}
        {!canManage && <small className="action-help">Only owners can manage members.</small>}
        {isCurrent && <small className="action-help">You cannot self-remove or self-demote.</small>}
      </div>
    </div>
  );
}

function InvitationsPanel({ group, currentRole, onChange }) {
  const [query, setQuery] = useState("");
  const [email, setEmail] = useState("");
  const [users, setUsers] = useState([]);
  const [loading, setLoading] = useState(false);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const canInvite = currentRole === "OWNER" || group.settings.membersCanInvite;
  const invitations = group.invitations || [];

  useEffect(() => {
    if (!canInvite || groupServiceIsLive) return;
    let active = true;
    groupServiceApi.searchUsers(query)
      .then((result) => active && setUsers(result))
      .catch(() => active && setError("Registered users could not be loaded."))
      .finally(() => active && setLoading(false));
    return () => { active = false; };
  }, [query, canInvite]);

  async function invite(user) {
    setError("");
    setMessage("");
    try {
      await groupServiceApi.inviteUser(group.id, user.id);
      setMessage(`Invitation sent to ${user.name}.`);
      onChange();
    } catch (reason) {
      setError(reason.message || "The invitation could not be sent.");
    }
  }

  async function cancel(invitationId) {
    try {
      await groupServiceApi.cancelInvitation(invitationId);
      setMessage("Invitation cancelled.");
      onChange();
    } catch (reason) {
      setError(reason.message || "The invitation could not be cancelled.");
    }
  }

  async function inviteByEmail(event) {
    event.preventDefault();
    setError("");
    setMessage("");
    try {
      await groupServiceApi.inviteUser(group.id, email.trim());
      setMessage(`Invitation sent to ${email.trim()}.`);
      setEmail("");
      onChange();
    } catch (reason) {
      setError(reason.message || "The invitation could not be sent.");
    }
  }

  return (
    <section className="panel">
      <h2>Invitations</h2>
      {!canInvite && <p className="helper-copy">Only owners can invite users because members are not allowed to invite people.</p>}
      {canInvite && groupServiceIsLive && (
        <form onSubmit={inviteByEmail}>
          <label htmlFor="invite-email">Invite by email</label>
          <input id="invite-email" type="email" value={email} onChange={(event) => setEmail(event.target.value)} required />
          <button type="submit">Send Invitation</button>
        </form>
      )}
      {canInvite && !groupServiceIsLive && (
        <>
          <label htmlFor="invite-search">Search registered CircleUp users</label>
          <input id="invite-search" value={query} onChange={(event) => {
            setLoading(true);
            setQuery(event.target.value);
          }} placeholder="Search name or email" />
          {loading ? <Loading label="Searching users..." /> : (
            <div className="invite-user-list">
              {users.map((user) => (
                <div className="invite-user-row" key={user.id}>
                  <UserAvatar name={user.name} picture={user.picture} size="small" />
                  <span><strong>{user.name}</strong><small>{user.email}</small></span>
                  <button type="button" onClick={() => invite(user)}>Send Invitation</button>
                </div>
              ))}
              {!users.length && <p className="empty-copy">No matching registered users.</p>}
            </div>
          )}
        </>
      )}
      <ErrorMessage message={error} />
      {message && <p className="notice" role="status">{message}</p>}
      <h3>Pending invitations</h3>
      {groupServiceIsLive && <p className="helper-copy">Only invitations sent in this browser session are shown here.</p>}
      {invitations.filter((item) => item.status === "PENDING").length ? invitations
        .filter((item) => item.status === "PENDING")
        .map((invitation) => (
          <div className="invitation-row" key={invitation.id}>
            <span><strong>{invitation.userName || invitation.userId}</strong>{invitation.expiresAt && <small>Expires {new Date(invitation.expiresAt).toLocaleString()}</small>}</span>
            <button className="secondary-button" type="button" onClick={() => cancel(invitation.id)}>Cancel Invitation</button>
          </div>
        )) : <p className="empty-copy">No pending invitations.</p>}
    </section>
  );
}

function GroupDetails({ group, onBack, onRefresh, onDeleted, onOpenChat, detailsLoading, detailsError, onRetry }) {
  const [tab, setTab] = useState("overview");
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState("");
  const [error, setError] = useState("");
  const currentMember = group.members.find((member) => member.isCurrent || member.id === currentUser.id);
  const currentRole = currentMember?.role || "MEMBER";
  const canEdit = currentRole === "OWNER" || group.settings.membersCanEdit;
  const canLeave = currentRole === "OWNER" || group.settings.membersCanLeave;
  const detailTabs = ["overview", "members", "invitations"];
  if (currentRole === "OWNER" || canEdit) detailTabs.push("settings");

  async function run(action, success, refreshDetails = true) {
    setBusy(true);
    setError("");
    setMessage("");
    try {
      await action();
      setMessage(success);
      if (refreshDetails) onRefresh();
      return true;
    } catch (reason) {
      setError(reason.message || "The change could not be saved.");
      return false;
    } finally {
      setBusy(false);
    }
  }

  function confirmAction(action, text, success, after, refreshDetails = true) {
    if (window.confirm(text)) {
      run(action, success, refreshDetails).then((saved) => {
        if (saved && after) after();
      });
    }
  }

  async function saveEdit(data) {
    const changes = currentRole === "OWNER" ? data : {
      name: data.name, description: data.description, picture: data.picture,
    };
    const saved = await run(() => groupServiceApi.updateGroup(group.id, changes), "Group details saved.");
    if (saved) setTab("overview");
  }

  return (
    <>
      <PageHeading eyebrow="Group details" title={group.name} description={group.description}
        action={<button className="secondary-button" type="button" onClick={onBack}>Back to My Groups</button>} />
      {busy && <Loading label="Saving group changes..." />}
      {detailsLoading && <Loading label="Refreshing group details..." />}
      <ErrorMessage message={error} />
      <ErrorMessage message={detailsError} />
      {detailsError && <button className="secondary-button" type="button" onClick={onRetry}>Retry loading details</button>}
      {message && <p className="notice" role="status">{message}</p>}
      <div className="detail-tabs" role="tablist" aria-label="Group sections">
        {detailTabs.map((value) => (
          <button role="tab" aria-selected={tab === value} className={tab === value ? "tab-button tab-button--active" : "tab-button"} type="button" key={value} onClick={() => setTab(value)}>
            {value === "settings" && currentRole !== "OWNER" ? "Edit" : value[0].toUpperCase() + value.slice(1)}
          </button>
        ))}
      </div>
      {tab === "overview" && (
        <section className="panel group-overview">
          <GroupImage group={group} size="large" />
          <div><p className="eyebrow">Overview</p><h2>{group.name}</h2><p>{group.description || "No description yet."}</p></div>
          <dl className="profile-facts">
            <div><dt>Members</dt><dd>{group.members.length} / {group.capacity}</dd></div>
            <div><dt>Owners</dt><dd>{group.members.filter((member) => member.role === "OWNER").map((member) => member.name).join(", ")}</dd></div>
          </dl>
          <div className="form-actions">
            {canEdit && <button type="button" onClick={() => setTab("settings")}>Edit Group</button>}
            {!canEdit && <small className="action-help">This group does not allow members to edit details.</small>}
            <button type="button" onClick={() => onOpenChat?.("group", group.name)}>Open Group Chat</button>
            {currentRole === "OWNER" && <button className="danger-button" type="button" onClick={() =>
              confirmAction(
                () => groupServiceApi.deleteGroup(group.id),
                `Delete ${group.name}? This cannot be undone.`,
                "Group deleted.",
                onDeleted,
                false
              )
            }>Delete Group</button>}
            {canLeave
              ? <button className="secondary-button" type="button" onClick={() =>
                  confirmAction(() => groupServiceApi.leaveGroup(group.id), `Leave ${group.name}?`, "You left the group.", onDeleted, false)
                }>Leave Group</button>
              : <small className="action-help">This group does not allow members to leave.</small>}
          </div>
        </section>
      )}
      {tab === "members" && (
        <section className="panel">
          <h2>Members</h2>
          {group.members.map((member) => (
            <MemberRow key={member.id} member={member} currentRole={currentRole}
              onRole={(memberId, role) => confirmAction(
                () => groupServiceApi.changeMemberRole(group.id, memberId, role),
                role === "OWNER" ? "Promote this member to owner?" : "Demote this owner to member?",
                "Member role updated."
              )}
              onRemove={(memberId) => confirmAction(
                () => groupServiceApi.removeMember(group.id, memberId),
                "Remove this member from the group?",
                "Member removed."
              )}
              onOpenChat={onOpenChat} />
          ))}
        </section>
      )}
      {tab === "invitations" && <InvitationsPanel group={group} currentRole={currentRole} onChange={onRefresh} />}
      {tab === "settings" && (
        <GroupForm
          initial={group}
          submitLabel="Save"
          canEditSettings={currentRole === "OWNER"}
          onCancel={() => setTab("overview")}
          onSubmit={saveEdit}
        />
      )}
    </>
  );
}

export function GroupsPage({ onOpenChat }) {
  const [groups, setGroups] = useState([]);
  const [selected, setSelected] = useState(null);
  const [loading, setLoading] = useState(true);
  const [creating, setCreating] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [failedOpenId, setFailedOpenId] = useState(null);

  async function refresh(groupId = selected?.id) {
    setLoading(true);
    setError("");
    try {
      const result = await groupServiceApi.getGroups();
      setGroups(result);
      if (groupId) {
        const next = await groupServiceApi.getGroup(groupId);
        setSelected(next);
      }
    } catch (reason) {
      setError(reason.message || "Groups could not be loaded.");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    let active = true;
    groupServiceApi.getGroups()
      .then((result) => active && setGroups(result))
      .catch((reason) => active && setError(reason.message || "Groups could not be loaded."))
      .finally(() => active && setLoading(false));
    return () => { active = false; };
  }, []);

  async function create(data) {
    setError("");
    try {
      const group = await groupServiceApi.createGroup(data);
      setCreating(false);
      setNotice(`${group.name} was created.`);
      setSelected(group);
      await refresh(group.id);
    } catch (reason) {
      setError(reason.message || "The group could not be created.");
    }
  }

  async function openGroup(groupId) {
    setLoading(true);
    setError("");
    setFailedOpenId(null);
    try {
      setSelected(await groupServiceApi.getGroup(groupId));
    } catch (reason) {
      setFailedOpenId(groupId);
      setError(reason.message || "Group details could not be loaded.");
    } finally {
      setLoading(false);
    }
  }

  if (selected) return <GroupDetails
    group={selected}
    onBack={() => setSelected(null)}
    onRefresh={() => refresh(selected.id)}
    onDeleted={() => { setSelected(null); refresh(null); }}
    onOpenChat={onOpenChat}
    detailsLoading={loading}
    detailsError={error}
    onRetry={() => refresh(selected.id)}
  />;

  return (
    <>
      <PageHeading eyebrow="Groups" title="My Groups" description="Create and manage the CircleUp groups you belong to."
        action={<button type="button" onClick={() => setCreating(true)}>+ Create Group</button>} />
      {notice && <p className="notice" role="status">{notice}</p>}
      <ErrorMessage message={error} />
      {error && <button className="secondary-button" type="button" onClick={() =>
        failedOpenId ? openGroup(failedOpenId) : refresh(null)
      }>Retry</button>}
      {creating && <GroupForm submitLabel="Create Group" onCancel={() => setCreating(false)} onSubmit={create} />}
      {loading ? <Loading /> : groups.length ? (
        <div className="group-card-grid group-card-grid--list">
          {groups.map((group) => (
            <button className="group-card group-card--large" type="button" key={group.id} onClick={() => openGroup(group.id)}>
              <GroupImage group={group} />
              <span><strong>{group.name}</strong><small>{group.members.length} / {group.capacity} members</small></span>
              <p>{group.description}</p>
            </button>
          ))}
        </div>
      ) : !error ? <div className="state-card">You have not joined any groups yet. Create one to get started.</div> : null}
    </>
  );
}

export function MyInvitationsPage() {
  const [items, setItems] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  async function refresh() {
    setLoading(true);
    setError("");
    try {
      setItems(await groupServiceApi.getPersonalInvitations());
    } catch (reason) {
      setError(reason.message || "Invitations could not be loaded.");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    let active = true;
    groupServiceApi.getPersonalInvitations()
      .then((result) => active && setItems(result))
      .catch((reason) => active && setError(reason.message || "Invitations could not be loaded."))
      .finally(() => active && setLoading(false));
    return () => { active = false; };
  }, []);

  async function respond(invitation, status) {
    setError("");
    try {
      await groupServiceApi.respondToInvitation(invitation.id, status);
      setNotice(status === "ACCEPTED" ? `You joined ${invitation.groupName}.` : `You declined ${invitation.groupName}.`);
      await refresh();
    } catch (reason) {
      setError(reason.message || "The invitation response could not be saved.");
    }
  }

  return (
    <>
      <PageHeading eyebrow="Invitations" title="My Invitations" description="Review invitations from your CircleUp groups." />
      <ErrorMessage message={error} />
      {error && <button className="secondary-button" type="button" onClick={refresh}>Retry</button>}
      {notice && <p className="notice" role="status">{notice}</p>}
      {loading ? <Loading /> : items.length ? (
        <div className="invitation-page-list">
          {items.map((invitation) => {
            const expired = invitation.status === "PENDING" && invitation.expiresAt && new Date(invitation.expiresAt) < new Date();
            const status = expired ? "EXPIRED" : invitation.status;
            return (
              <article className="panel invitation-detail" key={invitation.id}>
                <div><p className="eyebrow">{status}</p><h2>{invitation.groupName}</h2><p>Invited by {invitation.invitedBy}</p>
                  {invitation.expiresAt && <small>Expires {new Date(invitation.expiresAt).toLocaleString()}</small>}</div>
                {status === "PENDING" && (!groupServiceIsLive || invitation.canRespond) ? (
                  <div className="form-actions">
                    <button type="button" onClick={() => respond(invitation, "ACCEPTED")}>Accept</button>
                    <button className="secondary-button" type="button" onClick={() => respond(invitation, "DECLINED")}>Decline</button>
                  </div>
                ) : <p className="helper-copy">{invitation.displayMessage || (status === "PENDING" ? "Waiting for approval." : `This invitation is ${status.toLowerCase()}.`)}</p>}
              </article>
            );
          })}
        </div>
      ) : !error ? <div className="state-card">No group invitations yet.</div> : null}
    </>
  );
}

export function ParentApprovalPage() {
  return groupServiceIsLive ? <LiveParentApprovalPage /> : <MockParentApprovalPage />;
}

function LiveParentApprovalPage() {
  const [items, setItems] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  async function refresh() {
    try {
      setItems(await groupServiceApi.getApprovalRequests());
    } catch (reason) {
      setError(reason.message || "Approval requests could not be loaded.");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    const timer = window.setTimeout(refresh, 0);
    return () => window.clearTimeout(timer);
  }, []);

  async function respond(id, decision) {
    setError("");
    try {
      await groupServiceApi.respondToApproval(id, decision);
      await refresh();
    } catch (reason) {
      setError(reason.message || "The approval could not be saved.");
    }
  }

  return <>
    <PageHeading eyebrow="Parent approval" title="Approval Requests" description="Review pending group invitations." />
    <ErrorMessage message={error} />
    {error && <button className="secondary-button" type="button" onClick={refresh}>Retry</button>}
    {loading ? <Loading /> : items.length ? items.map((item) => (
      <section className="panel" key={item.invitation_id}>
        <h2>{item.group_name}</h2><p>{item.child_email}</p>
        <div className="form-actions">
          <button type="button" onClick={() => respond(item.invitation_id, "approve")}>Approve</button>
          <button type="button" className="secondary-button" onClick={() => respond(item.invitation_id, "reject")}>Reject</button>
        </div>
      </section>
    )) : <div className="state-card">No pending approval requests.</div>}
  </>;
}

function MockParentApprovalPage() {
  const [approval, setApproval] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    groupServiceApi.getApproval()
      .then((result) => active && setApproval(result))
      .catch((reason) => active && setError(reason.message || "Approval status could not be loaded."))
      .finally(() => active && setLoading(false));
    return () => { active = false; };
  }, []);

  if (loading) return <Loading />;
  return (
    <>
      <PageHeading eyebrow="Parent approval" title="Approval Status" description="Review the backend status for actions that require parent approval." />
      <ErrorMessage message={error} />
      {approval ? (
        <section className={`panel approval-card approval-card--${approval.status.toLowerCase()}`}>
          <p className="eyebrow">Status: {approval.status}</p>
          <h2>{approval.action}</h2>
          <p>{approval.groupName}</p>
          {approval.status === "PENDING" && <p>This action is waiting for approval. The backend will update the status when a decision is received.</p>}
          {approval.status === "EXPIRED" && <p>This approval expired. The action was not completed.</p>}
          {approval.expiresAt && <p><strong>Expires:</strong> {new Date(approval.expiresAt).toLocaleString()} (48-hour approval window)</p>}
          {approval.approvalUrl && <a className="primary-link-button" href={approval.approvalUrl}>Open Approval Screen</a>}
        </section>
      ) : <div className="state-card">No parent approval request is available.</div>}
    </>
  );
}
