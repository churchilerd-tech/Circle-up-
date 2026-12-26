import { useEffect, useLayoutEffect, useState } from "react";
import StatusPage from "../components/StatusPage";

const userServiceBaseUrl = (
  import.meta.env.VITE_USER_SERVICE_URL || "/user-service"
).replace(/\/$/, "");

const statusMessages = {
  pending: "We're verifying your email address. This may take a moment.",
  success: "Your email address has been verified. You can now sign in.",
  error: "This verification link is invalid or could not be verified.",
  expired: "This verification link has expired. Request a new verification email.",
};

const verificationRequests = new Map();

function verifyEmailToken(token) {
  const existingRequest = verificationRequests.get(token);
  if (existingRequest) return existingRequest;

  const request = fetch(`${userServiceBaseUrl}/verify-email`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ token }),
  })
    .then(async (response) => {
      const result = await response.json().catch(() => ({}));
      if (response.ok) return "success";
      if (response.status === 400 && /expired/i.test(result.detail || "")) {
        return "expired";
      }
      return "error";
    })
    .catch(() => "error")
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
  const status = !token
    ? "error"
    : verification?.token === token
      ? verification.status
      : "pending";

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

  useEffect(() => {
    if (!token) return undefined;

    let cancelled = false;
    verifyEmailToken(token).then((status) => {
      if (!cancelled) setVerification({ token, status });
    });

    return () => {
      cancelled = true;
    };
  }, [token]);

  return (
    <StatusPage
      state={status}
      message={statusMessages[status]}
      focusHeading
    />
  );
}
