import { useEffect, useState } from "react";
import "./App.css";

function SigninPage() {
  const [message, setMessage] = useState("");

  function handleSubmit(event) {
    event.preventDefault();
    setMessage("Demo only: sign-in will be connected to the backend later.");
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

          <button type="submit">Sign in</button>
        </form>

        <p className="signup-prompt">
          New to CircleUp? <a href="#signup">Create an account</a>
        </p>

        {message && <p className="message" role="status">{message}</p>}
      </section>
    </main>
  );
}

function SignupPage() {
  const [message, setMessage] = useState("");

  function handleSubmit(event) {
    event.preventDefault();
    setMessage("Demo only: account creation will be connected to the backend later.");
  }

  return (
    <main className="page">
      <section className="signup-card">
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
            placeholder="Your name"
            autoComplete="name"
            required
          />

          <label htmlFor="signup-email">Email</label>
          <input
            id="signup-email"
            name="email"
            type="email"
            placeholder="you@example.com"
            autoComplete="email"
            required
          />

          <label htmlFor="signup-password">Password</label>
          <input
            id="signup-password"
            name="password"
            type="password"
            placeholder="Create a password"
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
  const [page, setPage] = useState(
    window.location.hash === "#signup" ? "signup" : "signin"
  );

  useEffect(() => {
    function updatePageFromHash() {
      setPage(window.location.hash === "#signup" ? "signup" : "signin");
    }

    window.addEventListener("hashchange", updatePageFromHash);

    return () => {
      window.removeEventListener("hashchange", updatePageFromHash);
    };
  }, []);

  return page === "signup" ? <SignupPage /> : <SigninPage />;
}

export default App;