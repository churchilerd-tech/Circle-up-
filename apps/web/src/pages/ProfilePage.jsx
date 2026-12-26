import { useEffect, useState } from "react";
import UserAvatar from "../components/UserAvatar";

export default function ProfilePage({ user, onLoad, onSave }) {
  const [profile, setProfile] = useState(user);
  const [editing, setEditing] = useState(false);
  const [draftUsername, setDraftUsername] = useState(user.username || user.name || "");
  const [draftBio, setDraftBio] = useState(user.bio || "");
  const [draftAvatarUrl, setDraftAvatarUrl] = useState(user.avatarUrl || user.picture || "");
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");

  useEffect(() => {
    let active = true;
    onLoad()
      .then((loadedProfile) => {
        if (!active) return;
        setProfile(loadedProfile);
        setDraftUsername(loadedProfile.username || loadedProfile.name || "");
        setDraftBio(loadedProfile.bio || "");
        setDraftAvatarUrl(loadedProfile.avatarUrl || loadedProfile.picture || "");
      })
      .catch((reason) => active && setError(reason.message || "Your profile could not be loaded."))
      .finally(() => active && setLoading(false));
    return () => {
      active = false;
    };
  }, [onLoad]);

  function startEditing() {
    setDraftUsername(profile.username || profile.name || "");
    setDraftBio(profile.bio || "");
    setDraftAvatarUrl(profile.avatarUrl || profile.picture || "");
    setError("");
    setNotice("");
    setEditing(true);
  }

  function cancelEditing() {
    setDraftUsername(profile.username || profile.name || "");
    setDraftBio(profile.bio || "");
    setDraftAvatarUrl(profile.avatarUrl || profile.picture || "");
    setError("");
    setEditing(false);
  }

  async function saveProfile(event) {
    event.preventDefault();
    if (!draftUsername.trim()) {
      setError("Please enter your username.");
      return;
    }

    setSaving(true);
    setError("");
    try {
      const updatedProfile = await onSave({
        username: draftUsername.trim(),
        bio: draftBio.trim(),
        avatarUrl: draftAvatarUrl.trim(),
      });
      setProfile(updatedProfile);
      setEditing(false);
      setNotice("Profile saved.");
    } catch (reason) {
      setError(reason.message || "Your profile could not be saved. Please try again.");
    } finally {
      setSaving(false);
    }
  }

  const displayName = profile.username || profile.name || "CircleUp member";
  const avatarUrl = profile.avatarUrl || profile.picture || "";
  const joinedGroups = profile.joinedGroups || [];

  return (
    <>
      <div className="page-heading">
        <div>
          <p className="eyebrow">Account</p>
          <h1>My Profile</h1>
          <p className="subtitle">Manage the details your CircleUp groups see.</p>
        </div>
        {!editing && !loading && (
          <button data-walkthrough="edit-profile" type="button" onClick={startEditing}>Edit Profile</button>
        )}
      </div>

      {loading && <p className="state-card" role="status">Loading your profile...</p>}
      {notice && <p className="notice" role="status">{notice}</p>}
      {error && <p className="state-card state-card--error" role="alert">{error}</p>}

      {!loading && (
        <div className="profile-layout">
          <section className="panel profile-summary">
            <UserAvatar name={displayName} picture={avatarUrl} size="large" />
            <div>
              <h2>{displayName}</h2>
              <p>{profile.email}</p>
              <p className="profile-bio">{profile.bio || "No bio added yet."}</p>
            </div>
            <dl className="profile-facts">
              <div><dt>Email</dt><dd>{profile.email || "Not available"}</dd></div>
              <div><dt>Joined groups</dt><dd>{joinedGroups.length}</dd></div>
            </dl>
          </section>

          {editing && (
            <form className="panel profile-edit-form" onSubmit={saveProfile}>
              <h2>Edit profile</h2>
              <div className="profile-picture-edit">
                <UserAvatar
                  name={draftUsername || displayName}
                  picture={draftAvatarUrl}
                  size="large"
                />
                <p className="helper-copy">The preview updates as you enter an avatar URL.</p>
              </div>
              <label htmlFor="profile-username">Username</label>
              <input
                id="profile-username"
                value={draftUsername}
                onChange={(event) => setDraftUsername(event.target.value)}
                autoComplete="username"
                required
              />
              <label htmlFor="profile-bio">Bio</label>
              <textarea
                id="profile-bio"
                value={draftBio}
                onChange={(event) => setDraftBio(event.target.value)}
                maxLength={300}
              />
              <label htmlFor="profile-avatar-url">Avatar URL</label>
              <input
                id="profile-avatar-url"
                type="url"
                value={draftAvatarUrl}
                onChange={(event) => setDraftAvatarUrl(event.target.value)}
                placeholder="https://example.com/avatar.jpg"
              />
              <div className="profile-form-actions">
                <button type="submit" disabled={saving}>{saving ? "Saving..." : "Save"}</button>
                <button className="secondary-button" type="button" onClick={cancelEditing} disabled={saving}>Cancel</button>
              </div>
            </form>
          )}

          <section className="panel profile-groups">
            <h2>Joined groups</h2>
            {joinedGroups.length ? (
              <div className="profile-group-list">
                {joinedGroups.map((group, index) => {
                  const name = typeof group === "string"
                    ? group
                    : group.name || group.groupName || "Group";
                  return (
                    <div className="profile-group-row" key={group.id || group.groupId || `${name}-${index}`}>
                      <span className="group-avatar">{name.charAt(0)}</span>
                      <strong>{name}</strong>
                    </div>
                  );
                })}
              </div>
            ) : <p className="empty-copy">You have not joined any groups yet.</p>}
          </section>

          {profile.recentActivity?.length > 0 && (
            <section className="panel profile-activity">
              <h2>Recent activity</h2>
              <div className="activity-list">
                {profile.recentActivity.map((item) => (
                  <div className="activity-row" key={item.id}>
                    <span className="activity-dot" />
                    <div><strong>{item.text}</strong><small>{item.time}</small></div>
                  </div>
                ))}
              </div>
            </section>
          )}
        </div>
      )}
    </>
  );
}
