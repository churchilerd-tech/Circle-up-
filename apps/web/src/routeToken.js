// Helpers that read link tokens (email verification / password reset) from the
// current location and keep them in this tab's sessionStorage so a refresh
// keeps the same page usable without leaving the token in the URL.

export const emailVerificationTokenKey = "circleup.emailVerificationToken";
export const passwordResetTokenKey = "circleup.passwordResetToken";

export function tokenStorageKeyFor(page) {
  if (page === "status-page") return emailVerificationTokenKey;
  if (page === "reset-password") return passwordResetTokenKey;
  return null;
}

export function hashPageFrom(location) {
  return location.hash.slice(1).split("?", 1)[0];
}

export function tokenFromLocation(location, storage, page = hashPageFrom(location)) {
  const tabStorage = storage || window.sessionStorage;
  const storageKey = tokenStorageKeyFor(page);
  const searchParams = new URLSearchParams(location.search);
  if (searchParams.has("token")) {
    const token = searchParams.get("token") || "";
    if (token && storageKey) tabStorage.setItem(storageKey, token);
    return token;
  }

  const hash = location.hash.slice(1);
  const queryIndex = hash.indexOf("?");
  if (queryIndex !== -1) {
    const fragmentParams = new URLSearchParams(hash.slice(queryIndex + 1));
    if (fragmentParams.has("token")) {
      const token = fragmentParams.get("token") || "";
      if (token && storageKey) tabStorage.setItem(storageKey, token);
      return token;
    }
  }

  // The token may already have been stripped from the URL (after the first
  // render or a refresh in the same tab). Restore it from this tab's storage
  // so a refresh keeps the same page verifiable/resettable.
  return storageKey ? tabStorage.getItem(storageKey) : null;
}
