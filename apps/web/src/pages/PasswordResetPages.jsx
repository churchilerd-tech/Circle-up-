import { useEffect, useState } from "react";

const wait = (milliseconds = 650) =>
  new Promise((resolve) => window.setTimeout(resolve, milliseconds));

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
      subtitle="Enter your registered email address to begin the demo recovery flow."
    >
      <div className="demo-note">
        Frontend demo only — no email will be sent and no account data is checked.
      </div>

      <form onSubmit={onSubmit} noValidate aria-busy={loading}>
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
          {loading ? "Preparing..." : "Send Verification Code"}
        </button>
      </form>

      <FormMessage error={error} status={status} />

      <p className="auth-link-row">
        Remembered your password? <a href="#signin">Back to Sign in</a>
      </p>
    </AuthCard>
  );
}

function VerifyOtpPage({
  otp,
  setOtp,
  loading,
  error,
  status,
  resendCountdown,
  onSubmit,
  onResend,
}) {
  return (
    <AuthCard
      eyebrow="VERIFY CODE"
      title="Enter verification code"
      subtitle="Enter any six-digit code to continue through the simulated frontend flow."
    >
      <div className="demo-note">
        Demo mode — OTP verification is simulated. No email or real verification code is used.
      </div>

      <form onSubmit={onSubmit} noValidate aria-busy={loading}>
        <label htmlFor="verification-code">6-digit verification code</label>
        <input
          className="otp-input"
          id="verification-code"
          name="verificationCode"
          type="text"
          inputMode="numeric"
          pattern="[0-9]{6}"
          maxLength={6}
          placeholder="000000"
          value={otp}
          onChange={(event) => setOtp(event.target.value.replace(/\D/g, ""))}
          autoComplete="one-time-code"
          aria-describedby="otp-help"
          required
        />
        <small id="otp-help" className="field-help">
          For this demo, every six-digit code is accepted.
        </small>

        <button type="submit" disabled={loading}>
          {loading ? "Verifying..." : "Verify OTP"}
        </button>
      </form>

      <FormMessage error={error} status={status} />

      <div className="resend-row">
        <span>Didn&apos;t receive a code?</span>
        <button
          className="text-button resend-button"
          type="button"
          onClick={onResend}
          disabled={resendCountdown > 0 || loading}
        >
          {resendCountdown > 0
            ? `Resend in ${resendCountdown}s`
            : "Resend OTP"}
        </button>
      </div>

      <p className="auth-link-row">
        <a href="#forgot-password">Change email address</a>
      </p>
    </AuthCard>
  );
}

function ResetPasswordPage({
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
      subtitle="Your password has been updated in this frontend demo."
    >
      <div className="success-icon" aria-hidden="true">✓</div>
      <p className="success-copy">
        Demo complete — no account or password was changed on a server.
      </p>
      <a className="primary-link-button" href="#signin">Back to Login</a>
    </AuthCard>
  );
}

export default function PasswordResetFlow({ page }) {
  const [email, setEmail] = useState("");
  const [otp, setOtp] = useState("");
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [passwordVisible, setPasswordVisible] = useState(false);
  const [confirmVisible, setConfirmVisible] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [status, setStatus] = useState("");
  const [resendCountdown, setResendCountdown] = useState(30);

  useEffect(() => {
    if (page !== "verify-otp" || resendCountdown <= 0) return undefined;

    const timer = window.setTimeout(() => {
      setResendCountdown((seconds) => seconds - 1);
    }, 1000);

    return () => window.clearTimeout(timer);
  }, [page, resendCountdown]);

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
    await wait();
    navigate("verify-otp");
  }

  async function handleVerifySubmit(event) {
    event.preventDefault();
    setError("");
    setStatus("");

    if (!/^\d{6}$/.test(otp)) {
      setError("Enter a complete 6-digit verification code.");
      return;
    }

    setLoading(true);
    await wait();
    navigate("reset-password");
  }

  async function handleResend() {
    setError("");
    setStatus("");
    setLoading(true);
    await wait();
    setLoading(false);
    setResendCountdown(30);
    setStatus("Demo resend completed. No email was sent.");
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

    setLoading(true);
    await wait();
    navigate("password-reset-success");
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

  if (page === "verify-otp") {
    return (
      <VerifyOtpPage
        otp={otp}
        setOtp={setOtp}
        loading={loading}
        error={error}
        status={status}
        resendCountdown={resendCountdown}
        onSubmit={handleVerifySubmit}
        onResend={handleResend}
      />
    );
  }

  if (page === "reset-password") {
    return (
      <ResetPasswordPage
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
