const baseUrl = (import.meta.env.VITE_USER_SERVICE_URL || "http://127.0.0.1:9080/users").replace(/\/$/, "");
const accessTokenKey = "circleup.accessToken";

function detailMessage(body, fallback) {
  if (typeof body?.detail === "string") return body.detail;
  if (Array.isArray(body?.detail)) {
    return body.detail.map((item) => item.msg || item.message).filter(Boolean).join(" ");
  }
  return body?.message || fallback;
}

export function getAccessToken() {
  return window.localStorage.getItem(accessTokenKey);
}

export function setAccessToken(token) {
  window.localStorage.setItem(accessTokenKey, token);
}

export const authApi = {
  async login(email, password) {
    const response = await fetch(`${baseUrl}/login`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ email, password }),
    });
    const body = await response.json().catch(() => null);
    if (!response.ok) {
      throw new Error(detailMessage(body, `Sign-in failed (${response.status}).`));
    }
    if (!body?.access_token) {
      throw new Error("The sign-in response did not contain an access token.");
    }
    setAccessToken(body.access_token);
    return body;
  },
};
