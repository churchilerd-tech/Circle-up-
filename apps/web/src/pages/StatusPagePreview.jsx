import { useState } from "react";
import StatusPage from "../components/StatusPage";

const previewStates = [
  { id: "success", label: "Success" },
  { id: "pending", label: "Pending" },
  { id: "error", label: "Error" },
  { id: "expired", label: "Expired" },
];

export default function StatusPagePreview() {
  const [state, setState] = useState("pending");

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
            aria-label={`Show ${item.label} status`}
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
        actionAriaLabel={state === "pending" ? "Check pending status again" : "Continue from status page"}
        onAction={() => setState("pending")}
      />
    </div>
  );
}
