import { currentUser } from "../data/mockData";

const profileStorageKey = "circleup.profile";
const profileBaseUrl = (import.meta.env.VITE_USER_SERVICE_URL || "http://127.0.0.1:9080/users").replace(/\/$/, "");
const useMockProfile = import.meta.env.VITE_PROFILE_API_MODE === "mock";

function normalizeProfile(response) {
  const source = response?.profile || response?.data?.profile || response?.data || response || {};
  const username = source.username || source.name || "";
  const avatarUrl = source.avatarUrl || source.profilePictureUrl || source.picture || "";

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

async function request(path, options = {}) {
  const response = await fetch(`${profileBaseUrl}${path}`, {
    credentials: "include",
    headers: {
      "Content-Type": "application/json",
      ...(options.headers || {}),
    },
    ...options,
  });

  if (!response.ok) {
    const body = await response.json().catch(() => null);
    throw new Error(body?.message || `Profile request failed (${response.status}).`);
  }

  return response.json();
}

export const profileApi = {
  async getProfile() {
    if (useMockProfile) {
      await new Promise((resolve) => window.setTimeout(resolve, 350));
      return readMockProfile();
    }
    return normalizeProfile(await request("/profile"));
  },

  async updateProfile(changes) {
    const payload = {
      username: changes.username,
      bio: changes.bio,
      avatarUrl: changes.avatarUrl,
    };

    if (useMockProfile) {
      await new Promise((resolve) => window.setTimeout(resolve, 350));
      const profile = normalizeProfile({ ...readMockProfile(), ...payload });
      window.localStorage.setItem(profileStorageKey, JSON.stringify(profile));
      return profile;
    }

    return normalizeProfile(await request("/profile", {
      method: "PUT",
      body: JSON.stringify(payload),
    }));
  },
};
