import { useState } from "react";
import { supportedLanguages } from "../i18n/languages";

export default function SettingsPage({ language, onLanguageChange, onReplayTutorial }) {
  const [notice, setNotice] = useState("");
  const [backupStatus, setBackupStatus] = useState(() => window.localStorage.getItem("circleup.backupDate") || "No backup yet");
  const [restoreFile, setRestoreFile] = useState("");

  function exportBackup() {
    try {
      const chats = window.localStorage.getItem("circleup.chat") || "[]";
      const blob = new Blob([JSON.stringify({ exportedAt: new Date().toISOString(), chats: JSON.parse(chats) }, null, 2)], { type: "application/json" });
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = "circleup-chat-demo-backup.json";
      link.click();
      URL.revokeObjectURL(url);
      const date = new Date().toLocaleString();
      window.localStorage.setItem("circleup.backupDate", date);
      setBackupStatus(date);
      setNotice("Demo backup exported.");
    } catch {
      setNotice("Demo chat data is invalid and could not be exported.");
    }
  }

  function restoreBackup(event) {
    const file = event.target.files?.[0];
    if (!file) return;
    const reader = new FileReader();
    reader.onload = () => {
      try {
        const data = JSON.parse(reader.result);
        if (!Array.isArray(data.chats)) throw new Error("Invalid");
        window.localStorage.setItem("circleup.chat", JSON.stringify(data.chats));
        setRestoreFile(file.name);
        setNotice("Demo backup restored. Reload Chat to see it.");
      } catch {
        setNotice("This backup file is not a valid CircleUp demo export.");
      }
    };
    reader.readAsText(file);
  }

  return (
    <>
      <div className="page-heading"><div><p className="eyebrow">Preferences</p><h1>Settings</h1><p className="subtitle">Manage language, tutorial, notifications and demo backup.</p></div></div>
      {notice && <p className="notice" role="status">{notice}</p>}
      <div className="settings-layout">
        <section className="panel">
          <h2>Language</h2>
          <label htmlFor="language-select">App language</label>
          <select id="language-select" value={language} onChange={(event) => onLanguageChange(event.target.value)}>
            {supportedLanguages.map((item) => <option value={item.code} key={item.code}>{item.label}</option>)}
          </select>
        </section>
        <section className="panel">
          <h2>Tutorial</h2>
          <p>Replay the first-time CircleUp introduction.</p>
          <button type="button" onClick={onReplayTutorial}>Replay Tutorial</button>
        </section>
        <section className="panel">
          <h2>Chat Lock</h2>
          <p className="helper-copy">Unavailable until a real implementation is provided. A visual toggle would not protect chats, so no lock control is shown.</p>
        </section>
        <section className="panel backup-panel">
          <h2>Chat backup & restore</h2>
          <p><strong>Last backup:</strong> {backupStatus}</p>
          <p className="helper-copy">Backup and restore are simulated demo operations for mock chat history. Real encrypted backups require backend storage and authentication.</p>
          <button type="button" onClick={exportBackup}>Export demo backup</button>
          <label className="upload-button" htmlFor="restore-backup">Restore demo export<input id="restore-backup" type="file" accept=".json,application/json" onChange={restoreBackup} /></label>
          {restoreFile && <small>Selected: {restoreFile}</small>}
        </section>
      </div>
    </>
  );
}
