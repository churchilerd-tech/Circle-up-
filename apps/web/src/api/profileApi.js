import { currentUser } from "../data/mockData";
import { requestUserService } from "./userServiceApi";

const profileStorageKey = "circleup.profile";
const useMockProfile = import.meta.env.VITE_PROFILE_API_MODE === "mock";

function normalizeProfile(response) {
  const source = response?.profile || response?.data?.profile || response?.data || response || {};
  const username = source.username || source.name || "";
  const avatarUrl = source.avatarUrl || source.avatar_url || source.profilePictureUrl || source.picture || "";

  return {
    ...source,
    username,
    name: username,
    email: source.email || "",
    bio: source.bio || "",
    avatarUrl,
    picture: avatarUrl,
    joinedGroups: source.joinedGroups || source.groups || [],
  };
}

function readMockProfile() {
  try {
    const saved = window.localStorage.getItem(profileStorageKey);
    return normalizeProfile(saved ? JSON.parse(saved) : currentUser);
  } catch {
    window.localStorage.removeItem(profileStorageKey);
    return normalizeProfile(currentUser);
  }
}

export const profileApi = {
  async getProfile() {
    if (useMockProfile) {
      await new Promise((resolve) => window.setTimeout(resolve, 350));
      return readMockProfile();
    }
    return normalizeProfile(await requestUserService("/profile"));
  },

  async updateProfile(changes) {
    const payload = {
      username: changes.username,
      bio: changes.bio,
      avatar_url: changes.avatarUrl,
    };

    if (useMockProfile) {
      await new Promise((resolve) => window.setTimeout(resolve, 350));
      const profile = normalizeProfile({ ...readMockProfile(), ...payload });
      window.localStorage.setItem(profileStorageKey, JSON.stringify(profile));
      return profile;
    }

    return normalizeProfile(await requestUserService("/profile", {
      method: "PUT",
      body: JSON.stringify(payload),
    }));
  },
};
