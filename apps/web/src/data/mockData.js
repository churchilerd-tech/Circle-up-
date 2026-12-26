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
    picture: null,
    capacity: 12,
    settings: {
      membersCanInvite: true,
      membersCanLeave: true,
      membersCanEdit: false,
    },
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
    picture: null,
    capacity: 10,
    settings: {
      membersCanInvite: false,
      membersCanLeave: true,
      membersCanEdit: false,
    },
    members: [
      { id: "u-you", name: "Alex Morgan", role: "OWNER", status: "ACTIVE" },
      { id: "u-maya", name: "Maya Chen", role: "MEMBER", status: "ACTIVE" },
      { id: "u-noah", name: "Noah Williams", role: "MEMBER", status: "ACTIVE" },
    ],
  },
];

export const initialRegisteredUsers = [
  { id: "u-asha", name: "Asha Patel", email: "asha@circleup.demo", picture: null },
  { id: "u-ravi", name: "Ravi Singh", email: "ravi@circleup.demo", picture: null },
  { id: "u-jordan", name: "Jordan Lee", email: "jordan@circleup.demo", picture: null },
  { id: "u-maya", name: "Maya Chen", email: "maya@circleup.demo", picture: null },
  { id: "u-noah", name: "Noah Williams", email: "noah@circleup.demo", picture: null },
  { id: "u-sam", name: "Sam Rivera", email: "sam@circleup.demo", picture: null },
  { id: "u-priya", name: "Priya Shah", email: "priya@circleup.demo", picture: null },
];

export const initialPersonalInvitations = [
  {
    id: "pi-1",
    groupId: "g-sunday",
    groupName: "Sunday Cyclists",
    invitedBy: "Sam Rivera",
    status: "PENDING",
    expiresAt: "2027-01-02T09:00:00.000Z",
  },
  {
    id: "pi-2",
    groupId: "g-apartment",
    groupName: "Apartment 4B",
    invitedBy: "Priya Shah",
    status: "PENDING",
    expiresAt: "2027-01-03T09:00:00.000Z",
  },
  {
    id: "pi-3",
    groupId: "g-accepted",
    groupName: "Book Club",
    invitedBy: "Maya Chen",
    status: "ACCEPTED",
    expiresAt: "2026-12-20T09:00:00.000Z",
  },
  {
    id: "pi-4",
    groupId: "g-declined",
    groupName: "Neighborhood Walks",
    invitedBy: "Noah Williams",
    status: "DECLINED",
    expiresAt: "2026-12-21T09:00:00.000Z",
  },
  {
    id: "pi-5",
    groupId: "g-cancelled",
    groupName: "Game Night",
    invitedBy: "Sam Rivera",
    status: "CANCELLED",
    expiresAt: "2026-12-22T09:00:00.000Z",
  },
  {
    id: "pi-6",
    groupId: "g-expired",
    groupName: "Studio Team",
    invitedBy: "Priya Shah",
    status: "PENDING",
    expiresAt: "2026-12-15T09:00:00.000Z",
  },
];

export const initialApproval = {
  status: "PENDING",
  action: "Create group",
  groupName: "Weekend Friends",
  expiresAt: "2026-12-28T09:02:32.654Z",
  approvalUrl: "#dashboard/parent-approval",
};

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

