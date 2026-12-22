import { useEffect, useMemo, useRef, useState } from "react";
import UserAvatar from "../components/UserAvatar";
import { chatContacts, initialChats, sharedMedia } from "../data/chatData";

const chatStorageKey = "circleup.chat";
const wallpaperStorageKey = "circleup.wallpapers";

function readStorage(key, fallback) {
  try {
    const value = window.localStorage.getItem(key);
    return value ? JSON.parse(value) : fallback;
  } catch {
    return fallback;
  }
}

function requestedChatFromHash() {
  const raw = window.location.hash.split("/").pop();
  if (!raw || raw === "chat") return null;
  const value = decodeURIComponent(raw);
  if (value.startsWith("direct:")) {
    return { type: "direct", name: value.slice(7) };
  }
  if (value.startsWith("group:")) {
    return { type: "group", name: value.slice(6) };
  }
  return { id: value };
}

function createChatForRequest(request) {
  const name = request.name;
  const initials = name.split(/\s+/).map((part) => part[0]).join("").slice(0, 2).toUpperCase();
  const contact = request.type === "direct"
    ? chatContacts.find((item) => item.name === name)
    : null;
  const chat = {
    id: contact ? `chat-${contact.id}` : `chat-${request.type}-${name.toLowerCase().replace(/[^a-z0-9]+/g, "-")}`,
    type: request.type,
    name,
    initials,
    unread: 0,
    hidden: false,
    wallpaper: "light",
    messages: [],
  };
  if (request.type === "direct") {
    chat.contactId = contact?.id || "";
  } else {
    chat.members = [];
  }
  return chat;
}

function Highlight({ text, query, matchIndex, index }) {
  if (!query) return text;
  const parts = text.split(new RegExp(`(${query.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")})`, "gi"));
  return parts.map((part, partIndex) => (
    part.toLowerCase() === query.toLowerCase()
      ? <mark className={matchIndex === index ? "search-match search-match--active" : "search-match"} key={`${part}-${partIndex}`}>{part}</mark>
      : part
  ));
}

export default function ChatPage({ onOpenGroup, onNotify, forcedChatId }) {
  const [chats, setChats] = useState(() => {
    const stored = readStorage(chatStorageKey, initialChats);
    const request = forcedChatId ? { id: forcedChatId } : requestedChatFromHash();
    if (!request?.type) return stored;
    const existing = stored.find((chat) => chat.type === request.type && chat.name === request.name);
    return existing ? stored : [createChatForRequest(request), ...stored];
  });
  const [selectedId, setSelectedId] = useState(() => {
    const request = forcedChatId ? { id: forcedChatId } : requestedChatFromHash();
    const match = request?.type
      ? chats.find((chat) => chat.type === request.type && chat.name === request.name)
      : chats.find((chat) => chat.id === request?.id);
    return match?.id || chats[0]?.id || "";
  });
  const [hiddenView, setHiddenView] = useState(false);
  const [draft, setDraft] = useState("");
  const [chatSearch, setChatSearch] = useState("");
  const [globalSearch, setGlobalSearch] = useState("");
  const [searchOpen, setSearchOpen] = useState(false);
  const [matchIndex, setMatchIndex] = useState(0);
  const [mediaOpen, setMediaOpen] = useState(false);
  const [mediaTab, setMediaTab] = useState("Photos");
  const [mediaSearch, setMediaSearch] = useState("");
  const [contactsOpen, setContactsOpen] = useState(true);
  const [contactSearch, setContactSearch] = useState("");
  const [wallpapers, setWallpapers] = useState(() => readStorage(wallpaperStorageKey, {}));
  const [wallpaperMenu, setWallpaperMenu] = useState(false);
  const [upload, setUpload] = useState(null);
  const [notice, setNotice] = useState("");
  const [contextMenu, setContextMenu] = useState(null);
  const messageEnd = useRef(null);
  const uploadTimer = useRef(null);
  const longPressTimer = useRef(null);

  useEffect(() => {
    window.localStorage.setItem(chatStorageKey, JSON.stringify(chats));
  }, [chats]);

  useEffect(() => {
    window.localStorage.setItem(wallpaperStorageKey, JSON.stringify(wallpapers));
  }, [wallpapers]);

  useEffect(() => {
    messageEnd.current?.scrollIntoView({ behavior: "smooth" });
  }, [selectedId, chats]);

  useEffect(() => () => window.clearInterval(uploadTimer.current), []);

  useEffect(() => {
    function closeMenu() {
      setContextMenu(null);
    }
    document.addEventListener("pointerdown", closeMenu);
    return () => document.removeEventListener("pointerdown", closeMenu);
  }, []);

  const visibleChats = chats.filter((chat) => hiddenView ? chat.hidden : !chat.hidden);
  const selected = chats.find((chat) => chat.id === selectedId);
  const selectedContact = selected?.type === "direct"
    ? chatContacts.find((contact) => contact.id === selected.contactId || contact.name === selected.name)
    : null;
  const filteredContacts = chatContacts.filter((contact) => contact.name.toLowerCase().includes(contactSearch.toLowerCase()));
  const searchResults = useMemo(() => {
    if (!chatSearch.trim() || !selected) return [];
    const query = chatSearch.trim().toLowerCase();
    return selected.messages.filter((message) => message.text.toLowerCase().includes(query));
  }, [chatSearch, selected]);

  const globalResults = useMemo(() => {
    if (!globalSearch.trim()) return [];
    const query = globalSearch.trim().toLowerCase();
    return chats.flatMap((chat) => chat.messages.filter((message) => message.text.toLowerCase().includes(query)).map((message) => ({ ...message, chatName: chat.name, chatId: chat.id })));
  }, [globalSearch, chats]);

  function selectChat(id) {
    setSelectedId(id);
    setChats((items) => items.map((chat) => chat.id === id ? { ...chat, unread: 0 } : chat));
    setSearchOpen(false);
    setMatchIndex(0);
  }

  function sendMessage(event) {
    event?.preventDefault();
    const text = draft.trim();
    if (!text || !selected) return;
    const attachment = upload?.status === "complete"
      ? { name: upload.name, size: upload.size, type: upload.type, preview: upload.preview }
      : null;
    setChats((items) => items.map((chat) => chat.id === selected.id
      ? { ...chat, messages: [...chat.messages, { id: `m-${Date.now()}`, sender: "You", initials: "AM", text, time: "Now", own: true, attachment }] }
      : chat));
    setDraft("");
    setUpload(null);
    onNotify?.("Message sent");
  }

  function handleComposerKey(event) {
    if (event.key === "Enter" && !event.shiftKey) {
      event.preventDefault();
      sendMessage();
    }
  }

  function toggleHidden(chatId) {
    const chat = chats.find((item) => item.id === chatId);
    if (!chat) return;
    setChats((items) => items.map((item) => item.id === chatId ? { ...item, hidden: !item.hidden } : item));
    setNotice(chat.hidden ? "Chat unhidden." : "Chat hidden from the main list.");
    setContextMenu(null);
    if (selectedId === chatId) setSelectedId("");
  }

  function openContextMenu(chat, event) {
    event.prevent?.();
    event.preventDefault?.();
    const rect = event.currentTarget?.getBoundingClientRect?.();
    setContextMenu({
      chatId: chat.id,
      hidden: chat.hidden,
      left: rect?.left || event.clientX || 20,
      top: rect?.bottom || event.clientY || 20,
    });
  }

  function startLongPress(chat, event) {
    if (event.pointerType !== "touch") return;
    window.clearTimeout(longPressTimer.current);
    longPressTimer.current = window.setTimeout(() => {
      openContextMenu(chat, {
        preventDefault: () => {},
        currentTarget: event.currentTarget,
        clientX: event.clientX,
        clientY: event.clientY,
      });
    }, 520);
  }

  function stopLongPress() {
    window.clearTimeout(longPressTimer.current);
  }

  function chooseWallpaper(value) {
    setWallpapers((items) => ({ ...items, [selected.id]: value }));
    setWallpaperMenu(false);
  }

  function uploadCustomWallpaper(event) {
    const file = event.target.files?.[0];
    if (!file) return;
    const reader = new FileReader();
    reader.onload = () => chooseWallpaper(reader.result);
    reader.readAsDataURL(file);
  }

  function startUpload(event) {
    const file = event.target.files?.[0];
    if (!file) return;
    if (file.size > 5 * 1024 * 1024 * 1024) {
      setUpload({ name: file.name, size: `${(file.size / 1024 / 1024 / 1024).toFixed(1)} GB`, progress: 0, status: "error", error: "Files over 5 GB are not supported by this demo." });
      return;
    }
    setUpload({ name: file.name, size: `${(file.size / 1024 / 1024).toFixed(1)} MB`, progress: 0, status: "uploading", type: file.type, preview: null });
    if (file.type.startsWith("image/")) {
      const reader = new FileReader();
      reader.onload = () => setUpload((current) => current ? { ...current, preview: reader.result } : current);
      reader.readAsDataURL(file);
    }
    runUploadProgress();
  }

  function runUploadProgress() {
    window.clearInterval(uploadTimer.current);
    uploadTimer.current = window.setInterval(() => {
      setUpload((current) => {
        if (!current) return current;
        const progress = Math.min(100, current.progress + 7);
        if (progress === 100) window.clearInterval(uploadTimer.current);
        return { ...current, progress, status: progress === 100 ? "complete" : "uploading" };
      });
    }, 180);
  }

  function retryUpload() {
    setUpload((current) => current ? { ...current, status: "uploading", progress: 0, error: "" } : current);
    runUploadProgress();
  }

  function cancelUpload() {
    window.clearInterval(uploadTimer.current);
    setUpload((current) => current ? { ...current, status: "cancelled" } : current);
  }

  const wallpaper = wallpapers[selected?.id] || selected?.wallpaper || "light";
  const mediaItems = sharedMedia.filter((item) => item.type === mediaTab && item.name.toLowerCase().includes(mediaSearch.toLowerCase()));

  return (
    <div className="chat-page">
      <div className="chat-page-heading">
        <div><p className="eyebrow">Messages</p><h1>Chat</h1></div>
        <div className="chat-heading-actions">
          <input aria-label="Global chat search" value={globalSearch} onChange={(event) => setGlobalSearch(event.target.value)} placeholder="Search all chats..." />
          <button className="secondary-button" type="button" onClick={() => setHiddenView(!hiddenView)}>{hiddenView ? "Main chats" : "Hidden chats"}</button>
        </div>
        <div className="simulation-banner">Simulated messaging: conversations and notifications are stored locally in this demo.</div>
      </div>

      {globalSearch && (
        <div className="global-search-panel">
          <strong>{globalResults.length} global match{globalResults.length === 1 ? "" : "es"}</strong>
          {globalResults.map((result) => (
            <button type="button" key={`${result.chatId}-${result.id}`} onClick={() => selectChat(result.chatId)}>
              <span>{result.chatName}</span><small>{result.sender}: {result.text}</small>
            </button>
          ))}
        </div>
      )}

      <div className="chat-layout">
        <aside className="chat-list-panel">
          <div className="chat-list-heading"><h2>{hiddenView ? "Hidden chats" : "Conversations"}</h2><span>{visibleChats.length}</span></div>
          {visibleChats.length ? visibleChats.map((chat) => (
            <div className="conversation-list-row" key={chat.id}>
              <button
                className={selectedId === chat.id ? "chat-list-item chat-list-item--active" : "chat-list-item"}
                type="button"
                data-walkthrough={chat.type === "direct" ? "direct-chat" : undefined}
                onClick={() => selectChat(chat.id)}
                onContextMenu={(event) => openContextMenu(chat, event)}
                onPointerDown={(event) => startLongPress(chat, event)}
                onPointerUp={stopLongPress}
                onPointerCancel={stopLongPress}
              >
                <UserAvatar name={chat.name} size="medium" />
                <span><strong>{chat.name}</strong><small>{chat.type === "group" ? "Group" : "Direct"} · {chat.messages.at(-1)?.text}</small></span>
                {chat.unread > 0 && <b>{chat.unread}</b>}
              </button>
              <button className="conversation-menu-button" type="button" aria-label={`Options for ${chat.name}`} onClick={(event) => openContextMenu(chat, event)}>⋯</button>
            </div>
          )) : <p className="empty-copy">No conversations in this view.</p>}
          <div className="left-contacts">
            <h2>Contacts</h2>
            <input aria-label="Search contacts" value={contactSearch} onChange={(event) => setContactSearch(event.target.value)} placeholder="Find a contact..." />
            {filteredContacts.map((contact) => (
              <button className="contact-row" type="button" key={contact.id} onClick={() => {
                const existing = chats.find((chat) => chat.id === `chat-${contact.id}`);
                if (!existing) setChats((items) => [...items, { id: `chat-${contact.id}`, type: "direct", name: contact.name, initials: contact.initials, contactId: contact.id, unread: 0, hidden: false, wallpaper: "light", messages: [] }]);
                selectChat(`chat-${contact.id}`);
              }}>
                <UserAvatar name={contact.name} size="small" />
                <span><strong>{contact.name}</strong><small>{contact.status}</small></span>
                <i className={`presence presence--${contact.presence}`} />
              </button>
            ))}
          </div>
        </aside>

        <section className="conversation-panel">
          {selected ? (
            <>
              <header className="conversation-header">
                <div>
                  <strong>{selected.name}</strong>
                  <span className={`conversation-type conversation-type--${selected.type}`}>{selected.type === "group" ? "Group chat" : "Direct chat"}</span>
                  {selected.type === "group"
                    ? <button className="text-button" type="button" onClick={() => onOpenGroup?.(selected.name)}>View group details</button>
                    : <small>Direct conversation · presence simulated</small>}
                </div>
                <div>
                  <button className="text-button" type="button" onClick={() => setSearchOpen(!searchOpen)}>Search</button>
                  <button className="text-button" type="button" onClick={() => setMediaOpen(!mediaOpen)}>Media</button>
                  <button className="text-button" type="button" onClick={() => setWallpaperMenu(!wallpaperMenu)}>Wallpaper</button>
                </div>
              </header>

              {searchOpen && (
                <div className="conversation-search">
                  <input aria-label="Search this conversation" value={chatSearch} onChange={(event) => { setChatSearch(event.target.value); setMatchIndex(0); }} placeholder="Search messages..." />
                  <span>{searchResults.length} match{searchResults.length === 1 ? "" : "es"}</span>
                  <button type="button" disabled={!searchResults.length} onClick={() => setMatchIndex((matchIndex - 1 + searchResults.length) % searchResults.length)}>Previous</button>
                  <button type="button" disabled={!searchResults.length} onClick={() => setMatchIndex((matchIndex + 1) % searchResults.length)}>Next</button>
                </div>
              )}

              {wallpaperMenu && (
                <div className="wallpaper-menu">
                  {["light", "dark", "gradient", "pattern"].map((item) => <button className={`wallpaper-choice wallpaper-choice--${item}`} type="button" key={item} onClick={() => chooseWallpaper(item)}>{item}</button>)}
                  <label className="upload-button" htmlFor="custom-wallpaper">Custom<input id="custom-wallpaper" type="file" accept="image/*" onChange={uploadCustomWallpaper} /></label>
                  <button className="secondary-button" type="button" onClick={() => chooseWallpaper("light")}>Reset</button>
                </div>
              )}

              <div className={`message-area message-area--${wallpaper}`} style={wallpaper.startsWith("data:") ? { backgroundImage: `url(${wallpaper})` } : undefined}>
                {selected.messages.map((message) => (
                  <article className={message.own ? "message message--own" : "message"} key={message.id}>
                    {!message.own && <UserAvatar name={message.sender} size="small" />}
                    <div>
                      <strong>{message.sender}</strong>
                      <p><Highlight text={message.text} query={chatSearch} matchIndex={matchIndex} index={searchResults.findIndex((item) => item.id === message.id)} /></p>
                      {message.attachment && (
                        <div className="message-attachment">
                          {message.attachment.preview && <img src={message.attachment.preview} alt={message.attachment.name} />}
                          <a href={message.attachment.preview || "#"} download={message.attachment.name}>{message.attachment.name}</a>
                          <small>{message.attachment.size}</small>
                        </div>
                      )}
                      <small>{message.time}</small>
                    </div>
                  </article>
                ))}
                <div ref={messageEnd} />
              </div>

              {upload && (
                <div className="upload-progress">
                  <strong>{upload.name}</strong><small>{upload.size} · {upload.status}</small>
                  {upload.error && <small role="alert">{upload.error}</small>}
                  <progress max="100" value={upload.progress} />
                  <div>
                    {upload.status === "uploading" && <button type="button" onClick={cancelUpload}>Cancel</button>}
                    {(upload.status === "cancelled" || upload.status === "error") && <button type="button" onClick={retryUpload}>Retry</button>}
                    {upload.status === "complete" && <button type="button" onClick={() => setUpload(null)}>Dismiss</button>}
                  </div>
                </div>
              )}

              <form className="message-composer" onSubmit={sendMessage}>
                <label className="attachment-button" htmlFor="large-attachment" title="Simulated attachment upload">＋<input id="large-attachment" type="file" onChange={startUpload} /></label>
                <textarea data-walkthrough="group-chat-send" aria-label="Message" value={draft} onChange={(event) => setDraft(event.target.value)} onKeyDown={handleComposerKey} placeholder="Type a message... Shift+Enter for a new line" rows="2" />
                <button type="submit">Send</button>
              </form>
              <p className="helper-copy">Large attachments are simulated. Files up to 5 GB need backend storage and upload support; this demo never stores them in localStorage.</p>
            </>
          ) : <div className="state-card">Select a conversation to start chatting.</div>}
        </section>

        <aside className={contactsOpen ? "contacts-panel" : "contacts-panel contacts-panel--collapsed"}>
          <button className="contacts-collapse" type="button" onClick={() => setContactsOpen(!contactsOpen)}>{contactsOpen ? "Collapse contacts" : "Show contacts"}</button>
          {contactsOpen && selected && (
            <>
              <h2>{selected.type === "group" ? "Group details" : "Contact details"}</h2>
              <div className="details-profile">
                <UserAvatar name={selected.name} size="large" />
                <strong>{selected.name}</strong>
                <span className={`conversation-type conversation-type--${selected.type}`}>{selected.type === "group" ? "Group chat" : "Direct chat"}</span>
              </div>
              {selected.type === "direct" && selectedContact && (
                <div className="details-status">
                  <i className={`presence presence--${selectedContact.presence}`} />
                  <span>{selectedContact.status}</span>
                  <small>Presence is simulated.</small>
                </div>
              )}
              {selected.type === "group" && (
                <>
                  <h3>Members</h3>
                  {selected.members?.length ? selected.members.map((member) => <div className="details-member" key={member}><UserAvatar name={member} size="small" /><strong>{member}</strong></div>) : <p className="empty-copy">No member details in this mock chat.</p>}
                  <button type="button" onClick={() => onOpenGroup?.(selected.name)}>View group page</button>
                </>
              )}
            </>
          )}
        </aside>
      </div>

      {mediaOpen && (
        <section className="media-panel">
          <div className="panel-heading"><div><p className="eyebrow">Shared media</p><h2>Conversation files</h2></div><button className="text-button" type="button" onClick={() => setMediaOpen(false)}>Close</button></div>
          <div className="media-tabs">{["Photos", "Videos", "Audio", "Documents"].map((tab) => <button className={mediaTab === tab ? "tab-active" : ""} type="button" key={tab} onClick={() => setMediaTab(tab)}>{tab}</button>)}</div>
          <input aria-label="Search media" value={mediaSearch} onChange={(event) => setMediaSearch(event.target.value)} placeholder="Search file name..." />
          <div className="media-grid">{mediaItems.map((item) => <article key={item.id}>{item.type === "Photos" && <img src={item.url} alt="" />}<strong>{item.name}</strong><small>{item.size}</small><a href={item.url} download={item.name}>Download</a></article>)}</div>
          {!mediaItems.length && <p className="empty-copy">No media matches this search.</p>}
        </section>
      )}
      {notice && <p className="notice" role="status">{notice}</p>}
      {contextMenu && (
        <div className="chat-context-menu" role="menu" style={{ left: contextMenu.left, top: contextMenu.top }}>
          <button type="button" role="menuitem" onClick={() => toggleHidden(contextMenu.chatId)}>{contextMenu.hidden ? "Unhide Chat" : "Hide Chat"}</button>
          <button type="button" role="menuitem" disabled title="Unavailable until a real chat lock implementation is provided">Lock Chat — unavailable demo</button>
          <small>Lock Chat is not protection until backend encryption and authentication are implemented.</small>
        </div>
      )}
    </div>
  );
}
