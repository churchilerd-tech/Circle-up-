import { useEffect, useState } from "react";
import { requestPasswordReset, resetPassword } from "../api/userServiceApi";
import { passwordResetTokenKey } from "../routeToken";

const passwordRules = [
  {
    label: "At least 8 characters",
    test: (password) => password.length >= 8,
  },
  {
    label: "One uppercase letter",
    test: (password) => /[A-Z]/.test(password),
  },
  {
    label: "One lowercase letter",
    test: (password) => /[a-z]/.test(password),
  },
  {
    label: "One number",
    test: (password) => /\d/.test(password),
  },
  {
    label: "One special character",
    test: (password) => /[^A-Za-z0-9\s]/.test(password),
  },
];

function AuthCard({ eyebrow, title, subtitle, children }) {
  return (
    <main className="page">
      <section className="signin-card password-reset-card">
        <div className="brand-mark" aria-hidden="true">C</div>
        <p className="eyebrow">{eyebrow}</p>
        <h1>{title}</h1>
        <p className="subtitle">{subtitle}</p>
        {children}
      </section>
    </main>
  );
}

function FormMessage({ error, status }) {
  if (error) {
    return <p className="form-message form-message--error" role="alert">{error}</p>;
  }

  if (status) {
    return <p className="form-message form-message--status" role="status">{status}</p>;
  }

  return null;
}

function PasswordField({
  id,
  label,
  value,
  onChange,
  visible,
  onToggle,
  autoComplete,
}) {
  return (
    <>
      <label htmlFor={id}>{label}</label>
      <div className="password-field">
        <input
          id={id}
          name={id}
          type={visible ? "text" : "password"}
          value={value}
          onChange={(event) => onChange(event.target.value)}
          autoComplete={autoComplete}
          required
        />
        <button
          className="password-toggle"
          type="button"
          onClick={onToggle}
          aria-label={`${visible ? "Hide" : "Show"} ${label.toLowerCase()}`}
          aria-pressed={visible}
        >
          {visible ? "Hide" : "Show"}
        </button>
      </div>
    </>
  );
}

function ForgotPasswordPage({ email, setEmail, loading, error, status, onSubmit }) {
  return (
    <AuthCard
      eyebrow="ACCOUNT RECOVERY"
      title="Forgot your password?"
      subtitle="Enter your email address and we'll send a password reset link if it is registered."
    >
      <form onSubmit={onSubmit} aria-busy={loading}>
        <label htmlFor="reset-email">Email address</label>
        <input
          id="reset-email"
          name="email"
          type="email"
          placeholder="you@example.com"
          value={email}
          onChange={(event) => setEmail(event.target.value)}
          autoComplete="email"
          required
        />

        <button type="submit" disabled={loading}>
          {loading ? "Sending..." : "Send reset link"}
        </button>
      </form>

      <FormMessage error={error} status={status} />

      <p className="auth-link-row">
        Remembered your password? <a href="#signin">Back to Sign in</a>
      </p>
    </AuthCard>
  );
}

function ResetPasswordPage({
  hasToken,
  password,
  setPassword,
  confirmPassword,
  setConfirmPassword,
  passwordVisible,
  setPasswordVisible,
  confirmVisible,
  setConfirmVisible,
  loading,
  error,
  status,
  onSubmit,
}) {
  const passwordValid = passwordRules.every((rule) => rule.test(password));

  return (
    <AuthCard
      eyebrow="NEW PASSWORD"
      title="Reset your password"
      subtitle="Choose a strong password that you have not used before."
    >
      {hasToken ? (
        <>
          <form onSubmit={onSubmit} noValidate aria-busy={loading}>
            <PasswordField
              id="new-password"
              label="New Password"
              value={password}
              onChange={setPassword}
              visible={passwordVisible}
              onToggle={() => setPasswordVisible((visible) => !visible)}
              autoComplete="new-password"
            />

            <PasswordField
              id="confirm-password"
              label="Confirm Password"
              value={confirmPassword}
              onChange={setConfirmPassword}
              visible={confirmVisible}
              onToggle={() => setConfirmVisible((visible) => !visible)}
              autoComplete="new-password"
            />

            <div className="password-rules" aria-label="Password requirements">
              {passwordRules.map((rule) => {
                const valid = rule.test(password);
                return (
                  <span
                    className={valid ? "password-rule password-rule--valid" : "password-rule"}
                    key={rule.label}
                  >
                    {valid ? "✓" : "•"} {rule.label}
                  </span>
                );
              })}
            </div>

            <button type="submit" disabled={loading || !passwordValid}>
              {loading ? "Resetting..." : "Reset Password"}
            </button>
          </form>

          <FormMessage error={error} status={status} />
        </>
      ) : (
        <FormMessage error="This reset link is missing its token. Request a new reset link." />
      )}

      <p className="auth-link-row">
        <a href="#signin">Back to Sign in</a>
      </p>
    </AuthCard>
  );
}

function ResetSuccessPage() {
  return (
    <AuthCard
      eyebrow="ALL SET"
      title="Password reset successful"
      subtitle="Your password has been updated."
    >
      <div className="success-icon" aria-hidden="true">✓</div>
      <p className="success-copy">
        You can now sign in with your new password.
      </p>
      <a className="primary-link-button" href="#signin">Back to Login</a>
    </AuthCard>
  );
}

function removeResetTokenFromLocation() {
  const url = new URL(window.location.href);
  let tokenRemoved = url.searchParams.has("token");
  url.searchParams.delete("token");

  const fragment = url.hash.slice(1);
  const queryIndex = fragment.indexOf("?");
  if (queryIndex !== -1) {
    const route = fragment.slice(0, queryIndex);
    const params = new URLSearchParams(fragment.slice(queryIndex + 1));
    if (params.has("token")) {
      params.delete("token");
      const remainingParams = params.toString();
      url.hash = `${route}${remainingParams ? `?${remainingParams}` : ""}`;
      tokenRemoved = true;
    }
  }

  if (tokenRemoved) {
    window.history.replaceState(
      window.history.state,
      "",
      `${url.pathname}${url.search}${url.hash}`,
    );
  }
}

export default function PasswordResetFlow({ page, token }) {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [passwordVisible, setPasswordVisible] = useState(false);
  const [confirmVisible, setConfirmVisible] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [status, setStatus] = useState("");

  useEffect(() => {
    if (page === "reset-password" && token) {
      removeResetTokenFromLocation();
    }
  }, [page, token]);

  function navigate(route) {
    setError("");
    setStatus("");
    setLoading(false);
    window.location.hash = route;
  }

  async function handleForgotSubmit(event) {
    event.preventDefault();
    setError("");
    setStatus("");

    if (!email.trim() || !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email.trim())) {
      setError("Enter a valid email address.");
      return;
    }

    setLoading(true);
    try {
      const response = await requestPasswordReset(email.trim());
      setStatus(response.message);
    } catch (requestError) {
      setError(requestError.message || "Could not request a password reset.");
    } finally {
      setLoading(false);
    }
  }

  async function handleResetSubmit(event) {
    event.preventDefault();
    setError("");
    setStatus("");

    if (!passwordRules.every((rule) => rule.test(password))) {
      setError("Your password must meet every requirement listed below.");
      return;
    }

    if (password !== confirmPassword) {
      setError("Passwords do not match.");
      return;
    }

    if (!token) {
      setError("This reset link is missing its token. Request a new reset link.");
      return;
    }

    setLoading(true);
    try {
      await resetPassword(token, password);
      window.sessionStorage.removeItem(passwordResetTokenKey);
      navigate("password-reset-success");
    } catch (requestError) {
      if (requestError.message?.toLowerCase().includes("expired")) {
        setError(
          "This reset link has expired. Go to Forgot Password and request a fresh reset link.",
        );
      } else {
        setError(requestError.message || "Could not reset the password.");
      }
    } finally {
      setLoading(false);
    }
  }

  if (page === "forgot-password") {
    return (
      <ForgotPasswordPage
        email={email}
        setEmail={setEmail}
        loading={loading}
        error={error}
        status={status}
        onSubmit={handleForgotSubmit}
      />
    );
  }

  if (page === "reset-password") {
    return (
      <ResetPasswordPage
        hasToken={Boolean(token)}
        password={password}
        setPassword={setPassword}
        confirmPassword={confirmPassword}
        setConfirmPassword={setConfirmPassword}
        passwordVisible={passwordVisible}
        setPasswordVisible={setPasswordVisible}
        confirmVisible={confirmVisible}
        setConfirmVisible={setConfirmVisible}
        loading={loading}
        error={error}
        status={status}
        onSubmit={handleResetSubmit}
      />
    );
  }

  return <ResetSuccessPage />;
}
