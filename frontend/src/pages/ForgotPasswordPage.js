import { Link } from "react-router-dom";
import Logo from "../components/Logo";

function ForgotPasswordPage({
  email,
  setEmail,
  handleForgotPassword,
  isSubmitting,
}) {
  return (
    <div className="card card--auth">
      <div className="auth-logo">
        <Logo size={48} />
      </div>
      <h1 className="page-title">Forgot password</h1>
      <p className="page-subtitle">Enter your account email for a reset link.</p>

      <form onSubmit={handleForgotPassword}>
        <div className="form-group">
          <label className="form-label" htmlFor="forgot-email">
            Email
          </label>
          <input
            id="forgot-email"
            type="email"
            autoComplete="email"
            className="form-input"
            placeholder="you@example.com"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            required
          />
        </div>
        <button type="submit" className="btn btn--primary" disabled={isSubmitting}>
          {isSubmitting ? "Sending…" : "Send reset link"}
        </button>
      </form>

      <p className="auth-footer">
        Back to <Link to="/login">Log in</Link>
      </p>
    </div>
  );
}

export default ForgotPasswordPage;
