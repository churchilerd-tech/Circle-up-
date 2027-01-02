import { useLayoutEffect, useState } from "react";
import StatusPage from "../components/StatusPage";
import { resendVerificationEmail, verifyEmail } from "../api/userServiceApi";

const statusMessages = {
  pending: "We're verifying your email address. This may take a moment.",
  success: "Your email address has been verified. You can now sign in.",
  error: "This verification link is invalid or has already been used. Request a new verification email to try again.",
  expired: "This verification link has expired. Request a new verification email to try again.",
};

const verificationRequests = new Map();

function verifyEmailToken(token) {
  const existingRequest = verificationRequests.get(token);
  if (existingRequest) return existingRequest;

  const request = verifyEmail(token)
    .then(() => "success")
    .catch((error) => {
      if (error.status === 400 && /expired/i.test(error.detail || "")) {
        return "expired";
      }
      return "error";
    })
    .finally(() => {
      if (verificationRequests.get(token) === request) {
        verificationRequests.delete(token);
      }
    });

  verificationRequests.set(token, request);
  return request;
}

export default function EmailVerificationPage({ token }) {
  const [verification, setVerification] = useState(null);
  const [verifyBusy, setVerifyBusy] = useState(false);
  const [resendOpen, setResendOpen] = useState(false);
  const [resendEmail, setResendEmail] = useState("");
  const [resendBusy, setResendBusy] = useState(false);
  const [resendFeedback, setResendFeedback] = useState({ kind: "", text: "" });
  const status = !token
    ? "error"
    : verification?.token === token
      ? verification.status
      : "pending";
  const canResend = status === "error" || status === "expired";

  useLayoutEffect(() => {
    const url = new URL(window.location.href);
    let tokenRemoved = url.searchParams.has("token");
    url.searchParams.delete("token");

    const fragment = url.hash.slice(1);
    const queryIndex = fragment.indexOf("?");
    if (queryIndex !== -1) {
      const route = fragment.slice(0, queryIndex);
      const fragmentParams = new URLSearchParams(
        fragment.slice(queryIndex + 1),
      );
      if (fragmentParams.has("token")) {
        fragmentParams.delete("token");
        const remainingParams = fragmentParams.toString();
        url.hash = `${route}${remainingParams ? `?${remainingParams}` : ""}`;
        tokenRemoved = true;
      }
    }

    if (tokenRemoved) {
      window.history.replaceState(
        window.history.state,
        "",
        `${url.pathname}${url.search}${url.hash}`,
      );
    }
  }, []);

  async function handleVerify() {
    if (!token || verifyBusy) return;

    setVerifyBusy(true);
    const result = await verifyEmailToken(token);
    setVerification({ token, status: result });
    if (result === "success") {
      window.sessionStorage.removeItem("circleup.emailVerificationToken");
    }
    setVerifyBusy(false);
  }

  async function handleResend(event) {
    event.preventDefault();
    const email = resendEmail.trim();
    if (!email) return;

    setResendBusy(true);
    setResendFeedback({ kind: "", text: "" });
    try {
      const response = await resendVerificationEmail(email);
      setResendFeedback({
        kind: "status",
        text: response.message || "Verification email request completed.",
      });
      setResendOpen(false);
    } catch (error) {
      setResendFeedback({
        kind: "error",
        text: error.message || "Could not resend the verification email.",
      });
    } finally {
      setResendBusy(false);
    }
  }

  return (
    <>
      <StatusPage
        state={status}
        message={statusMessages[status]}
        focusHeading
        actionLabel={status === "success" ? "Sign In" : canResend ? "Resend verification email" : verifyBusy ? "Verifying…" : "Verify email"}
        actionAriaLabel={status === "success" ? "Sign In" : canResend ? "Resend verification email" : verifyBusy ? "Verifying email address" : "Verify email address"}
        onAction={status === "success" ? () => { window.location.hash = "signin"; } : canResend ? () => setResendOpen(true) : handleVerify}
      />
      {canResend && resendOpen && (
        <form className="status-resend" onSubmit={handleResend}>
          <label htmlFor="resend-email">Account email</label>
          <input
            id="resend-email"
            name="email"
            type="email"
            placeholder="you@example.com"
            autoComplete="email"
            value={resendEmail}
            onChange={(event) => setResendEmail(event.target.value)}
            required
          />
          <button type="submit" disabled={resendBusy}>
            {resendBusy ? "Sending…" : "Send verification email"}
          </button>
        </form>
      )}
      {resendFeedback.text && (
        <p
          className={`status-resend-feedback form-message--${resendFeedback.kind}`}
          role={resendFeedback.kind === "error" ? "alert" : "status"}
        >
          {resendFeedback.text}
        </p>
      )}
    </>
  );
}
