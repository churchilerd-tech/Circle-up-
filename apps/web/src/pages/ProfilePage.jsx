import { useState } from "react";
import UserAvatar from "../components/UserAvatar";

export default function ProfilePage({ user, onSave }) {
  const [editing, setEditing] = useState(false);
  const [draftName, setDraftName] = useState(user.name);
  const [draftPicture, setDraftPicture] = useState(user.picture);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  function startEditing() {
    setDraftName(user.name);
    setDraftPicture(user.picture);
    setError("");
    setNotice("");
    setEditing(true);
  }

  function cancelEditing() {
    setDraftName(user.name);
    setDraftPicture(user.picture);
    setError("");
    setEditing(false);
  }

  function choosePicture(event) {
    const file = event.target.files?.[0];
    if (!file) return;

    const reader = new FileReader();
    reader.onload = () => {
      setDraftPicture(reader.result);
      setError("");
    };
    reader.onerror = () => setError("The selected image could not be read.");
    reader.readAsDataURL(file);
  }

  async function saveProfile(event) {
    event.preventDefault();
    if (!draftName.trim()) {
      setError("Please enter your full name.");
      return;
    }

    setSaving(true);
    setError("");
    try {
      await onSave({ name: draftName.trim(), picture: draftPicture });
      setEditing(false);
      setNotice("Profile saved.");
    } catch {
      setError("Your profile could not be saved. Please try again.");
    } finally {
      setSaving(false);
    }
  }

  return (
    <>
      <div className="page-heading">
        <div>
          <p className="eyebrow">Account</p>
          <h1>My Profile</h1>
          <p className="subtitle">Manage the details your CircleUp groups see.</p>
        </div>
        {!editing && (
          <button data-walkthrough="edit-profile" type="button" onClick={startEditing}>Edit Profile</button>
        )}
      </div>

      {notice && <p className="notice" role="status">{notice}</p>}
      {error && <p className="state-card state-card--error" role="alert">{error}</p>}

      <div className="profile-layout">
        <section className="panel profile-summary">
          <UserAvatar name={user.name} picture={user.picture} size="large" />
          <div>
            <h2>{user.name}</h2>
            <p>{user.email}</p>
          </div>
          <dl className="profile-facts">
            <div><dt>Age</dt><dd>{user.age}</dd></div>
            <div><dt>Joined groups</dt><dd>{user.joinedGroups.length}</dd></div>
          </dl>
        </section>

        {editing && (
          <form className="panel profile-edit-form" onSubmit={saveProfile}>
            <h2>Edit profile</h2>
            <div className="profile-picture-edit">
              <UserAvatar name={draftName || user.name} picture={draftPicture} size="large" />
              <label className="upload-button" htmlFor="profile-picture">
                Change profile picture
                <input id="profile-picture" type="file" accept="image/*" onChange={choosePicture} />
              </label>
            </div>
            <label htmlFor="profile-name">Full name</label>
            <input
              id="profile-name"
              value={draftName}
              onChange={(event) => setDraftName(event.target.value)}
              autoComplete="name"
              required
            />
            <div className="profile-form-actions">
              <button type="submit" disabled={saving}>{saving ? "Saving..." : "Save"}</button>
              <button className="secondary-button" type="button" onClick={cancelEditing} disabled={saving}>Cancel</button>
            </div>
          </form>
        )}

        <section className="panel profile-groups">
          <h2>Joined groups</h2>
          {user.joinedGroups.length ? (
            <div className="profile-group-list">
              {user.joinedGroups.map((group) => (
                <div className="profile-group-row" key={group}>
                  <span className="group-avatar">{group.charAt(0)}</span>
                  <strong>{group}</strong>
                </div>
              ))}
            </div>
          ) : <p className="empty-copy">You have not joined any groups yet.</p>}
        </section>

        <section className="panel profile-activity">
          <h2>Recent activity</h2>
          {user.recentActivity.length ? (
            <div className="activity-list">
              {user.recentActivity.map((item) => (
                <div className="activity-row" key={item.id}>
                  <span className="activity-dot" />
                  <div><strong>{item.text}</strong><small>{item.time}</small></div>
                </div>
              ))}
            </div>
          ) : <p className="empty-copy">No recent activity.</p>}
        </section>
      </div>
    </>
  );
}
