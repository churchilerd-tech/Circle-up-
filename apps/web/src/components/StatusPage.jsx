import { useEffect, useRef } from "react";

const statusContent = {
  success: {
    heading: "You're all set",
    message: "Your CircleUp account has been updated successfully.",
    icon: "✓",
  },
  pending: {
    heading: "Almost there",
    message: "Your request is being processed. This may take a moment.",
    icon: "◷",
  },
  error: {
    heading: "Something went wrong",
    message: "We couldn't complete your request. Please try again.",
    icon: "! ",
  },
  expired: {
    heading: "This link has expired",
    message: "For your security, request links are only available for a limited time.",
    icon: "⌛",
  },
};

export default function StatusPage({
  state = "success",
  heading,
  message,
  actionLabel = "Continue",
  onAction,
  focusHeading = false,
}) {
  const content = statusContent[state] || statusContent.success;
  const statusHeading = heading || content.heading;
  const statusMessage = message || content.message;
  const urgentStatus = state === "error" || state === "expired";
  const headingRef = useRef(null);

  useEffect(() => {
    if (focusHeading) headingRef.current?.focus();
  }, [focusHeading]);

  return (
    <main className={`status-page status-page--${state}`}>
      <div className="status-gradient status-gradient--one" aria-hidden="true" />
      <div className="status-gradient status-gradient--two" aria-hidden="true" />
      <section className="status-card" aria-labelledby="status-heading">
        <div className="brand-mark status-logo" aria-hidden="true">C</div>
        <p className="eyebrow">CIRCLEUP</p>
        <div
          className={`status-icon status-icon--${state}`}
          role="img"
          aria-label={`${state} status`}
        >
          {content.icon}
        </div>
        <div
          role={urgentStatus ? "alert" : "status"}
          aria-live={urgentStatus ? "assertive" : "polite"}
          aria-atomic="true"
        >
          <h1
            id="status-heading"
            ref={headingRef}
            tabIndex={focusHeading ? -1 : undefined}
          >
            {statusHeading}
          </h1>
          <p className="status-message">{statusMessage}</p>
        </div>
        {onAction && (
          <button className="status-primary-button" type="button" onClick={onAction}>
            {actionLabel}
          </button>
        )}
      </section>
    </main>
  );
}
