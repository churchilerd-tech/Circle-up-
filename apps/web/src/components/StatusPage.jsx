import { useEffect, useId, useRef } from "react";

const statusContent = {
  success: {
    label: "Success",
    heading: "You're all set",
    message: "Your email has been successfully verified. Your CircleUp account is ready!",
    icon: "✓",
  },
  pending: {
    label: "Pending",
    heading: "Almost there",
    message: "Your request is being processed. This may take a moment.",
    icon: "◷",
  },
  error: {
    label: "Error",
    heading: "Something went wrong",
    message: "We couldn't complete your request. Please try again.",
    icon: "! ",
  },
  expired: {
    label: "Expired",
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
  actionAriaLabel,
  onAction,
  focusHeading = false,
}) {
  const normalizedState = statusContent[state] ? state : "success";
  const content = statusContent[normalizedState];
  const statusHeading = heading || content.heading;
  const statusMessage = message || content.message;
  const headingId = useId();
  const urgentStatus = normalizedState === "error" || normalizedState === "expired";
  const headingRef = useRef(null);

  useEffect(() => {
    if (focusHeading) headingRef.current?.focus();
  }, [focusHeading]);

  return (
    <main className={`status-page status-page--${normalizedState}`}>
      <div className="status-gradient status-gradient--one" aria-hidden="true" />
      <div className="status-gradient status-gradient--two" aria-hidden="true" />
      <section className="status-card" aria-labelledby={headingId}>
        <div className="brand-mark status-logo" aria-hidden="true">C</div>
        <p className="eyebrow">CIRCLEUP</p>
        <div
          className={`status-icon status-icon--${normalizedState}`}
          role="img"
          aria-label={`${content.label} status`}
        >
          {content.icon}
        </div>
        <div
          role={urgentStatus ? "alert" : "status"}
          aria-live={urgentStatus ? "assertive" : "polite"}
          aria-atomic="true"
        >
          <h1
            id={headingId}
            ref={headingRef}
            tabIndex={focusHeading ? -1 : undefined}
          >
            {statusHeading}
          </h1>
          <p className="status-message">{statusMessage}</p>
        </div>
        {onAction && (
          <button
            className="status-primary-button"
            type="button"
            aria-label={actionAriaLabel || `${actionLabel}: ${statusHeading}`}
            onClick={onAction}
          >
            {actionLabel}
          </button>
        )}
      </section>
    </main>
  );
}
