import { Link } from "react-router-dom";
import Logo from "../components/Logo";
import {
  getPasswordChecks,
  isPasswordStrong,
  passwordStrengthLabel,
} from "../utils/password";
import { PASSWORD_HINT } from "../utils/passwordConstants";

function SignupPage({
  signupForm,
  setSignupForm,
  handleSignup,
  isSigningUp,
}) {
  const checks = getPasswordChecks(signupForm.password);
  const passwordsMatch =
    signupForm.password &&
    signupForm.password === signupForm.confirmPassword;

  return (
    <div className="card card--auth">
      <div className="auth-logo">
        <Logo size={48} />
      </div>
      <h1 className="page-title">Create your account</h1>
      <p className="page-subtitle">Sign up with your email to get started</p>

      <form onSubmit={handleSignup}>
        <div className="form-group">
          <label className="form-label" htmlFor="signup-email">
            Email
          </label>
          <input
            id="signup-email"
            type="email"
            autoComplete="email"
            className="form-input"
            placeholder="you@example.com"
            value={signupForm.email}
            onChange={(e) =>
              setSignupForm({ ...signupForm, email: e.target.value })
            }
          />
        </div>

        <div className="form-group">
          <label className="form-label" htmlFor="signup-password">
            Password
          </label>
          <input
            id="signup-password"
            type="password"
            autoComplete="new-password"
            className="form-input"
            placeholder={PASSWORD_HINT}
            value={signupForm.password}
            onChange={(e) =>
              setSignupForm({ ...signupForm, password: e.target.value })
            }
          />
          {signupForm.password && (
            <p className={`password-strength password-strength--${passwordStrengthLabel(signupForm.password).toLowerCase().replace(" ", "-")}`}>
              {passwordStrengthLabel(signupForm.password)}
            </p>
          )}
          <ul className="password-checklist">
            <li className={checks.length ? "ok" : ""}>8+ characters</li>
            <li className={checks.upper ? "ok" : ""}>Uppercase letter</li>
            <li className={checks.lower ? "ok" : ""}>Lowercase letter</li>
            <li className={checks.number ? "ok" : ""}>Number</li>
            <li className={checks.symbol ? "ok" : ""}>Symbol</li>
          </ul>
        </div>

        <div className="form-group">
          <label className="form-label" htmlFor="signup-confirm">
            Confirm password
          </label>
          <input
            id="signup-confirm"
            type="password"
            autoComplete="new-password"
            className="form-input"
            value={signupForm.confirmPassword}
            onChange={(e) =>
              setSignupForm({ ...signupForm, confirmPassword: e.target.value })
            }
          />
          {signupForm.confirmPassword && !passwordsMatch && (
            <p className="form-hint form-hint--error">Passwords do not match</p>
          )}
        </div>

        <button
          type="submit"
          className="btn btn--primary"
          disabled={
            isSigningUp ||
            !signupForm.email ||
            !isPasswordStrong(signupForm.password) ||
            !passwordsMatch
          }
          style={{ width: "100%" }}
        >
          {isSigningUp ? "Creating account…" : "Create account"}
        </button>
      </form>

      <p className="auth-footer">
        Already have an account? <Link to="/login">Log in</Link>
      </p>
    </div>
  );
}

export default SignupPage;
