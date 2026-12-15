import { useEffect, useState } from "react";
import "./App.css";
import Dashboard from "./Dashboard";

function SigninPage() {
  function handleSubmit(event) {
    event.preventDefault();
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
          <input id="signin-email" name="email" type="email" required />

          <label htmlFor="signin-password">Password</label>
          <input id="signin-password" name="password" type="password" required />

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
  return (
    <main className="page">
      <section className="signin-card">
        <div className="brand-mark" aria-hidden="true">C</div>

        <p className="eyebrow">CIRCLEUP</p>
        <h1>Create your account</h1>
        <p className="subtitle">Sign up to bring your groups together.</p>

        <form onSubmit={(event) => event.preventDefault()}>
          <label htmlFor="signup-name">Name</label>
          <input id="signup-name" name="name" type="text" required />

          <label htmlFor="signup-email">Email</label>
          <input id="signup-email" name="email" type="email" required />

          <label htmlFor="signup-password">Password</label>
          <input
            id="signup-password"
            name="password"
            type="password"
            minLength={8}
            required
          />

          <button type="submit">Create account</button>
        </form>

        <p className="signup-prompt">
          Already have an account? <a href="#signin">Sign in</a>
        </p>
      </section>
    </main>
  );
}

function App() {
  const [page, setPage] = useState(
    window.location.hash === "#signup"
      ? "signup"
      : window.location.hash === "#dashboard"
        ? "dashboard"
        : "signin"
  );

  useEffect(() => {
    function updatePage() {
      const hash = window.location.hash;

      if (hash === "#signup") {
        setPage("signup");
      } else if (hash === "#dashboard") {
        setPage("dashboard");
      } else {
        setPage("signin");
      }
    }

    window.addEventListener("hashchange", updatePage);

    return () => window.removeEventListener("hashchange", updatePage);
  }, []);

  if (page === "signup") {
    return <SignupPage />;
  }

  if (page === "dashboard") {
    return <Dashboard />;
  }

  return <SigninPage />;
}

export default App;