import { useEffect, useState } from "react";
import "./App.css";
import Dashboard from "./Dashboard";
import { LanguageSetup, Tutorial } from "./components/Onboarding";
import PasswordResetFlow from "./pages/PasswordResetPages";
import EmailVerificationPage from "./pages/EmailVerificationPage";
import StatusPagePreview from "./pages/StatusPagePreview";

const passwordResetPages = new Set([
  "forgot-password",
  "verify-otp",
  "reset-password",
  "password-reset-success",
]);

function hashPage() {
  return window.location.hash.slice(1).split("?", 1)[0];
}

function verificationTokenFromLocation() {
  const searchParams = new URLSearchParams(window.location.search);
  if (searchParams.has("token")) {
    return searchParams.get("token") || "";
  }

  const hash = window.location.hash.slice(1);
  const queryIndex = hash.indexOf("?");
  if (queryIndex === -1) return null;

  const fragmentParams = new URLSearchParams(hash.slice(queryIndex + 1));
  return fragmentParams.has("token")
    ? fragmentParams.get("token") || ""
    : null;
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

function SigninPage() {
  function handleSubmit(event) {
    event.preventDefault();
    window.localStorage.setItem("circleup.loggedIn", "true");
    window.location.hash = "dashboard";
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

          <button type="submit">Sign in</button>
        </form>

        <p className="signup-prompt">
          New to CircleUp? <a href="#signup">Create an account</a>
        </p>
      </section>
    </main>
  );
}

function SignupPage() {
  const [message, setMessage] = useState("");

  function handleSubmit(event) {
    event.preventDefault();
    setMessage("Demo only: account creation will be connected later.");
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
            name="name"
            type="text"
            autoComplete="name"
            required
          />

          <label htmlFor="signup-email">Email</label>
          <input
            id="signup-email"
            name="email"
            type="email"
            autoComplete="email"
            required
          />

          <label htmlFor="signup-password">Password</label>
          <input
            id="signup-password"
            name="password"
            type="password"
            autoComplete="new-password"
            minLength={8}
            required
          />

          <button type="submit">Create account</button>
        </form>

        <p className="signup-prompt">
          Already have an account? <a href="#signin">Sign in</a>
        </p>

        {message && <p className="message" role="status">{message}</p>}
      </section>
    </main>
  );
}

function App() {
  const [showIntro, setShowIntro] = useState(() => !window.localStorage.getItem("circleup.loggedIn"));
  const [launching, setLaunching] = useState(false);
  const [flow, setFlow] = useState("");
  const [hashRevision, setHashRevision] = useState(0);

  const [page, setPage] = useState(() => {
    const currentHash = hashPage();

    if (currentHash === "status-page") return "status-page";
    if (window.localStorage.getItem("circleup.loggedIn") &&
      window.location.hash !== "#signup" &&
      window.location.hash !== "#language" &&
      window.location.hash !== "#tutorial" &&
      !passwordResetPages.has(currentHash)) return "app";
    if (window.location.hash === "#tutorial") return "tutorial";
    if (window.location.hash === "#language") return "language";
    if (window.location.hash === "#signup") return "signup";
    if (passwordResetPages.has(currentHash)) return currentHash;
    if (window.location.hash.startsWith("#dashboard") || window.location.hash === "#admin") return "app";
    return "signin";
  });

  useEffect(() => {
    function updatePageFromHash() {
      const currentHash = hashPage();
      setHashRevision((revision) => revision + 1);

      if (currentHash === "status-page") {
        setPage("status-page");
      } else if (window.localStorage.getItem("circleup.loggedIn") &&
        window.location.hash !== "#signup" &&
        window.location.hash !== "#language" &&
        window.location.hash !== "#tutorial" &&
        !passwordResetPages.has(currentHash)) {
        setPage("app");
      } else if (window.location.hash === "#tutorial") {
        setPage("tutorial");
      } else if (window.location.hash === "#language") {
        setPage("language");
      } else if (window.location.hash === "#signup") {
        setPage("signup");
      } else if (passwordResetPages.has(currentHash)) {
        setPage(currentHash);
      } else if (window.location.hash.startsWith("#dashboard") || window.location.hash === "#admin") {
        setPage("app");
      } else {
        setPage("signin");
      }
    }

    window.addEventListener("hashchange", updatePageFromHash);
    return () => window.removeEventListener("hashchange", updatePageFromHash);
  }, []);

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
        window.location.hash = window.localStorage.getItem("circleup.loggedIn") ? "dashboard" : "signin";
      }}
      onSkip={() => {
        window.localStorage.setItem("circleup.tutorialComplete", "skipped");
        setFlow("");
        window.location.hash = window.localStorage.getItem("circleup.loggedIn") ? "dashboard" : "signin";
      }}
    />;
  }

  if (page === "signup") return <SignupPage />;
  if (page === "status-page") {
    const token = verificationTokenFromLocation();
    if (token !== null) {
      return <EmailVerificationPage key={hashRevision} token={token} />;
    }
    return <StatusPagePreview key={hashRevision} />;
  }
  if (passwordResetPages.has(page)) {
    return <PasswordResetFlow page={page} />;
  }
  if (page === "app") return <Dashboard />;

  return <SigninPage />;
}

export default App;