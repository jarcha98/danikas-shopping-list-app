import { useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import Logo from "../components/Logo";

function VerifyEmailPage({ verifyEmailToken }) {
  const [searchParams] = useSearchParams();
  const token = searchParams.get("token") || "";
  const [status, setStatus] = useState("loading");
  const [message, setMessage] = useState("");

  useEffect(() => {
    if (!token) {
      setStatus("error");
      setMessage("Missing verification link.");
      return;
    }

    const run = async () => {
      try {
        const result = await verifyEmailToken(token);
        setStatus("success");
        setMessage(result.message || "Email confirmed!");
      } catch (err) {
        setStatus("error");
        setMessage(err.message || "Could not verify email.");
      }
    };

    run();
  }, [token, verifyEmailToken]);

  return (
    <div className="card card--auth">
      <div className="auth-logo">
        <Logo size={48} />
      </div>
      <h1 className="page-title">
        {status === "loading" && "Confirming email…"}
        {status === "success" && "You're all set"}
        {status === "error" && "Verification failed"}
      </h1>
      <p className="page-subtitle">{message}</p>

      {status !== "loading" && (
        <Link to="/login" className="btn btn--primary" style={{ width: "100%" }}>
          Log in
        </Link>
      )}
    </div>
  );
}

export default VerifyEmailPage;
