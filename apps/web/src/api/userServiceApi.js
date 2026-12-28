const userServiceBaseUrl = (
  import.meta.env.VITE_USER_SERVICE_URL || "/user-service"
).replace(/\/$/, "");

const accessTokenStorageKey = "circleup.accessToken";

function tokenPayload(token) {
  const parts = token.split(".");
  if (parts.length !== 3) return null;

  try {
    const encodedPayload = parts[1].replace(/-/g, "+").replace(/_/g, "/");
    const paddedPayload = encodedPayload.padEnd(
      encodedPayload.length + ((4 - (encodedPayload.length % 4)) % 4),
      "=",
    );
    const payload = JSON.parse(window.atob(paddedPayload));
    return typeof payload.exp === "number" ? payload : null;
  } catch {
    return null;
  }
}

function tokenExpiry(token) {
  const payload = tokenPayload(token);
  return payload ? payload.exp * 1000 : null;
}

export function getAccessToken() {
  const token = window.sessionStorage.getItem(accessTokenStorageKey);
  if (!token) return null;

  const expiresAt = tokenExpiry(token);
  if (!expiresAt || expiresAt <= Date.now()) {
    clearAccessToken();
    return null;
  }

  return token;
}

export function getAccessTokenExpiry() {
  const token = getAccessToken();
  return token ? tokenExpiry(token) : null;
}

export function setAccessToken(token) {
  if (typeof token !== "string" || !tokenExpiry(token) || tokenExpiry(token) <= Date.now()) {
    throw new Error("The User Service returned an invalid access token.");
  }
  window.sessionStorage.setItem(accessTokenStorageKey, token);
}

export function clearAccessToken() {
  window.sessionStorage.removeItem(accessTokenStorageKey);
}

export class UserServiceError extends Error {
  constructor(message, status, detail) {
    super(message);
    this.name = "UserServiceError";
    this.status = status;
    this.detail = detail;
  }
}

function errorMessage(body, status) {
  const detail = body?.detail;
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail)) {
    const messages = detail
      .map((item) => item?.msg)
      .filter((message) => typeof message === "string");
    if (messages.length) return messages.join(" ");
  }
  if (typeof body?.message === "string") return body.message;
  return `User Service request failed (${status}).`;
}

export async function requestUserService(path, options = {}) {
  const { auth = true, ...requestOptions } = options;
  const headers = new Headers(requestOptions.headers || {});
  const token = auth ? getAccessToken() : null;

  if (!headers.has("Content-Type") && requestOptions.body) {
    headers.set("Content-Type", "application/json");
  }
  if (token) headers.set("Authorization", `Bearer ${token}`);

  const response = await fetch(`${userServiceBaseUrl}${path}`, {
    credentials: "same-origin",
    ...requestOptions,
    headers,
  });
  const body = await response.json().catch(() => null);

  if (!response.ok) {
    if (response.status === 401 && token) {
      clearAccessToken();
      window.dispatchEvent(new Event("circleup:auth-expired"));
    }
    throw new UserServiceError(
      errorMessage(body, response.status),
      response.status,
      body?.detail,
    );
  }

  return body;
}

export async function registerUser(user) {
  return requestUserService("/register", {
    auth: false,
    method: "POST",
    body: JSON.stringify(user),
  });
}

export async function loginUser(email, password) {
  const result = await requestUserService("/login", {
    auth: false,
    method: "POST",
    body: JSON.stringify({ email, password }),
  });

  if (result?.token_type?.toLowerCase() !== "bearer") {
    throw new Error("The User Service returned an unsupported token type.");
  }

  setAccessToken(result.access_token);
  return result;
}

export async function resendVerificationEmail(email) {
  return requestUserService("/resend-verification", {
    auth: false,
    method: "POST",
    body: JSON.stringify({ email }),
  });
}

export async function requestPasswordReset(email) {
  const result = await requestUserService("/forgot-password", {
    auth: false,
    method: "POST",
    body: JSON.stringify({ email }),
  });

  if (
    result?.message !==
    "If the email is registered, a password reset link will be sent."
  ) {
    throw new Error("The User Service did not confirm the reset request.");
  }

  return result;
}

export async function resetPassword(token, newPassword) {
  const result = await requestUserService("/reset-password", {
    auth: false,
    method: "POST",
    body: JSON.stringify({ token, new_password: newPassword }),
  });

  if (
    result?.message !==
    "Password reset successfully. Please login again."
  ) {
    throw new Error("The User Service did not confirm the password reset.");
  }

  return result;
}

export async function verifyEmail(token) {
  const result = await requestUserService("/verify-email", {
    auth: false,
    method: "POST",
    body: JSON.stringify({ token }),
  });

  if (result?.message !== "Email verified successfully") {
    throw new Error("The User Service did not confirm email verification.");
  }

  return result;
}

export async function logoutUser() {
  await requestUserService("/logout", { method: "POST" });
  clearAccessToken();
}
