export const currentUser = {
  id: "u-you",
  name: "Alex Morgan",
  email: "alex@circleup.demo",
  age: 27,
  picture: null,
  joinedGroups: ["Weekend Friends", "College Crew"],
  recentActivity: [
    { id: "pa-1", text: "Uploaded 3 photos to Weekend Friends", time: "Today" },
    { id: "pa-2", text: "Added the cabin weekend event", time: "Yesterday" },
    { id: "pa-3", text: "Settled the movie ticket expense", time: "Dec 18" },
  ],
};

export const initialGroups = [
  {
    id: "g-weekend",
    name: "Weekend Friends",
    description: "Trips, dinners and spontaneous plans.",
    color: "#7463a8",
    members: [
      { id: "u-you", name: "Alex Morgan", role: "OWNER", status: "ACTIVE" },
      { id: "u-asha", name: "Asha Patel", role: "MEMBER", status: "ACTIVE" },
      { id: "u-ravi", name: "Ravi Singh", role: "MEMBER", status: "ACTIVE" },
      { id: "u-jordan", name: "Jordan Lee", role: "MEMBER", status: "ACTIVE" },
    ],
  },
  {
    id: "g-college",
    name: "College Crew",
    description: "Old friends, new adventures.",
    color: "#d78254",
    members: [
      { id: "u-you", name: "Alex Morgan", role: "OWNER", status: "ACTIVE" },
      { id: "u-maya", name: "Maya Chen", role: "MEMBER", status: "ACTIVE" },
      { id: "u-noah", name: "Noah Williams", role: "MEMBER", status: "ACTIVE" },
    ],
  },
];

export const initialInvitations = [
  { id: "i-1", groupName: "Sunday Cyclists", invitedBy: "Sam Rivera", age: "2h" },
  { id: "i-2", groupName: "Apartment 4B", invitedBy: "Priya Shah", age: "1d" },
];

export const initialPhotos = [
  {
    id: "p-1",
    name: "Lake picnic",
    url: "https://images.unsplash.com/photo-1500530855697-b586d89ba3ee?auto=format&fit=crop&w=900&q=80",
    by: "Asha",
    date: "Today",
  },
  {
    id: "p-2",
    name: "Rooftop dinner",
    url: "https://images.unsplash.com/photo-1514933651103-005eec06c04b?auto=format&fit=crop&w=900&q=80",
    by: "Ravi",
    date: "Yesterday",
  },
  {
    id: "p-3",
    name: "Sunday hike",
    url: "https://images.unsplash.com/photo-1551632811-561732d1e306?auto=format&fit=crop&w=900&q=80",
    by: "Jordan",
    date: "Dec 18",
  },
];

export const initialExpenses = [
  { id: "e-1", title: "Dinner at Nori", amount: 128, paidBy: "Asha", split: "equal", settled: false },
  { id: "e-2", title: "Cab home", amount: 42, paidBy: "You", split: "amount", settled: false },
  { id: "e-3", title: "Movie tickets", amount: 76, paidBy: "Ravi", split: "percentage", settled: true },
];

export const initialEvents = [
  { id: "ev-1", title: "Winter cabin weekend", date: "2026-12-27", time: "10:00", place: "Blue Ridge Cabin", rsvp: "yes" },
  { id: "ev-2", title: "Holiday dinner", date: "2026-12-31", time: "19:30", place: "The Lantern", rsvp: "maybe" },
];

export const initialUsers = [
  { id: "u-1", name: "Alex Morgan", email: "alex@circleup.demo", status: "ACTIVE", role: "USER" },
  { id: "u-2", name: "Asha Patel", email: "asha@circleup.demo", status: "ACTIVE", role: "USER" },
  { id: "u-3", name: "Ravi Singh", email: "ravi@circleup.demo", status: "SUSPENDED", role: "USER" },
];

export const initialAdminGroups = [
  { id: "ag-1", name: "Weekend Friends", members: 4, status: "ACTIVE" },
  { id: "ag-2", name: "College Crew", members: 3, status: "ACTIVE" },
  { id: "ag-3", name: "Sunday Cyclists", members: 8, status: "REVIEW" },
];

export const adminReports = [
  { id: "r-1", title: "Reported photo", group: "Weekend Friends", severity: "Medium", status: "OPEN" },
  { id: "r-2", title: "Spam invitation", group: "Sunday Cyclists", severity: "Low", status: "OPEN" },
];

