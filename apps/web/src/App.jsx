import { useState } from "react";
import "./App.css";

function App() {
  const [message, setMessage] = useState("");

  function handleSubmit(event) {
    event.preventDefault();
    setMessage("Demo only: sign-in will be connected to the backend later.");
  }

  return (
    <main className="page">
      <section className="signin-card">
        <div className="brand-mark" aria-hidden="true">
          C
        </div>

        <p className="eyebrow">CIRCLEUP</p>
        <h1>Welcome back</h1>
        <p className="subtitle">Sign in to catch up with your groups.</p>

        <form onSubmit={handleSubmit}>
          <label htmlFor="email">Email</label>
          <input
            id="email"
            name="email"
            type="email"
            placeholder="you@example.com"
            autoComplete="email"
            required
          />

          <label htmlFor="password">Password</label>
          <input
            id="password"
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

        {message && (
          <p className="message" role="status">
            {message}
          </p>
        )}
      </section>
    </main>
  );
}

export default App;