import { Link, useLocation } from "react-router-dom";
import Logo from "../components/Logo";

function CheckEmailPage({ resendVerification, isResending }) {
  const location = useLocation();
  const email = location.state?.email || "";

  const onResend = async () => {
    if (!email) return;
    await resendVerification(email);
  };

  return (
    <div className="card card--auth">
      <div className="auth-logo">
        <Logo size={48} />
      </div>
      <h1 className="page-title">Check your email</h1>
      <p className="page-subtitle">
        We sent a confirmation link{email ? ` to ${email}` : ""}. Click it to
        activate your account, then come back here to log in.
      </p>

      {email && (
        <button
          type="button"
          className="btn btn--secondary btn--sm"
          onClick={onResend}
          disabled={isResending}
          style={{ marginBottom: "1rem" }}
        >
          {isResending ? "Sending…" : "Resend confirmation email"}
        </button>
      )}

      <Link to="/login" className="btn btn--primary" style={{ width: "100%" }}>
        Go to log in
      </Link>
    </div>
  );
}

export default CheckEmailPage;
