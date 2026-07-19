import { Link } from "react-router-dom";
import Logo from "../components/Logo";
import { platformAuthenticatorAvailable, passkeysAvailable } from "../utils/passkey";
import { useEffect, useState } from "react";

function LoginPage({
  loginForm,
  setLoginForm,
  handleLogin,
  handlePasskeyLogin,
  isLoggingIn,
  isPasskeyLoggingIn,
}) {
  const [faceIdAvailable, setFaceIdAvailable] = useState(false);

  useEffect(() => {
    platformAuthenticatorAvailable().then(setFaceIdAvailable);
  }, []);

  return (
    <div className="card card--auth">
      <div className="auth-logo">
        <Logo size={48} />
      </div>
      <h1 className="page-title">Welcome back</h1>
      <p className="page-subtitle">Log in to your wishlist</p>

      {passkeysAvailable() && (
        <button
          type="button"
          className="btn btn--secondary"
          style={{ width: "100%", marginBottom: "1rem" }}
          onClick={handlePasskeyLogin}
          disabled={isPasskeyLoggingIn || isLoggingIn}
        >
          {isPasskeyLoggingIn
            ? "Checking Face ID…"
            : faceIdAvailable
              ? "Sign in with Face ID"
              : "Sign in with passkey"}
        </button>
      )}

      <div className="auth-divider">
        <span>or use email</span>
      </div>

      <form onSubmit={handleLogin}>
        <div className="form-group">
          <label className="form-label" htmlFor="login-email">
            Email or username
          </label>
          <input
            id="login-email"
            type="text"
            autoComplete="username"
            className="form-input"
            placeholder="you@example.com or your username"
            value={loginForm.email}
            onChange={(e) =>
              setLoginForm({ ...loginForm, email: e.target.value })
            }
          />
        </div>

        <div className="form-group">
          <label className="form-label" htmlFor="login-password">
            Password
          </label>
          <input
            id="login-password"
            type="password"
            autoComplete="current-password"
            className="form-input"
            value={loginForm.password}
            onChange={(e) =>
              setLoginForm({ ...loginForm, password: e.target.value })
            }
          />
        </div>

        <button
          type="submit"
          className="btn btn--primary"
          disabled={isLoggingIn || isPasskeyLoggingIn}
          style={{ width: "100%" }}
        >
          {isLoggingIn ? "Logging in…" : "Log in"}
        </button>
      </form>

      <p className="auth-footer">
        <Link to="/forgot-password">Forgot password?</Link>
      </p>

      <p className="auth-footer">
        New here? <Link to="/signup">Create an account</Link>
      </p>
    </div>
  );
}

export default LoginPage;
