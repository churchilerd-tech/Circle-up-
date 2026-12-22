import { useEffect, useState } from "react";
import { circleUpApi } from "../api/circleUpApi";

function useApi(loader) {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    loader()
      .then((result) => active && setData(result))
      .catch(() => active && setError("We couldn't load this page. Please try again."))
      .finally(() => active && setLoading(false));
    return () => {
      active = false;
    };
  }, [loader]);

  return { data, loading, error };
}

function Loading() {
  return <div className="state-card" role="status">Loading CircleUp data...</div>;
}

function ErrorState({ message }) {
  return <div className="state-card state-card--error" role="alert">{message}</div>;
}

function PageHeading({ eyebrow, title, description, action }) {
  return (
    <div className="page-heading">
      <div>
        <p className="eyebrow">{eyebrow}</p>
        <h1>{title}</h1>
        <p className="subtitle">{description}</p>
      </div>
      {action}
    </div>
  );
}

export function DashboardPage({ onNavigate }) {
  const { data, loading, error } = useApi(circleUpApi.getDashboard);

  if (loading) return <Loading />;
  if (error) return <ErrorState message={error} />;

  return (
    <>
      <PageHeading
        eyebrow="Welcome back"
        title="Good morning, Alex"
        description="Here is what your CircleUp groups have been up to."
        action={<button data-walkthrough="create-group" type="button" onClick={() => onNavigate("groups")}>+ Create group</button>}
      />
      <section className="dashboard-grid">
        <article className="panel panel--wide">
          <div className="panel-heading">
            <div><p className="eyebrow">Your circles</p><h2>Groups</h2></div>
            <button className="text-button" type="button" onClick={() => onNavigate("groups")}>View all</button>
          </div>
          <div className="group-card-grid">
            {data.groups.map((group) => (
              <button className="group-card" type="button" key={group.id} onClick={() => onNavigate("groups")}>
                <span className="group-avatar" style={{ background: group.color }}>{group.name.charAt(0)}</span>
                <strong>{group.name}</strong>
                <small>{group.members.length} members</small>
              </button>
            ))}
          </div>
        </article>

        <article className="panel">
          <p className="eyebrow">Pending</p>
          <h2>Invitations</h2>
          {data.invitations.length ? data.invitations.map((invite) => (
            <div className="invite-row" key={invite.id}>
              <div><strong>{invite.groupName}</strong><small>from {invite.invitedBy} · {invite.age}</small></div>
              <button className="text-button" type="button" onClick={() => onNavigate("groups")}>Review</button>
            </div>
          )) : <p className="empty-copy">No invitations right now.</p>}
        </article>

        <article className="panel panel--wide">
          <p className="eyebrow">Live updates</p>
          <h2>Recent activity</h2>
          <div className="activity-list">
            {data.activity.map((item) => (
              <div className="activity-row" key={item.id}>
                <span className="activity-dot" />
                <div><strong>{item.text}</strong><small>{item.time}</small></div>
              </div>
            ))}
          </div>
        </article>

        <article className="panel quick-panel">
          <p className="eyebrow">Quick actions</p>
          <h2>Jump back in</h2>
          <div className="quick-actions">
            <button type="button" onClick={() => onNavigate("photos")}>Upload photo</button>
            <button type="button" onClick={() => onNavigate("expenses")}>Add expense</button>
            <button type="button" onClick={() => onNavigate("events")}>Create event</button>
          </div>
        </article>
      </section>
    </>
  );
}

export function GroupsPage({ onOpenChat }) {
  const { data, loading, error } = useApi(circleUpApi.getGroups);
  const [localGroups, setLocalGroups] = useState(null);
  const [selectedId, setSelectedId] = useState("");
  const [showCreate, setShowCreate] = useState(false);
  const [groupName, setGroupName] = useState("");
  const [inviteEmail, setInviteEmail] = useState("");
  const [invitations, setInvitations] = useState([
    { id: "i-1", groupName: "Sunday Cyclists", invitedBy: "Sam Rivera" },
    { id: "i-2", groupName: "Apartment 4B", invitedBy: "Priya Shah" },
  ]);
  const [notice, setNotice] = useState("");

  if (loading) return <Loading />;
  if (error) return <ErrorState message={error} />;

  const groups = localGroups || data || [];
  const selected = groups.find((group) => group.id === selectedId) || groups[0];

  function createGroup(event) {
    event.preventDefault();
    const name = groupName.trim();
    if (!name) return;
    const group = {
      id: `g-${Date.now()}`,
      name,
      description: "A new CircleUp group.",
      color: "#4e9c80",
      members: [{ id: "u-you", name: "Alex Morgan", role: "OWNER", status: "ACTIVE" }],
    };
    setLocalGroups((current) => [...(current || data || []), group]);
    setSelectedId(group.id);
    setGroupName("");
    setShowCreate(false);
    setNotice(`${name} was created.`);
  }

  function inviteMember(event) {
    event.preventDefault();
    if (!inviteEmail.trim() || !selected) return;
    setNotice(`Invitation sent to ${inviteEmail.trim()}.`);
    setInviteEmail("");
  }

  function removeMember(memberId) {
    setLocalGroups((current) => (current || data || []).map((group) =>
      group.id === selectedId
        ? { ...group, members: group.members.filter((member) => member.id !== memberId) }
        : group
    ));
    setNotice("Member removed.");
  }

  function transferOwnership(memberId) {
    setLocalGroups((current) => (current || data || []).map((group) =>
      group.id === selectedId
        ? {
            ...group,
            members: group.members.map((member) => ({
              ...member,
              role: member.id === memberId ? "OWNER" : member.id === "u-you" ? "MEMBER" : member.role,
            })),
          }
        : group
    ));
    setNotice("Ownership transferred.");
  }

  function leaveGroup() {
    setLocalGroups((current) => (current || data || []).filter((group) => group.id !== selectedId));
    setSelectedId(groups.find((group) => group.id !== selectedId)?.id || "");
    setNotice("You left the group.");
  }

  return (
    <>
      <PageHeading
        eyebrow="Groups"
        title="Your circles"
        description="Manage members, invitations and group ownership."
        action={<button type="button" onClick={() => setShowCreate(true)}>+ Create group</button>}
      />
      {notice && <p className="notice" role="status">{notice}</p>}
      {showCreate && (
        <form className="inline-form panel" onSubmit={createGroup}>
          <label htmlFor="new-group-name">Group name</label>
          <input id="new-group-name" value={groupName} onChange={(event) => setGroupName(event.target.value)} placeholder="e.g. Saturday hikers" required />
          <button type="submit">Create group</button>
          <button className="secondary-button" type="button" onClick={() => setShowCreate(false)}>Cancel</button>
        </form>
      )}
      <div className="groups-layout">
        <section className="panel group-directory">
          <h2>Group list</h2>
          {groups.length ? groups.map((group) => (
            <button className={selectedId === group.id ? "group-list-item group-list-item--active" : "group-list-item"} type="button" key={group.id} onClick={() => setSelectedId(group.id)}>
              <span className="group-avatar" style={{ background: group.color }}>{group.name.charAt(0)}</span>
              <span><strong>{group.name}</strong><small>{group.members.length} members</small></span>
            </button>
          )) : <p className="empty-copy">Create a group to get started.</p>}
        </section>

        {selected && (
          <section className="panel group-detail">
            <div className="panel-heading">
              <div><p className="eyebrow">Group details</p><h2>{selected.name}</h2><p>{selected.description}</p></div>
              <div className="group-detail-actions">
                <button data-walkthrough="open-group-chat" type="button" onClick={() => onOpenChat?.("group", selected.name)}>Open Group Chat</button>
                <button className="danger-button" type="button" onClick={leaveGroup}>Leave group</button>
              </div>
            </div>
            <h3>Members</h3>
            <div className="member-table">
              {selected.members.map((member) => (
                <div className="member-row" key={member.id}>
                  <span className="member-avatar">{member.name.charAt(0)}</span>
                  <span><strong>{member.name}</strong><small>{member.role === "OWNER" ? "Owner" : "Member"}</small></span>
                  {member.id !== "u-you" && (
                    <span className="member-actions">
                      <button data-walkthrough="member-message" className="text-button" type="button" onClick={() => onOpenChat?.("direct", member.name)}>Message</button>
                      {member.role !== "OWNER" && (
                        <>
                          <button className="text-button" type="button" onClick={() => transferOwnership(member.id)}>Make owner</button>
                          <button className="text-button danger-text" type="button" onClick={() => removeMember(member.id)}>Remove</button>
                        </>
                      )}
                    </span>
                  )}
                </div>
              ))}
            </div>
            <form className="invite-form" onSubmit={inviteMember}>
              <label htmlFor="invite-email">Invite a member</label>
              <div><input id="invite-email" type="email" value={inviteEmail} onChange={(event) => setInviteEmail(event.target.value)} placeholder="friend@example.com" required /><button type="submit">Send invite</button></div>
            </form>
          </section>
        )}

        <section className="panel invitations-panel">
          <h2>Invitations</h2>
          {invitations.length ? invitations.map((invite) => (
            <div className="invitation-card" key={invite.id}>
              <strong>{invite.groupName}</strong><small>Invited by {invite.invitedBy}</small>
              <div>
                <button type="button" onClick={() => { setInvitations((items) => items.filter((item) => item.id !== invite.id)); setNotice(`Joined ${invite.groupName}.`); }}>Accept</button>
                <button className="secondary-button" type="button" onClick={() => setInvitations((items) => items.filter((item) => item.id !== invite.id))}>Decline</button>
              </div>
            </div>
          )) : <p className="empty-copy">No pending invitations.</p>}
        </section>
      </div>
    </>
  );
}

export function PhotosPage() {
  const { data, loading, error } = useApi(circleUpApi.getPhotos);
  const [localPhotos, setLocalPhotos] = useState(null);
  const [notice, setNotice] = useState("");

  if (loading) return <Loading />;
  if (error) return <ErrorState message={error} />;
  const photos = localPhotos || data || [];

  function upload(event) {
    const files = Array.from(event.target.files || []);
    if (!files.length) return;
    files.forEach((file) => {
      const reader = new FileReader();
      reader.onload = () => setLocalPhotos((items) => [
        ...(items || data || []),
        { id: `p-${Date.now()}-${file.name}`, name: file.name, url: reader.result, by: "You", date: "Just now" },
      ]);
      reader.readAsDataURL(file);
    });
    setNotice(`${files.length} photo${files.length > 1 ? "s" : ""} added to the preview.`);
  }

  return (
    <>
      <PageHeading eyebrow="Photos" title="Shared album" description="A group album for the moments worth keeping." action={<label data-walkthrough="upload-photos" className="upload-button" htmlFor="photo-upload">+ Upload photos<input id="photo-upload" type="file" accept="image/*" multiple onChange={upload} /></label>} />
      {notice && <p className="notice" role="status">{notice}</p>}
      {photos.length ? (
        <div className="photo-grid">
          {photos.map((photo) => (
            <article className="photo-card" key={photo.id}>
              <img src={photo.url} alt={photo.name} />
              <div><strong>{photo.name}</strong><small>{photo.by} · {photo.date}</small></div>
              <a className="download-link" href={photo.url} download={photo.name}>Download</a>
            </article>
          ))}
        </div>
      ) : <div className="state-card">No photos yet. Upload the first one.</div>}
    </>
  );
}

export function ExpensesPage() {
  const { data, loading, error } = useApi(circleUpApi.getExpenses);
  const [localExpenses, setLocalExpenses] = useState(null);
  const [showForm, setShowForm] = useState(false);
  const [title, setTitle] = useState("");
  const [amount, setAmount] = useState("");
  const [split, setSplit] = useState("equal");
  const [notice, setNotice] = useState("");

  if (loading) return <Loading />;
  if (error) return <ErrorState message={error} />;
  const expenses = localExpenses || data || [];

  function addExpense(event) {
    event.preventDefault();
    const numericAmount = Number(amount);
    if (!title.trim() || numericAmount <= 0) return;
    setLocalExpenses((items) => [
      ...(items || data || []),
      { id: `e-${Date.now()}`, title: title.trim(), amount: numericAmount, paidBy: "You", split, settled: false },
    ]);
    setTitle("");
    setAmount("");
    setShowForm(false);
    setNotice("Expense added.");
  }

  const unsettled = expenses.filter((expense) => !expense.settled);
  const total = unsettled.reduce((sum, expense) => sum + expense.amount, 0);

  return (
    <>
      <PageHeading eyebrow="Expenses" title="Shared expenses" description="Split costs clearly and keep balances up to date." action={<button data-walkthrough="add-expense" type="button" onClick={() => setShowForm((open) => !open)}>+ Add expense</button>} />
      {notice && <p className="notice" role="status">{notice}</p>}
      {showForm && (
        <form className="panel expense-form" onSubmit={addExpense}>
          <label htmlFor="expense-title">Description</label>
          <input id="expense-title" value={title} onChange={(event) => setTitle(event.target.value)} placeholder="Dinner, taxi, tickets..." required />
          <label htmlFor="expense-amount">Amount</label>
          <input id="expense-amount" type="number" min="0.01" step="0.01" value={amount} onChange={(event) => setAmount(event.target.value)} required />
          <label htmlFor="expense-split">Split method</label>
          <select id="expense-split" value={split} onChange={(event) => setSplit(event.target.value)}>
            <option value="equal">Equal split</option>
            <option value="amount">Split by amount</option>
            <option value="percentage">Split by percentage</option>
          </select>
          <button type="submit">Save expense</button>
        </form>
      )}
      <div className="summary-cards">
        <article className="summary-card"><small>Unsettled total</small><strong>${total.toFixed(2)}</strong></article>
        <article className="summary-card"><small>You are owed</small><strong>$86.40</strong></article>
        <article className="summary-card"><small>You owe</small><strong>$31.25</strong></article>
      </div>
      <div className="expense-layout">
        <section className="panel">
          <h2>Expenses</h2>
          {expenses.length ? expenses.map((expense) => (
            <div className="expense-row" key={expense.id}>
              <span className="expense-icon">$</span>
              <span><strong>{expense.title}</strong><small>Paid by {expense.paidBy} · {expense.split} split</small></span>
              <strong>${expense.amount.toFixed(2)}</strong>
              <button className={expense.settled ? "settled-button" : "text-button"} type="button" onClick={() => setLocalExpenses((items) => (items || data || []).map((item) => item.id === expense.id ? { ...item, settled: true } : item))}>
                {expense.settled ? "Settled" : "Mark settled"}
              </button>
            </div>
          )) : <p className="empty-copy">No expenses yet.</p>}
        </section>
        <section className="panel">
          <h2>Balances & debts</h2>
          <div className="debt-row"><span>Asha Patel</span><strong className="positive">+$42.15</strong></div>
          <div className="debt-row"><span>Ravi Singh</span><strong className="negative">-$18.40</strong></div>
          <div className="debt-row"><span>Jordan Lee</span><strong className="negative">-$12.85</strong></div>
          <p className="helper-copy">Suggested settlement: Pay Ravi Singh $18.40.</p>
        </section>
      </div>
    </>
  );
}

export function EventsPage() {
  const { data, loading, error } = useApi(circleUpApi.getEvents);
  const [localEvents, setLocalEvents] = useState(null);
  const [showForm, setShowForm] = useState(false);
  const [form, setForm] = useState({ title: "", date: "", time: "", place: "" });
  const [notice, setNotice] = useState("");

  if (loading) return <Loading />;
  if (error) return <ErrorState message={error} />;
  const events = localEvents || data || [];

  function createEvent(event) {
    event.preventDefault();
    setLocalEvents((items) => [...(items || data || []), { id: `ev-${Date.now()}`, ...form, rsvp: "maybe" }]);
    setForm({ title: "", date: "", time: "", place: "" });
    setShowForm(false);
    setNotice("Event created.");
  }

  function setRsvp(id, rsvp) {
    setLocalEvents((items) => (items || data || []).map((item) => item.id === id ? { ...item, rsvp } : item));
  }

  return (
    <>
      <PageHeading eyebrow="Events" title="Upcoming plans" description="Plan together and keep everyone in the loop." action={<button type="button" onClick={() => setShowForm((open) => !open)}>+ Create event</button>} />
      {notice && <p className="notice" role="status">{notice}</p>}
      {showForm && (
        <form className="panel event-form" onSubmit={createEvent}>
          <label htmlFor="event-title">Event name</label><input id="event-title" value={form.title} onChange={(event) => setForm({ ...form, title: event.target.value })} required />
          <label htmlFor="event-date">Date</label><input id="event-date" type="date" value={form.date} onChange={(event) => setForm({ ...form, date: event.target.value })} required />
          <label htmlFor="event-time">Time</label><input id="event-time" type="time" value={form.time} onChange={(event) => setForm({ ...form, time: event.target.value })} required />
          <label htmlFor="event-place">Place</label><input id="event-place" value={form.place} onChange={(event) => setForm({ ...form, place: event.target.value })} required />
          <button type="submit">Create event</button>
        </form>
      )}
      <div className="event-grid">
        {events.length ? events.map((event) => (
          <article className="panel event-card" key={event.id}>
            <div className="event-date"><strong>{new Date(`${event.date}T12:00:00`).toLocaleDateString("en-US", { month: "short" })}</strong><span>{new Date(`${event.date}T12:00:00`).getDate()}</span></div>
            <div className="event-content">
              <h2>{event.title}</h2>
              <p>{event.time} · {event.place}</p>
              <div className="rsvp-buttons">
                {["yes", "no", "maybe"].map((value) => <button data-walkthrough={value === "yes" ? "rsvp" : undefined} className={event.rsvp === value ? "rsvp-active" : "secondary-button"} type="button" key={value} onClick={() => setRsvp(event.id, value)}>{value === "yes" ? "Yes" : value === "no" ? "No" : "Maybe"}</button>)}
              </div>
              <button className="text-button" type="button" onClick={() => setNotice(`Reminder set for ${event.title}.`)}>Set reminder</button>
            </div>
          </article>
        )) : <div className="state-card">No upcoming events.</div>}
      </div>
    </>
  );
}

export function LocationPage() {
  const [temporary, setTemporary] = useState(false);
  const [oneTimeSent, setOneTimeSent] = useState(false);
  const [notice, setNotice] = useState("");

  return (
    <>
      <PageHeading eyebrow="Location" title="Group map" description="Coordinate meetups with clear, temporary sharing." />
      <div className="simulation-banner">Demo interface: live location data is simulated.</div>
      {notice && <p className="notice" role="status">{notice}</p>}
      <div className="location-layout">
        <section className="map-panel" aria-label="Simulated group map">
          <div className="map-road map-road--one" /><div className="map-road map-road--two" />
          <span className="map-pin map-pin--you">You</span>
          <span className="map-pin map-pin--asha">Asha</span>
          <span className="map-pin map-pin--ravi">Ravi</span>
          <span className="map-label">Downtown meetup area</span>
        </section>
        <section data-walkthrough="location-controls" className="panel location-controls">
          <h2>Sharing controls</h2>
          <p className="status-line"><span className={temporary ? "status-dot status-dot--active" : "status-dot"} />{temporary ? "Temporary sharing is active" : "Location sharing is off"}</p>
          <button type="button" onClick={() => { setOneTimeSent(true); setNotice("One-time location shared with Weekend Friends."); }}>Share one-time location</button>
          <button className={temporary ? "danger-button" : "secondary-button"} type="button" onClick={() => { setTemporary((active) => !active); setNotice(temporary ? "Temporary sharing stopped." : "Temporary sharing started for 30 minutes."); }}>{temporary ? "Stop temporary sharing" : "Start temporary sharing"}</button>
          {oneTimeSent && <p className="helper-copy">One-time location sent successfully.</p>}
        </section>
      </div>
    </>
  );
}

export function CallsPage() {
  const [joined, setJoined] = useState(false);
  const [muted, setMuted] = useState(false);
  const [camera, setCamera] = useState(true);
  const [notice, setNotice] = useState("");

  return (
    <>
      <PageHeading eyebrow="Calls" title="Group call" description="A simulated audio and video call interface." />
      <div className="simulation-banner">Demo interface: audio and video connections are simulated.</div>
      {notice && <p className="notice" role="status">{notice}</p>}
      <div className="call-layout">
        <section className="call-stage">
          <div className="call-grid">
            {["You", "Asha", "Ravi", "Jordan"].map((name, index) => (
              <div className={index === 0 && !camera ? "call-tile call-tile--off" : "call-tile"} key={name}>
                <span className="call-avatar">{name.charAt(0)}</span><strong>{name}</strong>
              </div>
            ))}
          </div>
          <div className="call-controls">
            <button className={muted ? "control-active" : ""} type="button" onClick={() => setMuted((value) => !value)}>{muted ? "Unmute" : "Mute"}</button>
            <button className={!camera ? "control-active" : ""} type="button" onClick={() => setCamera((value) => !value)}>{camera ? "Camera off" : "Camera on"}</button>
            {joined ? <button className="danger-button" type="button" onClick={() => { setJoined(false); setNotice("You left the call."); }}>Leave call</button> : <button data-walkthrough="join-call" type="button" onClick={() => { setJoined(true); setNotice("You joined the simulated call."); }}>Join call</button>}
          </div>
        </section>
        <aside className="panel participants-panel">
          <h2>Participants</h2>
          {["You", "Asha", "Ravi", "Jordan"].map((name) => <div className="participant-row" key={name}><span className="member-avatar">{name.charAt(0)}</span><strong>{name}</strong><small>{name === "You" ? "Host" : "In call"}</small></div>)}
        </aside>
      </div>
    </>
  );
}
