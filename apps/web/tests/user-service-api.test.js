import assert from "node:assert/strict";
import { after, beforeEach, test } from "node:test";
import { fileURLToPath } from "node:url";
import React from "react";
import { renderToStaticMarkup } from "react-dom/server";
import react from "@vitejs/plugin-react";
import { createServer } from "vite";

const root = fileURLToPath(new URL("..", import.meta.url));
const vite = await createServer({
  configFile: false,
  root,
  plugins: [react()],
  server: { middlewareMode: true, hmr: false },
  appType: "custom",
});
const userServiceApi = await vite.ssrLoadModule("/src/api/userServiceApi.js");
const { profileApi } = await vite.ssrLoadModule("/src/api/profileApi.js");
const { default: StatusPagePreview } = await vite.ssrLoadModule(
  "/src/pages/StatusPagePreview.jsx",
);
const { default: EmailVerificationPage } = await vite.ssrLoadModule(
  "/src/pages/EmailVerificationPage.jsx",
);
const originalWindow = globalThis.window;
const originalFetch = globalThis.fetch;

function createStorage() {
  const values = new Map();
  return {
    getItem: (key) => values.get(key) || null,
    setItem: (key, value) => values.set(key, value),
    removeItem: (key) => values.delete(key),
  };
}

function createWindow() {
  const events = [];
  return {
    atob: globalThis.atob,
    sessionStorage: createStorage(),
    dispatchEvent: (event) => events.push(event.type),
    events,
  };
}

function tokenWithExpiry(expiresAt) {
  const payload = btoa(JSON.stringify({ exp: expiresAt }))
    .replace(/=/g, "")
    .replace(/\+/g, "-")
    .replace(/\//g, "_");
  return `header.${payload}.signature`;
}

beforeEach(() => {
  globalThis.window = createWindow();
});

after(async () => {
  globalThis.fetch = originalFetch;
  if (originalWindow === undefined) {
    delete globalThis.window;
  } else {
    globalThis.window = originalWindow;
  }
  await vite.close();
});

test("login sends credentials and keeps the returned bearer token for this tab", async () => {
  const accessToken = tokenWithExpiry(Math.floor(Date.now() / 1000) + 60);
  let request;
  globalThis.fetch = async (url, options) => {
    request = { url, options };
    return new Response(JSON.stringify({
      access_token: accessToken,
      token_type: "bearer",
    }), { status: 200 });
  };

  await userServiceApi.loginUser("member@example.com", "correct-horse");

  assert.match(request.url, /\/login$/);
  assert.deepEqual(JSON.parse(request.options.body), {
    email: "member@example.com",
    password: "correct-horse",
  });
  assert.equal(request.options.headers.get("Authorization"), null);
  assert.equal(userServiceApi.getAccessToken(), accessToken);
});

test("protected requests send the access token as a bearer token", async () => {
  const accessToken = tokenWithExpiry(Math.floor(Date.now() / 1000) + 60);
  userServiceApi.setAccessToken(accessToken);
  let request;
  globalThis.fetch = async (url, options) => {
    request = { url, options };
    return new Response(JSON.stringify({ username: "Member" }), { status: 200 });
  };

  await userServiceApi.requestUserService("/profile");

  assert.match(request.url, /\/profile$/);
  assert.equal(request.options.headers.get("Authorization"), `Bearer ${accessToken}`);
});

test("profile updates use bearer auth and the User Service field names", async () => {
  const accessToken = tokenWithExpiry(Math.floor(Date.now() / 1000) + 60);
  userServiceApi.setAccessToken(accessToken);
  let request;
  globalThis.fetch = async (url, options) => {
    request = { url, options };
    return new Response(JSON.stringify({
      username: "Member",
      email: "member@example.com",
      avatar_url: "https://example.test/avatar.png",
    }), { status: 200 });
  };

  const profile = await profileApi.updateProfile({
    username: "Member",
    bio: "A short bio",
    avatarUrl: "https://example.test/avatar.png",
  });

  assert.match(request.url, /\/profile$/);
  assert.equal(request.options.method, "PUT");
  assert.equal(request.options.headers.get("Authorization"), `Bearer ${accessToken}`);
  assert.deepEqual(JSON.parse(request.options.body), {
    username: "Member",
    bio: "A short bio",
    avatar_url: "https://example.test/avatar.png",
  });
  assert.equal(profile.avatarUrl, "https://example.test/avatar.png");
});

test("expired access tokens are cleared and rejected before a protected request", async () => {
  const expiredToken = tokenWithExpiry(Math.floor(Date.now() / 1000) - 1);
  userServiceApi.setAccessToken(tokenWithExpiry(Math.floor(Date.now() / 1000) + 60));
  window.sessionStorage.setItem("circleup.accessToken", expiredToken);

  assert.equal(userServiceApi.getAccessToken(), null);
  assert.equal(window.sessionStorage.getItem("circleup.accessToken"), null);
});

test("a protected request rejected with 401 clears auth and reports expiration", async () => {
  const accessToken = tokenWithExpiry(Math.floor(Date.now() / 1000) + 60);
  userServiceApi.setAccessToken(accessToken);
  globalThis.fetch = async () => new Response(
    JSON.stringify({ detail: "Token has been revoked" }),
    { status: 401 },
  );

  await assert.rejects(
    userServiceApi.requestUserService("/profile"),
    { status: 401, message: "Token has been revoked" },
  );
  assert.equal(userServiceApi.getAccessToken(), null);
  assert.deepEqual(window.events, ["circleup:auth-expired"]);
});

test("email verification sends the token in the POST JSON body", async () => {
  let request;
  globalThis.fetch = async (url, options) => {
    request = { url, options };
    return new Response(JSON.stringify({ message: "Email verified successfully" }), {
      status: 200,
    });
  };

  const result = await userServiceApi.verifyEmail("token-value");

  assert.match(request.url, /\/verify-email$/);
  assert.equal(request.options.method, "POST");
  assert.equal(request.options.headers.get("Content-Type"), "application/json");
  assert.equal(request.options.headers.has("Authorization"), false);
  assert.deepEqual(JSON.parse(request.options.body), { token: "token-value" });
  assert.deepEqual(result, { message: "Email verified successfully" });
});

test("email verification requires the backend success confirmation", async () => {
  globalThis.fetch = async () => new Response(
    JSON.stringify({ message: "Request accepted" }),
    { status: 200 },
  );

  await assert.rejects(
    userServiceApi.verifyEmail("token-value"),
    /did not confirm email verification/,
  );
});

test("password reset request uses the User Service forgot-password contract", async () => {
  let request;
  globalThis.fetch = async (url, options) => {
    request = { url, options };
    return new Response(JSON.stringify({
      message: "If the email is registered, a password reset link will be sent.",
    }), { status: 200 });
  };

  const result = await userServiceApi.requestPasswordReset("member@example.com");

  assert.match(request.url, /\/forgot-password$/);
  assert.equal(request.options.method, "POST");
  assert.equal(request.options.headers.get("Content-Type"), "application/json");
  assert.equal(request.options.headers.has("Authorization"), false);
  assert.deepEqual(JSON.parse(request.options.body), { email: "member@example.com" });
  assert.deepEqual(result, {
    message: "If the email is registered, a password reset link will be sent.",
  });
});

test("password reset submits the token and password and requires backend confirmation", async () => {
  let request;
  globalThis.fetch = async (url, options) => {
    request = { url, options };
    return new Response(JSON.stringify({
      message: "Password reset successfully. Please login again.",
    }), { status: 200 });
  };

  const result = await userServiceApi.resetPassword(
    "test-reset-token",
    "new-password-example",
  );

  assert.match(request.url, /\/reset-password$/);
  assert.equal(request.options.method, "POST");
  assert.equal(request.options.headers.get("Content-Type"), "application/json");
  assert.equal(request.options.headers.has("Authorization"), false);
  assert.deepEqual(JSON.parse(request.options.body), {
    token: "test-reset-token",
    new_password: "new-password-example",
  });
  assert.equal(result.message, "Password reset successfully. Please login again.");
});

test("password reset does not accept a generic success-shaped response", async () => {
  globalThis.fetch = async () => new Response(
    JSON.stringify({ message: "Request accepted" }),
    { status: 200 },
  );

  await assert.rejects(
    userServiceApi.resetPassword("test-reset-token", "new-password-example"),
    /did not confirm the password reset/,
  );
});

test("status page preview does not default to a false success state", () => {
  const markup = renderToStaticMarkup(
    React.createElement(StatusPagePreview),
  );

  assert.match(markup, /Almost there/);
  assert.doesNotMatch(markup, /You're all set/);
});

test("registration exposes User Service validation errors to the form", async () => {
  globalThis.fetch = async () => new Response(
    JSON.stringify({ detail: "Email already registered" }),
    { status: 400 },
  );

  await assert.rejects(
    userServiceApi.registerUser({ email: "member@example.com" }),
    { status: 400, message: "Email already registered" },
  );
});

test("resend verification sends the email in the POST JSON body without auth", async () => {
  let request;
  globalThis.fetch = async (url, options) => {
    request = { url, options };
    return new Response(JSON.stringify({ message: "Verification email sent" }), {
      status: 200,
    });
  };

  const result = await userServiceApi.resendVerificationEmail("member@example.com");

  assert.match(request.url, /\/resend-verification$/);
  assert.equal(request.options.method, "POST");
  assert.equal(request.options.headers.get("Content-Type"), "application/json");
  assert.equal(request.options.headers.has("Authorization"), false);
  assert.deepEqual(JSON.parse(request.options.body), { email: "member@example.com" });
  assert.deepEqual(result, { message: "Verification email sent" });
});

test("resend verification surfaces the backend rate-limit detail", async () => {
  globalThis.fetch = async () => new Response(
    JSON.stringify({ detail: "Please wait before requesting another verification email" }),
    { status: 429 },
  );

  await assert.rejects(
    userServiceApi.resendVerificationEmail("member@example.com"),
    { status: 429, message: "Please wait before requesting another verification email" },
  );
});

test("verification page starts in pending state while the link is checked", () => {
  globalThis.window = {
    ...createWindow(),
    location: { href: "http://localhost:5174/#status-page?token=bad", hash: "#status-page?token=bad", search: "", pathname: "/" },
    history: { state: null, replaceState: () => {} },
  };

  const markup = renderToStaticMarkup(
    React.createElement(EmailVerificationPage, { token: "bad" }),
  );

  assert.match(markup, /status-page--pending/);
  assert.doesNotMatch(markup, /Resend verification email/);
});

test("verification page keeps the token out of the rendered output", () => {
  globalThis.window = {
    ...createWindow(),
    location: { href: "http://localhost:5174/#status-page?token=bad", hash: "#status-page?token=bad", search: "", pathname: "/" },
    history: { state: null, replaceState: () => {} },
  };

  const markup = renderToStaticMarkup(
    React.createElement(EmailVerificationPage, { token: "secret-token-value" }),
  );

  assert.doesNotMatch(markup, /secret-token-value/);
});
