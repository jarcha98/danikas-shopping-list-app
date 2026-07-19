import { Link, useSearchParams } from "react-router-dom";
import Logo from "../components/Logo";
import { getPasswordChecks, isPasswordStrong, passwordStrengthLabel } from "../utils/password";
import { PASSWORD_HINT } from "../utils/passwordConstants";

function ResetPasswordPage({
  resetPasswordForm,
  setResetPasswordForm,
  handleResetPassword,
  isSubmitting,
}) {
  const [searchParams] = useSearchParams();
  const token = searchParams.get("token") || "";
  const checks = getPasswordChecks(resetPasswordForm.new_password || "");
  const matches =
    resetPasswordForm.new_password &&
    resetPasswordForm.new_password === resetPasswordForm.confirm_password;

  return (
    <div className="card card--auth">
      <div className="auth-logo">
        <Logo size={48} />
      </div>
      <h1 className="page-title">Reset password</h1>
      <p className="page-subtitle">Choose a new password for your account.</p>

      {!token ? (
        <div className="alert alert--error">
          Missing reset token. Request a new link from{" "}
          <Link to="/forgot-password">Forgot password</Link>.
        </div>
      ) : (
        <form onSubmit={(e) => handleResetPassword(e, token)}>
          <div className="form-group">
            <label className="form-label" htmlFor="reset-new-password">
              New password
            </label>
            <input
              id="reset-new-password"
              type="password"
              autoComplete="new-password"
              className="form-input"
              value={resetPasswordForm.new_password}
              onChange={(e) =>
                setResetPasswordForm({
                  ...resetPasswordForm,
                  new_password: e.target.value,
                })
              }
              required
            />
            {resetPasswordForm.new_password && (
              <p
                className={`password-strength password-strength--${passwordStrengthLabel(resetPasswordForm.new_password)
                  .toLowerCase()
                  .replace(" ", "-")}`}
              >
                {passwordStrengthLabel(resetPasswordForm.new_password)}
              </p>
            )}
            <ul className="password-checklist">
              <li className={checks.length ? "is-met" : ""}>At least 8 characters</li>
              <li className={checks.lower ? "is-met" : ""}>Lowercase letter</li>
              <li className={checks.upper ? "is-met" : ""}>Uppercase letter</li>
              <li className={checks.number ? "is-met" : ""}>Number</li>
              <li className={checks.symbol ? "is-met" : ""}>Symbol</li>
            </ul>
            <p className="form-hint">{PASSWORD_HINT}</p>
          </div>
          <div className="form-group">
            <label className="form-label" htmlFor="reset-confirm-password">
              Confirm new password
            </label>
            <input
              id="reset-confirm-password"
              type="password"
              autoComplete="new-password"
              className="form-input"
              value={resetPasswordForm.confirm_password}
              onChange={(e) =>
                setResetPasswordForm({
                  ...resetPasswordForm,
                  confirm_password: e.target.value,
                })
              }
              required
            />
            {resetPasswordForm.confirm_password && !matches && (
              <p className="form-error">Passwords do not match</p>
            )}
          </div>
          <button
            type="submit"
            className="btn btn--primary"
            disabled={isSubmitting || !matches || !isPasswordStrong(resetPasswordForm.new_password)}
          >
            {isSubmitting ? "Resetting…" : "Reset password"}
          </button>
        </form>
      )}

      <p className="auth-footer">
        Back to <Link to="/login">Log in</Link>
      </p>
    </div>
  );
}

export default ResetPasswordPage;
