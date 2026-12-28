import { useCallback, useEffect, useState } from "react";
import AppShell from "./components/AppShell";
import AdminPage from "./pages/AdminPage";
import ProfilePage from "./pages/ProfilePage";
import ChatPage from "./pages/ChatPage";
import SettingsPage from "./pages/SettingsPage";
import { GroupsPage, MyInvitationsPage, ParentApprovalPage } from "./pages/GroupPages";
import { circleUpApi } from "./api/circleUpApi";
import { profileApi } from "./api/profileApi";
import { logoutUser } from "./api/userServiceApi";
import {
  CallsPage,
  DashboardPage,
  EventsPage,
  ExpensesPage,
  LocationPage,
  PhotosPage,
} from "./pages/FeaturePages";

function routeFromHash() {
  if (window.location.hash === "#admin") return "admin";
  const route = window.location.hash.replace("#dashboard/", "");
  if (route.startsWith("chat/")) return "chat";
  return route === "#dashboard" ? "dashboard" : route;
}

export default function Dashboard({ forcedPage, forcedChatId, onLogout }) {
  const [routePage, setRoutePage] = useState(routeFromHash);
  const page = forcedPage || routePage;
  const [user, setUser] = useState(() => circleUpApi.getStoredProfile());
  const [profileLoaded, setProfileLoaded] = useState(false);
  const [profileError, setProfileError] = useState("");
  const [logoutError, setLogoutError] = useState("");
  const [loggingOut, setLoggingOut] = useState(false);
  const [language, setLanguage] = useState(() => window.localStorage.getItem("circleup.language") || "en");

  useEffect(() => {
    function updateRoute() {
      setRoutePage(routeFromHash());
    }
    window.addEventListener("hashchange", updateRoute);
    return () => window.removeEventListener("hashchange", updateRoute);
  }, []);

  function navigate(id) {
    if (id.startsWith("chat:")) {
      window.location.hash = `dashboard/chat/${id.replace("chat:", "")}`;
      return;
    }
    if (id === "tutorial") {
      window.location.hash = "tutorial";
      return;
    }
    window.location.hash = id === "admin" ? "admin" : `dashboard/${id}`;
  }

  const loadProfile = useCallback(async () => {
    setProfileError("");
    try {
      const profile = await profileApi.getProfile();
      setUser(profile);
      setProfileLoaded(true);
      return profile;
    } catch (error) {
      setProfileError(error.message || "Unable to load your account profile.");
      throw error;
    }
  }, []);

  useEffect(() => {
    let active = true;
    profileApi.getProfile()
      .then((profile) => {
        if (!active) return;
        setUser(profile);
        setProfileLoaded(true);
      })
      .catch((error) => {
        if (active) setProfileError(error.message || "Unable to load your account profile.");
      });

    return () => {
      active = false;
    };
  }, []);

  const saveProfile = useCallback(async (changes) => {
    const updatedProfile = await profileApi.updateProfile(changes);
    setUser(updatedProfile);
    return updatedProfile;
  }, []);

  async function handleLogout() {
    setLoggingOut(true);
    setLogoutError("");
    try {
      await logoutUser();
      onLogout();
    } catch (error) {
      setLogoutError(error.message || "Unable to sign out. Please try again.");
    } finally {
      setLoggingOut(false);
    }
  }

  if (!profileLoaded) {
    return (
      <main className="page">
        <section className="signin-card" aria-live="polite">
          <h1>{profileError ? "Unable to load your account" : "Loading your account…"}</h1>
          {profileError && (
            <>
              <p className="form-message form-message--error" role="alert">{profileError}</p>
              <button type="button" onClick={() => loadProfile().catch(() => {})}>Try again</button>
              <button type="button" className="text-button" onClick={handleLogout} disabled={loggingOut}>
                {loggingOut ? "Signing out…" : "Sign out"}
              </button>
            </>
          )}
        </section>
      </main>
    );
  }

  function openChat(type, name) {
    navigate(`chat:${type}:${encodeURIComponent(name)}`);
  }

  let content;
  if (page === "admin") content = <AdminPage />;
  else if (page === "groups") content = <GroupsPage onOpenChat={openChat} />;
  else if (page === "invitations") content = <MyInvitationsPage />;
  else if (page === "parent-approval") content = <ParentApprovalPage />;
  else if (page === "photos") content = <PhotosPage />;
  else if (page === "expenses") content = <ExpensesPage />;
  else if (page === "events") content = <EventsPage />;
  else if (page === "location") content = <LocationPage />;
  else if (page === "calls") content = <CallsPage />;
  else if (page === "chat") content = <ChatPage key={forcedChatId || "chat"} forcedChatId={forcedChatId} onOpenGroup={() => navigate("groups")} />;
  else if (page === "profile") content = <ProfilePage user={user} onLoad={loadProfile} onSave={saveProfile} />;
  else if (page === "settings") content = <SettingsPage language={language} onLanguageChange={(value) => {
    setLanguage(value);
    window.localStorage.setItem("circleup.language", value);
  }} onReplayTutorial={() => navigate("tutorial")} />;
  else content = <DashboardPage onNavigate={navigate} />;

  return (
    <AppShell
      page={page}
      onNavigate={navigate}
      onLogout={handleLogout}
      logoutError={logoutError}
      loggingOut={loggingOut}
      user={user}
      language={language}
    >
      {content}
    </AppShell>
  );
}
