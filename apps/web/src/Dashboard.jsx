import { useState } from "react";

const startingGroups = [
  { id: 1, name: "Weekend friends", memberCount: 6 },
  { id: 2, name: "College group", memberCount: 8 },
  { id: 3, name: "Family", memberCount: 5 },
];

export default function Dashboard() {
  const [groups, setGroups] = useState(startingGroups);
  const [screen, setScreen] = useState("list");
  const [selectedGroupId, setSelectedGroupId] = useState(null);
  const [groupName, setGroupName] = useState("");
  const [inviteEmail, setInviteEmail] = useState("");

  const selectedGroup = groups.find(
    (group) => group.id === selectedGroupId
  );

  function handleCreateGroup(event) {
    event.preventDefault();

    const newGroup = {
      id: Date.now(),
      name: groupName.trim(),
      memberCount: 1,
      inviteEmail: inviteEmail.trim(),
    };

    setGroups([...groups, newGroup]);
    setSelectedGroupId(newGroup.id);
    setScreen("details");
  }

  if (screen === "create") {
    return (
      <main className="page">
        <section className="signin-card">
          <button type="button" onClick={() => setScreen("list")}>
            ← Back to groups
          </button>

          <p className="eyebrow">CIRCLEUP</p>
          <h1>Create a group</h1>
          <p className="subtitle">Give your group a name and invite a friend.</p>

          <form onSubmit={handleCreateGroup}>
            <label htmlFor="group-name">Group name</label>
            <input
              id="group-name"
              value={groupName}
              onChange={(event) => setGroupName(event.target.value)}
              placeholder="Weekend friends"
              required
            />

            <label htmlFor="invite-email">Invite by email (optional)</label>
            <input
              id="invite-email"
              type="email"
              value={inviteEmail}
              onChange={(event) => setInviteEmail(event.target.value)}
              placeholder="friend@example.com"
            />

            <button type="submit">Create group</button>
          </form>
        </section>
      </main>
    );
  }

  if (screen === "details" && selectedGroup) {
    return (
      <main className="page">
        <section className="signin-card">
          <button type="button" onClick={() => setScreen("list")}>
            ← Back to groups
          </button>

          <p className="eyebrow">CIRCLEUP GROUP</p>
          <h1>{selectedGroup.name}</h1>
          <p className="subtitle">{selectedGroup.memberCount} members</p>

          {selectedGroup.inviteEmail && (
            <p className="message">
              Demo invite recorded for {selectedGroup.inviteEmail}
            </p>
          )}

          <h2>Group activities</h2>
          <p>Photos · Expenses · Events · Location · Calls</p>
        </section>
      </main>
    );
  }

  return (
    <main className="page">
      <section className="signin-card">
        <p className="eyebrow">CIRCLEUP</p>
        <h1>Your groups</h1>
        <p className="subtitle">Catch up with the people who matter.</p>

        <button type="button" onClick={() => setScreen("create")}>
          Create a group
        </button>

        {groups.map((group) => (
          <article className="group-card" key={group.id}>
            <h2>{group.name}</h2>
            <p>{group.memberCount} members</p>
            <button
              type="button"
              onClick={() => {
                setSelectedGroupId(group.id);
                setScreen("details");
              }}
            >
              Open group
            </button>
          </article>
        ))}
      </section>
    </main>
  );
}