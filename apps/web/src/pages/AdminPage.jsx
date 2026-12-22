import { useEffect, useState } from "react";
import { circleUpApi } from "../api/circleUpApi";

export default function AdminPage() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [tab, setTab] = useState("overview");
  const [features, setFeatures] = useState({ photos: true, calls: true, location: true, events: true });
  const [limits, setLimits] = useState({ age: 13, groupSize: 50, imageStorage: 2048, callMinutes: 60 });
  const [notice, setNotice] = useState("");

  useEffect(() => {
    circleUpApi.getAdminData()
      .then(setData)
      .catch(() => setError("Admin data could not be loaded."))
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <div className="state-card" role="status">Loading admin data...</div>;
  if (error) return <div className="state-card state-card--error" role="alert">{error}</div>;

  return (
    <>
      <div className="page-heading">
        <div><p className="eyebrow">Administration</p><h1>CircleUp control center</h1><p className="subtitle">Manage users, groups, reports and platform limits.</p></div>
        <span className="admin-badge">Admin access</span>
      </div>
      {notice && <p className="notice" role="status">{notice}</p>}
      <div className="admin-tabs" role="tablist">
        {["overview", "users", "groups", "reports", "settings"].map((value) => (
          <button className={tab === value ? "tab-active" : ""} type="button" role="tab" aria-selected={tab === value} key={value} onClick={() => setTab(value)}>{value[0].toUpperCase() + value.slice(1)}</button>
        ))}
      </div>

      {tab === "overview" && (
        <>
          <div className="summary-cards">
            <article className="summary-card"><small>Active users</small><strong>12,482</strong><span>+8% this month</span></article>
            <article className="summary-card"><small>Active groups</small><strong>3,204</strong><span>+5% this month</span></article>
            <article className="summary-card"><small>Open reports</small><strong>{data.reports.length}</strong><span>Needs review</span></article>
          </div>
          <section className="panel">
            <h2>Platform health</h2>
            <div className="health-grid"><div><strong>99.98%</strong><small>API uptime</small></div><div><strong>1.2s</strong><small>Average response</small></div><div><strong>38%</strong><small>Storage used</small></div></div>
          </section>
        </>
      )}

      {tab === "users" && (
        <section className="panel">
          <h2>Manage users</h2>
          <div className="admin-table">
            {data.users.map((user) => (
              <div className="admin-row" key={user.id}>
                <span className="member-avatar">{user.name.charAt(0)}</span>
                <span><strong>{user.name}</strong><small>{user.email}</small></span>
                <span className={`status-pill status-pill--${user.status.toLowerCase()}`}>{user.status}</span>
                <button className="text-button" type="button" onClick={() => setNotice(`${user.name} account action selected.`)}>Manage</button>
              </div>
            ))}
          </div>
        </section>
      )}

      {tab === "groups" && (
        <section className="panel">
          <h2>Manage groups</h2>
          <div className="admin-table">
            {data.groups.map((group) => (
              <div className="admin-row" key={group.id}>
                <span className="group-avatar">{group.name.charAt(0)}</span>
                <span><strong>{group.name}</strong><small>{group.members} members</small></span>
                <span className={`status-pill status-pill--${group.status.toLowerCase()}`}>{group.status}</span>
                <button className="text-button" type="button" onClick={() => setNotice(`${group.name} group action selected.`)}>Review</button>
              </div>
            ))}
          </div>
        </section>
      )}

      {tab === "reports" && (
        <section className="panel">
          <h2>View reports</h2>
          {data.reports.map((report) => (
            <div className="report-row" key={report.id}>
              <span><strong>{report.title}</strong><small>{report.group} · {report.severity} severity</small></span>
              <span className="status-pill">{report.status}</span>
              <button className="text-button" type="button" onClick={() => setNotice(`Report ${report.id} opened.`)}>Open report</button>
            </div>
          ))}
        </section>
      )}

      {tab === "settings" && (
        <form className="panel settings-form" onSubmit={(event) => { event.preventDefault(); setNotice("Platform settings saved."); }}>
          <h2>Platform configuration</h2>
          <div className="settings-grid">
            <label htmlFor="age-limit">Minimum age<input id="age-limit" type="number" min="13" max="21" value={limits.age} onChange={(event) => setLimits({ ...limits, age: event.target.value })} /></label>
            <label htmlFor="group-limit">Maximum group size<input id="group-limit" type="number" min="2" value={limits.groupSize} onChange={(event) => setLimits({ ...limits, groupSize: event.target.value })} /></label>
            <label htmlFor="storage-limit">Image storage per group (MB)<input id="storage-limit" type="number" min="100" value={limits.imageStorage} onChange={(event) => setLimits({ ...limits, imageStorage: event.target.value })} /></label>
            <label htmlFor="call-limit">Call duration limit (minutes)<input id="call-limit" type="number" min="15" value={limits.callMinutes} onChange={(event) => setLimits({ ...limits, callMinutes: event.target.value })} /></label>
          </div>
          <h3>Feature controls</h3>
          {Object.entries(features).map(([key, enabled]) => (
            <label className="toggle-row" key={key}>
              <span>{key === "photos" ? "Photo albums" : key === "calls" ? "Audio/video calls" : key[0].toUpperCase() + key.slice(1)}</span>
              <input type="checkbox" checked={enabled} onChange={() => setFeatures({ ...features, [key]: !enabled })} />
            </label>
          ))}
          <button type="submit">Save configuration</button>
        </form>
      )}
    </>
  );
}
