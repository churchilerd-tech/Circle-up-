import assert from "node:assert/strict";
import { after, test } from "node:test";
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
  server: { middlewareMode: true },
  appType: "custom",
});
const { default: StatusPage } = await vite.ssrLoadModule(
  "/src/components/StatusPage.jsx",
);

after(async () => {
  await vite.close();
});

for (const state of ["pending", "success", "expired", "error"]) {
  test(`${state} verification status has accessible text and announcement semantics`, () => {
    const heading = `${state} verification heading`;
    const message = `${state} verification message`;
    const markup = renderToStaticMarkup(
      React.createElement(StatusPage, { state, heading, message }),
    );
    const urgentStatus = state === "expired" || state === "error";

    assert.match(markup, new RegExp(`role="${urgentStatus ? "alert" : "status"}"`));
    assert.match(
      markup,
      new RegExp(`aria-live="${urgentStatus ? "assertive" : "polite"}"`),
    );
    assert.match(markup, /aria-atomic="true"/);
    assert.ok(markup.includes(heading));
    assert.ok(markup.includes(message));
  });
}

test("status action has a meaningful native button label", () => {
  const markup = renderToStaticMarkup(
    React.createElement(StatusPage, {
      state: "expired",
      actionLabel: "Request a new verification email",
      onAction: () => {},
    }),
  );

  assert.match(markup, /<button[^>]*>Request a new verification email<\/button>/);
});

test("verification heading can receive programmatic focus without entering Tab order", () => {
  const markup = renderToStaticMarkup(
    React.createElement(StatusPage, {
      state: "pending",
      focusHeading: true,
    }),
  );

  assert.match(markup, /<h1[^>]*tabindex="-1"[^>]*>/);
});
