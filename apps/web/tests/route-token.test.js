import assert from "node:assert/strict";
import { test } from "node:test";
import {
  emailVerificationTokenKey,
  passwordResetTokenKey,
  tokenFromLocation,
} from "../src/routeToken.js";

function storage() {
  const values = new Map();
  return {
    getItem: (key) => values.get(key) || null,
    setItem: (key, value) => values.set(key, value),
    removeItem: (key) => values.delete(key),
  };
}

test("verification token is read from the hash fragment and kept for the tab", () => {
  const tab = storage();
  const token = tokenFromLocation(
    { search: "", hash: "#status-page?token=verify-1" },
    tab,
  );

  assert.equal(token, "verify-1");
  assert.equal(tab.getItem(emailVerificationTokenKey), "verify-1");
});

test("verification token survives a refresh after the URL token is stripped", () => {
  const tab = storage();
  tokenFromLocation({ search: "", hash: "#status-page?token=verify-2" }, tab);

  // After refresh the hash no longer carries the token.
  const token = tokenFromLocation({ search: "", hash: "#status-page" }, tab);
  assert.equal(token, "verify-2");
});

test("a link with no token and no stored token reports no token", () => {
  const token = tokenFromLocation({ search: "", hash: "#status-page" }, storage());
  assert.equal(token, null);
});

test("reset link token is parsed and kept for the reset page only", () => {
  const tab = storage();
  const token = tokenFromLocation(
    { search: "", hash: "#reset-password?token=reset-1" },
    tab,
  );

  assert.equal(token, "reset-1");
  assert.equal(tab.getItem(passwordResetTokenKey), "reset-1");
  assert.equal(tab.getItem(emailVerificationTokenKey), null);

  // After the token is removed from the URL a refresh still finds it.
  assert.equal(
    tokenFromLocation({ search: "", hash: "#reset-password" }, tab),
    "reset-1",
  );
});

test("an unrelated page does not pick up a stored verification token", () => {
  const tab = storage();
  tab.setItem(emailVerificationTokenKey, "verify-3");

  assert.equal(tokenFromLocation({ search: "", hash: "#signin" }, tab), null);
});