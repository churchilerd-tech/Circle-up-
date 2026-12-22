export const chatContacts = [
  { id: "c-asha", name: "Asha Patel", initials: "AP", presence: "online", status: "Online" },
  { id: "c-ravi", name: "Ravi Singh", initials: "RS", presence: "offline", status: "Last seen 18 min ago" },
  { id: "c-jordan", name: "Jordan Lee", initials: "JL", presence: "online", status: "Online" },
  { id: "c-maya", name: "Maya Chen", initials: "MC", presence: "offline", status: "Last seen yesterday" },
];

export const initialChats = [
  {
    id: "chat-weekend",
    type: "group",
    name: "Weekend Friends",
    initials: "WF",
    unread: 3,
    hidden: false,
    wallpaper: "light",
    members: ["Asha Patel", "Ravi Singh", "Jordan Lee"],
    messages: [
      { id: "m-1", sender: "Asha Patel", initials: "AP", text: "Cabin photos are finally sorted!", time: "9:42 AM", own: false },
      { id: "m-2", sender: "You", initials: "AM", text: "Amazing. The lake one is my favourite.", time: "9:45 AM", own: true },
      { id: "m-3", sender: "Ravi Singh", initials: "RS", text: "Should we plan the next weekend for the 27th?", time: "9:48 AM", own: false },
    ],
  },
  {
    id: "chat-asha",
    type: "direct",
    name: "Asha Patel",
    initials: "AP",
    unread: 1,
    hidden: false,
    wallpaper: "gradient",
    contactId: "c-asha",
    messages: [
      { id: "m-4", sender: "Asha Patel", initials: "AP", text: "Are we still on for dinner?", time: "10:12 AM", own: false },
      { id: "m-5", sender: "You", initials: "AM", text: "Yes! I booked the table for 7.", time: "10:15 AM", own: true },
    ],
  },
  {
    id: "chat-college",
    type: "group",
    name: "College Crew",
    initials: "CC",
    unread: 0,
    hidden: false,
    wallpaper: "pattern",
    members: ["Maya Chen", "Noah Williams"],
    messages: [
      { id: "m-6", sender: "Maya Chen", initials: "MC", text: "Reunion plans are in the shared album.", time: "Yesterday", own: false },
    ],
  },
];

export const initialNotifications = [
  { id: "n-1", type: "message", title: "New message from Asha", detail: "Are we still on for dinner?", chatId: "chat-asha", unread: true, time: "2 min" },
  { id: "n-2", type: "invite", title: "Sunday Cyclists invitation", detail: "Sam invited you to join the group.", unread: true, time: "1 hr" },
  { id: "n-3", type: "event", title: "Event update", detail: "Cabin weekend starts at 10:00 AM.", unread: false, time: "Yesterday" },
];

export const sharedMedia = [
  { id: "md-1", name: "Lake picnic.jpg", type: "Photos", size: "2.4 MB", url: "https://images.unsplash.com/photo-1500530855697-b586d89ba3ee?auto=format&fit=crop&w=600&q=70" },
  { id: "md-2", name: "Weekend highlights.mp4", type: "Videos", size: "48 MB", url: "#" },
  { id: "md-3", name: "Dinner playlist.mp3", type: "Audio", size: "7.1 MB", url: "#" },
  { id: "md-4", name: "Trip plan.pdf", type: "Documents", size: "1.8 MB", url: "#" },
];

