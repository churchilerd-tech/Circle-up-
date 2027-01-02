import { useEffect, useState } from "react";
import "./App.css";
import Dashboard from "./Dashboard";
import { LanguageSetup, Tutorial } from "./components/Onboarding";
import StatusPage from "./components/StatusPage";
import PasswordResetFlow from "./pages/PasswordResetPages";
import {
  emailVerificationTokenKey,
  passwordResetTokenKey,
  tokenFromLocation as readLocationToken,
} from "./routeToken";
import EmailVerificationPage from "./pages/EmailVerificationPage";
import {
  clearAccessToken,
  getAccessToken,
  getAccessTokenExpiry,
  loginUser,
  registerUser,
  resendVerificationEmail,
} from "./api/userServiceApi";

const passwordResetPages = new Set([
  "forgot-password",
  "reset-password",
  "password-reset-success",
]);

function hashPage() {
  return window.location.hash.slice(1).split("?", 1)[0];
}

function protectedHash(page) {
  return page === "admin" || page === "dashboard" || page.startsWith("dashboard/");
}

function resolvePage(authenticated) {
  const currentPage = hashPage();
  if (currentPage === "status-page") return "status-page";
  if (currentPage === "tutorial") return "tutorial";
  if (currentPage === "language") return "language";
  if (passwordResetPages.has(currentPage)) return currentPage;
  if (currentPage === "signup") return "signup";
  if (currentPage === "signin") return authenticated ? "app" : "signin";
  return authenticated ? "app" : "signin";
}

function tokenFromLocation(page = hashPage()) {
  return readLocationToken(window.location, window.sessionStorage, page);
}

function IntroScreen({ launching, onStart }) {
  return (
    <main className={`intro-screen ${launching ? "intro-screen--launching" : ""}`}>
      <div className="intro-content">
        <button
          className="intro-logo"
          type="button"
          onClick={onStart}
          disabled={launching}
          aria-label="Enter CircleUp by clicking the logo"
        >
          <span className="intro-mark" aria-hidden="true">
            <span className="intro-orbit">
              <span className="orbit-link orbit-link--one" />
              <span className="orbit-link orbit-link--two" />
              <span className="orbit-link orbit-link--three" />
              <span className="orbit-circle orbit-circle--one" />
              <span className="orbit-circle orbit-circle--two" />
              <span className="orbit-circle orbit-circle--three" />
            </span>
            <span className="intro-center">C</span>
          </span>
          <span className="intro-word">CIRCLEUP</span>
          <span className="intro-hint">Click the logo to enter</span>
        </button>

        <button
          className="intro-enter-button"
          type="button"
          onClick={onStart}
          disabled={launching}
        >
          Enter CircleUp
        </button>
      </div>
    </main>
  );
}

function requestErrorMessage(error) {
  if (error instanceof TypeError) {
    return "Could not reach the User Service. Check your connection and try again.";
  }
  return error.message || "The request could not be completed. Please try again.";
}

function SigninPage({ onAuthenticated }) {
  const [busy, setBusy] = useState(false);
  const [errorMessage, setErrorMessage] = useState("");
  const [pendingEmail, setPendingEmail] = useState("");
  const [resendMessage, setResendMessage] = useState("");
  const [resendError, setResendError] = useState(false);
  const [resending, setResending] = useState(false);

  async function handleSubmit(event) {
    event.preventDefault();
    setBusy(true);
    setErrorMessage("");
    setResendMessage("");
    setResendError(false);
    const form = new FormData(event.currentTarget);
    const email = String(form.get("email") || "").trim();

    try {
      await loginUser(email, String(form.get("password") || ""));
      onAuthenticated();
      window.location.hash = "dashboard";
    } catch (error) {
      if (error.status === 403) {
        setPendingEmail(email);
        setErrorMessage("Your email address is not verified. Check your inbox or request a new verification email.");
      } else {
        setPendingEmail("");
        setErrorMessage(requestErrorMessage(error));
      }
    } finally {
      setBusy(false);
    }
  }

  async function handleResendVerification() {
    setResending(true);
    setResendMessage("");
    try {
      const response = await resendVerificationEmail(pendingEmail);
      setResendMessage(response.message || "Verification email request completed.");
      setResendError(false);
    } catch (error) {
      setResendMessage(requestErrorMessage(error));
      setResendError(true);
    } finally {
      setResending(false);
    }
  }

  return (
    <main className="page">
      <section className="signin-card">
        <div className="brand-mark" aria-hidden="true">C</div>
        <p className="eyebrow">CIRCLEUP</p>
        <h1>Welcome back</h1>
        <p className="subtitle">Sign in to catch up with your groups.</p>

        <form onSubmit={handleSubmit}>
          <label htmlFor="signin-email">Email</label>
          <input
            id="signin-email"
            name="email"
            type="email"
            placeholder="you@example.com"
            autoComplete="email"
            required
          />

          <label htmlFor="signin-password">Password</label>
          <input
            id="signin-password"
            name="password"
            type="password"
            placeholder="Enter your password"
            autoComplete="current-password"
            required
          />

          <a className="forgot-password-link" href="#forgot-password">
            Forgot Password?
          </a>

          <button type="submit" disabled={busy}>{busy ? "Signing in…" : "Sign in"}</button>
        </form>

        {errorMessage && <p className="form-message form-message--error" role="alert">{errorMessage}</p>}
        {pendingEmail && (
          <button type="button" className="text-button" onClick={handleResendVerification} disabled={resending}>
            {resending ? "Sending…" : "Resend verification email"}
          </button>
        )}
        {resendMessage && (
          <p
            className={`form-message ${resendError ? "form-message--error" : "form-message--status"}`}
            role={resendError ? "alert" : "status"}
          >
            {resendMessage}
          </p>
        )}

        <p className="signup-prompt">
          New to CircleUp? <a href="#signup">Create an account</a>
        </p>
      </section>
    </main>
  );
}

function ageFromDateOfBirth(value) {
  if (!value) return null;
  const [year, month, day] = value.split("-").map(Number);
  const today = new Date();
  let age = today.getFullYear() - year;
  if (
    today.getMonth() + 1 < month ||
    (today.getMonth() + 1 === month && today.getDate() < day)
  ) {
    age -= 1;
  }
  return age;
}

function SignupPage() {
  const [dateOfBirth, setDateOfBirth] = useState("");
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState("");
  const [messageIsError, setMessageIsError] = useState(false);

  async function handleSubmit(event) {
    event.preventDefault();
    setMessage("");
    const form = new FormData(event.currentTarget);
    const username = String(form.get("username") || "").trim();
    const email = String(form.get("email") || "").trim();
    const password = String(form.get("password") || "");
    const parentEmail = String(form.get("parent_email") || "").trim();
    const age = ageFromDateOfBirth(dateOfBirth);

    if (!username) {
      setMessage("Name is required.");
      setMessageIsError(true);
      return;
    }
    if (new TextEncoder().encode(password).length > 72) {
      setMessage("Password cannot exceed 72 UTF-8 bytes.");
      setMessageIsError(true);
      return;
    }
    if (new Date(`${dateOfBirth}T00:00:00`) > new Date()) {
      setMessage("Date of birth cannot be in the future.");
      setMessageIsError(true);
      return;
    }
    if (age !== null && age < 18 && !parentEmail) {
      setMessage("A parent or guardian email is required for users under 18.");
      setMessageIsError(true);
      return;
    }
    if (parentEmail && parentEmail.toLowerCase() === email.toLowerCase()) {
      setMessage("Parent or guardian email must be different from your email.");
      setMessageIsError(true);
      return;
    }

    setBusy(true);
    try {
      const result = await registerUser({
        username,
        email,
        password,
        dob: dateOfBirth,
        parent_email: parentEmail || null,
      });
      setMessage(result.message || "Account created. Check your email to verify your account.");
      setMessageIsError(!result.email_sent);
    } catch (error) {
      setMessage(requestErrorMessage(error));
      setMessageIsError(true);
    } finally {
      setBusy(false);
    }
  }

  return (
    <main className="page">
      <section className="signin-card">
        <div className="brand-mark" aria-hidden="true">C</div>
        <p className="eyebrow">CIRCLEUP</p>
        <h1>Create your account</h1>
        <p className="subtitle">Sign up to bring your groups together.</p>

        <form onSubmit={handleSubmit}>
          <label htmlFor="signup-name">Name</label>
          <input
            id="signup-name"
            name="username"
            type="text"
            autoComplete="name"
            required
            maxLength={100}
          />

          <label htmlFor="signup-email">Email</label>
          <input
            id="signup-email"
            name="email"
            type="email"
            autoComplete="email"
            required
          />

          <label htmlFor="signup-dob">Date of birth</label>
          <input
            id="signup-dob"
            name="dob"
            type="date"
            autoComplete="bday"
            max={new Date().toISOString().slice(0, 10)}
            value={dateOfBirth}
            onChange={(event) => setDateOfBirth(event.target.value)}
            required
          />

          {ageFromDateOfBirth(dateOfBirth) !== null && ageFromDateOfBirth(dateOfBirth) < 18 && (
            <>
              <label htmlFor="signup-parent-email">Parent or guardian email</label>
              <input
                id="signup-parent-email"
                name="parent_email"
                type="email"
                autoComplete="email"
                required
              />
            </>
          )}

          <label htmlFor="signup-password">Password</label>
          <input
            id="signup-password"
            name="password"
            type="password"
            autoComplete="new-password"
            minLength={8}
            required
          />

          <button type="submit" disabled={busy}>{busy ? "Creating account…" : "Create account"}</button>
        </form>

        {message && (
          <p
            className={`form-message ${messageIsError ? "form-message--error" : "form-message--status"}`}
            role={messageIsError ? "alert" : "status"}
          >
            {message}
          </p>
        )}

        <p className="signup-prompt">
          Already have an account? <a href="#signin">Sign in</a>
        </p>
      </section>
    </main>
  );
}

function App() {
  const [authenticated, setAuthenticated] = useState(() => Boolean(getAccessToken()));
  const [showIntro, setShowIntro] = useState(() => !getAccessToken() && !window.location.hash);
  const [launching, setLaunching] = useState(false);
  const [flow, setFlow] = useState("");
  const [hashRevision, setHashRevision] = useState(0);

  const [page, setPage] = useState(() => resolvePage(Boolean(getAccessToken())));
  const [routeToken, setRouteToken] = useState(() => tokenFromLocation());

  useEffect(() => {
    function updatePageFromHash(updateRouteToken) {
      const currentHash = hashPage();
      const hasToken = Boolean(getAccessToken());
      if (updateRouteToken) {
        if (currentHash === "status-page" || currentHash === "reset-password") {
          setRouteToken(tokenFromLocation(currentHash));
        } else {
          window.sessionStorage.removeItem(emailVerificationTokenKey);
          window.sessionStorage.removeItem(passwordResetTokenKey);
          setRouteToken(null);
        }
      }
      setAuthenticated(hasToken);
      setHashRevision((revision) => revision + 1);

      if (!hasToken && protectedHash(currentHash)) {
        window.location.hash = "signin";
        setPage("signin");
        return;
      }
      setPage(resolvePage(hasToken));
    }

    window.localStorage.removeItem("circleup.loggedIn");
    updatePageFromHash(false);
    const handleHashChange = () => updatePageFromHash(true);
    window.addEventListener("hashchange", handleHashChange);
    return () => window.removeEventListener("hashchange", handleHashChange);
  }, []);

  useEffect(() => {
    function expireAuthentication() {
      clearAccessToken();
      setAuthenticated(false);
      setFlow("");
      setPage("signin");
      window.location.hash = "signin";
    }

    window.addEventListener("circleup:auth-expired", expireAuthentication);
    return () => window.removeEventListener("circleup:auth-expired", expireAuthentication);
  }, []);

  useEffect(() => {
    if (!authenticated) return undefined;
    const expiresAt = getAccessTokenExpiry();
    if (!expiresAt) {
      window.location.hash = "signin";
      return undefined;
    }

    let timer;
    function checkExpiration() {
      if (getAccessToken()) {
        const remaining = getAccessTokenExpiry() - Date.now();
        timer = window.setTimeout(
          checkExpiration,
          Math.min(remaining, 2_147_000_000),
        );
        return;
      }

      clearAccessToken();
      setAuthenticated(false);
      setPage("signin");
      window.location.hash = "signin";
    }

    timer = window.setTimeout(
      checkExpiration,
      Math.min(Math.max(0, expiresAt - Date.now()), 2_147_000_000),
    );
    return () => window.clearTimeout(timer);
  }, [authenticated]);

  function startIntro() {
    if (launching) return;

    setLaunching(true);

    const reducedMotion = window.matchMedia(
      "(prefers-reduced-motion: reduce)"
    ).matches;

    window.setTimeout(() => {
      setShowIntro(false);
      setLaunching(false);
      if (!window.localStorage.getItem("circleup.language")) {
        setFlow("language");
        window.location.hash = "language";
      } else if (!window.localStorage.getItem("circleup.tutorialComplete")) {
        setFlow("tutorial");
        window.location.hash = "tutorial";
      } else {
        window.location.hash = "signin";
      }
    }, reducedMotion ? 120 : 2200);
  }

  if (showIntro && page !== "status-page") {
    return <IntroScreen launching={launching} onStart={startIntro} />;
  }

  if (page === "language" || flow === "language") {
    return <LanguageSetup onComplete={(language) => {
      window.localStorage.setItem("circleup.language", language);
      setFlow("tutorial");
      window.location.hash = "tutorial";
    }} />;
  }

  if (page === "tutorial" || flow === "tutorial") {
    return <Tutorial
      onFinish={() => {
        window.localStorage.setItem("circleup.tutorialComplete", "true");
        setFlow("");
        window.location.hash = getAccessToken() ? "dashboard" : "signin";
      }}
      onSkip={() => {
        window.localStorage.setItem("circleup.tutorialComplete", "skipped");
        setFlow("");
        window.location.hash = getAccessToken() ? "dashboard" : "signin";
      }}
    />;
  }

  if (page === "signup") return <SignupPage />;
  if (page === "signin") {
    return <SigninPage onAuthenticated={() => setAuthenticated(true)} />;
  }
  if (page === "status-page") {
    if (routeToken !== null) {
      return <EmailVerificationPage key={hashRevision} token={routeToken} />;
    }
    return (
      <StatusPage
        key={hashRevision}
        state="error"
        heading="Verification link not found"
        message="This link is missing its verification token. Open the link in your newest CircleUp verification email, or go to sign in and request a new verification email."
        actionLabel="Go to sign in"
        onAction={() => { window.location.hash = "signin"; }}
        focusHeading
      />
    );
  }
  if (passwordResetPages.has(page)) {
    return (
      <PasswordResetFlow
        page={page}
        token={page === "reset-password" ? routeToken : null}
      />
    );
  }
  if (page === "app" && authenticated) {
    return (
      <Dashboard
        onLogout={() => {
          setAuthenticated(false);
          setFlow("");
          window.location.hash = "signin";
        }}
      />
    );
  }

  return <SigninPage onAuthenticated={() => setAuthenticated(true)} />;
}

export default App;
