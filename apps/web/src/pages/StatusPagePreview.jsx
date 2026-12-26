import { useState } from "react";
import StatusPage from "../components/StatusPage";

const previewStates = [
  { id: "success", label: "Success" },
  { id: "pending", label: "Pending" },
  { id: "error", label: "Error" },
  { id: "expired", label: "Expired" },
];

export default function StatusPagePreview() {
  const [state, setState] = useState("success");

  return (
    <div className="status-preview">
      <div
        className="status-preview-controls"
        role="group"
        aria-label="Status page preview"
      >
        {previewStates.map((item) => (
          <button
            key={item.id}
            type="button"
            aria-pressed={state === item.id}
            className={state === item.id ? "status-preview-button status-preview-button--active" : "status-preview-button"}
            onClick={() => setState(item.id)}
          >
            {item.label}
          </button>
        ))}
      </div>
      <StatusPage
        state={state}
        actionLabel={state === "pending" ? "Check again" : "Continue"}
        onAction={() => setState(state === "expired" ? "success" : "pending")}
      />
    </div>
  );
}
