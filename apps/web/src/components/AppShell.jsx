import { useState } from "react";
import UserAvatar from "./UserAvatar";
import NotificationPanel from "./NotificationPanel";
import { translations } from "../i18n/languages";

const navItems = [
  { id: "dashboard", label: "Dashboard", icon: "⌂" },
  { id: "groups", label: "Groups", icon: "◎" },
  { id: "photos", label: "Photos", icon: "▧" },
  { id: "expenses", label: "Expenses", icon: "$" },
  { id: "events", label: "Events", icon: "□" },
  { id: "location", label: "Location", icon: "⌖" },
  { id: "calls", label: "Calls", icon: "◉" },
  { id: "chat", label: "Messages", icon: "◌" },
  { id: "invitations", label: "My Invitations", icon: "✉" },
  { id: "parent-approval", label: "Parent Approval", icon: "✓" },
  { id: "profile", label: "My Profile", icon: "♙" },
  { id: "settings", label: "Settings", icon: "⚙" },
];

export default function AppShell({
  page,
  onNavigate,
  onLogout,
  logoutError,
  loggingOut,
  user,
  language,
  children,
}) {
  const [menuOpen, setMenuOpen] = useState(false);

  function navigate(id) {
    setMenuOpen(false);
    onNavigate(id);
  }

  return (
    <div className="app-shell">
      <aside className={`sidebar ${menuOpen ? "sidebar--open" : ""}`}>
        <button className="brand" type="button" onClick={() => navigate("dashboard")}>
          <span className="brand-mark">C</span>
          <span>CIRCLEUP</span>
        </button>
        <nav aria-label="Main navigation">
          {navItems.map((item) => (
            <button
              key={item.id}
              type="button"
              className={page === item.id ? "nav-item nav-item--active" : "nav-item"}
              onClick={() => navigate(item.id)}
            >
              <span aria-hidden="true">{item.icon}</span>
              {translations[language]?.[item.id] || item.label}
            </button>
          ))}
        </nav>
        <button className="sidebar-profile" type="button" onClick={() => navigate("profile")}>
          <UserAvatar name={user.username || user.name} picture={user.avatarUrl || user.picture} size="small" />
          <span><strong>{user.username || user.name}</strong><small>My Profile</small></span>
        </button>
        <button className="nav-item admin-link" type="button" onClick={() => navigate("admin")}>
          <span aria-hidden="true">⚙</span>
          Admin portal
        </button>
      </aside>

      {menuOpen && (
        <button
          className="sidebar-backdrop"
          type="button"
          aria-label="Close navigation"
          onClick={() => setMenuOpen(false)}
        />
      )}

      <div className="app-main">
        <header className="topbar">
          <button
            className="menu-button"
            type="button"
            aria-label="Toggle navigation"
            aria-expanded={menuOpen}
            onClick={() => setMenuOpen((open) => !open)}
          >
            ☰
          </button>
          <div>
            <span className="topbar-kicker">CircleUp</span>
            <strong>{page === "admin" ? "Admin portal" : translations[language]?.[page] || navItems.find((item) => item.id === page)?.label}</strong>
          </div>
          <div className="topbar-actions">
            <NotificationPanel
              onOpenChat={(chatId) => onNavigate(`chat:${chatId}`)}
              onOpenSettings={() => onNavigate("settings")}
            />
            <UserAvatar name={user.username || user.name} picture={user.avatarUrl || user.picture} size="small" />
            <button type="button" className="text-button" onClick={onLogout} disabled={loggingOut}>
              {loggingOut ? "Signing out…" : "Sign out"}
            </button>
          </div>
        </header>
        {logoutError && <p className="form-message form-message--error" role="alert">{logoutError}</p>}
        <main className="content">{children}</main>
      </div>
    </div>
  );
}
