import {
  adminReports,
  initialAdminGroups,
  initialEvents,
  initialExpenses,
  initialGroups,
  initialInvitations,
  initialPhotos,
  initialUsers,
  currentUser,
} from "../data/mockData";
import {
  chatContacts,
  initialChats,
  initialNotifications,
  sharedMedia,
} from "../data/chatData";

const wait = (milliseconds = 350) =>
  new Promise((resolve) => window.setTimeout(resolve, milliseconds));

const profileStorageKey = "circleup.profile";

function storedProfile() {
  try {
    const saved = window.localStorage.getItem(profileStorageKey);
    return saved ? JSON.parse(saved) : null;
  } catch {
    window.localStorage.removeItem(profileStorageKey);
    return null;
  }
}

export const circleUpApi = {
  async getChats() {
    await wait();
    return initialChats;
  },
  async getContacts() {
    await wait();
    return chatContacts;
  },
  async getNotifications() {
    await wait();
    return initialNotifications;
  },
  async getSharedMedia() {
    await wait();
    return sharedMedia;
  },
  getStoredProfile() {
    return { ...currentUser, ...(storedProfile() || {}) };
  },
  async getProfile() {
    await wait();
    return this.getStoredProfile();
  },
  async updateProfile(profile) {
    await wait();
    const nextProfile = { ...currentUser, ...profile };
    window.localStorage.setItem(profileStorageKey, JSON.stringify(nextProfile));
    return nextProfile;
  },
  async getDashboard() {
    await wait();
    return {
      groups: initialGroups,
      invitations: initialInvitations,
      activity: [
        { id: "a-1", text: "Asha added 3 photos", time: "12 min ago" },
        { id: "a-2", text: "Ravi created a cabin weekend", time: "2 hr ago" },
        { id: "a-3", text: "You paid the cab expense", time: "Yesterday" },
      ],
    };
  },
  async getGroups() {
    await wait();
    return initialGroups;
  },
  async getPhotos() {
    await wait();
    return initialPhotos;
  },
  async getExpenses() {
    await wait();
    return initialExpenses;
  },
  async getEvents() {
    await wait();
    return initialEvents;
  },
  async getAdminData() {
    await wait();
    return { users: initialUsers, groups: initialAdminGroups, reports: adminReports };
  },
};

