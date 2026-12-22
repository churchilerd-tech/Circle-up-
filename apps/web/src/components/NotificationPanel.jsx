import { useEffect, useRef, useState } from "react";
import { initialNotifications } from "../data/chatData";

const notificationKey = "circleup.notifications";

export default function NotificationPanel({ onOpenChat, onOpenSettings }) {
  const [open, setOpen] = useState(false);
  const [items, setItems] = useState(() => {
    try {
      return JSON.parse(window.localStorage.getItem(notificationKey)) || initialNotifications;
    } catch {
      return initialNotifications;
    }
  });
  const [sound, setSound] = useState(() => window.localStorage.getItem("circleup.notificationSound") !== "off");
  const [volume, setVolume] = useState(() => Number(window.localStorage.getItem("circleup.notificationVolume") || 45));
  const panelRef = useRef(null);

  useEffect(() => window.localStorage.setItem(notificationKey, JSON.stringify(items)), [items]);
  useEffect(() => window.localStorage.setItem("circleup.notificationSound", sound ? "on" : "off"), [sound]);
  useEffect(() => window.localStorage.setItem("circleup.notificationVolume", String(volume)), [volume]);

  function previewSound() {
    if (!sound) return;
    const AudioContext = window.AudioContext || window.webkitAudioContext;
    if (!AudioContext) return;
    const context = new AudioContext();
    const oscillator = context.createOscillator();
    const gain = context.createGain();
    oscillator.frequency.value = 720;
    gain.gain.value = volume / 100 * 0.15;
    oscillator.connect(gain);
    gain.connect(context.destination);
    oscillator.start();
    oscillator.stop(context.currentTime + 0.18);
  }

  function markRead(id) {
    setItems((current) => current.map((item) => item.id === id ? { ...item, unread: false } : item));
  }

  function openNotification(item) {
    markRead(item.id);
    setOpen(false);
    if (item.type === "message" && item.chatId) onOpenChat(item.chatId);
  }

  const unread = items.filter((item) => item.unread).length;
  return (
    <div className="notification-wrap" ref={panelRef}>
      <button className="notification-button" type="button" aria-label={`${unread} unread notifications`} aria-expanded={open} onClick={() => setOpen(!open)}>
        ♢
        {unread > 0 && <span>{unread}</span>}
      </button>
      {open && (
        <section className="notification-panel">
          <div className="panel-heading"><div><p className="eyebrow">Notifications</p><h2>Recent updates</h2></div><button className="text-button" type="button" onClick={() => setItems((current) => current.map((item) => ({ ...item, unread: false })))}>Mark all read</button></div>
          {items.map((item) => (
            <button className={item.unread ? "notification-item notification-item--unread" : "notification-item"} type="button" key={item.id} onClick={() => openNotification(item)}>
              <span className={`notification-icon notification-icon--${item.type}`}>{item.type === "message" ? "◌" : item.type === "invite" ? "+" : "□"}</span>
              <span><strong>{item.title}</strong><small>{item.detail} · {item.time}</small></span>
              {item.unread && <i>Unread</i>}
              {item.unread && <span className="notification-mark">Mark as read</span>}
            </button>
          ))}
          <div className="notification-sound">
            <label><input type="checkbox" checked={sound} onChange={(event) => setSound(event.target.checked)} /> Message notification sound</label>
            <label htmlFor="notification-volume">Volume <input id="notification-volume" type="range" min="0" max="100" value={volume} onChange={(event) => setVolume(Number(event.target.value))} /></label>
            <button className="secondary-button" type="button" onClick={previewSound}>Preview sound</button>
            <button className="text-button" type="button" onClick={onOpenSettings}>Open sound settings</button>
          </div>
        </section>
      )}
    </div>
  );
}
