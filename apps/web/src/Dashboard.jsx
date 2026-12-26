import { useCallback, useEffect, useState } from "react";
import AppShell from "./components/AppShell";
import AdminPage from "./pages/AdminPage";
import ProfilePage from "./pages/ProfilePage";
import ChatPage from "./pages/ChatPage";
import SettingsPage from "./pages/SettingsPage";
import { GroupsPage, MyInvitationsPage, ParentApprovalPage } from "./pages/GroupPages";
import { circleUpApi } from "./api/circleUpApi";
import { profileApi } from "./api/profileApi";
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

export default function Dashboard({ forcedPage, forcedChatId }) {
  const [routePage, setRoutePage] = useState(routeFromHash);
  const page = forcedPage || routePage;
  const [user, setUser] = useState(() => circleUpApi.getStoredProfile());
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
    const profile = await profileApi.getProfile();
    setUser(profile);
    return profile;
  }, []);

  const saveProfile = useCallback(async (changes) => {
    const updatedProfile = await profileApi.updateProfile(changes);
    setUser(updatedProfile);
    return updatedProfile;
  }, []);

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
    <AppShell page={page} onNavigate={navigate} user={user} language={language}>
      {content}
    </AppShell>
  );
}
