function SignupPage({ signupForm, setSignupForm, handleSignup, isSigningUp }) {
  return (
    <div
      style={{
        background: "white",
        padding: "24px",
        borderRadius: "12px",
        boxShadow: "0 10px 30px rgba(0,0,0,0.08)",
        maxWidth: "500px",
        margin: "0 auto",
      }}
    >
      <h2 style={{ marginTop: 0 }}>Sign Up</h2>

      <form onSubmit={handleSignup}>
        <div style={{ marginBottom: "12px" }}>
          <input
            type="text"
            placeholder="Username"
            value={signupForm.username}
            onChange={(e) =>
              setSignupForm({ ...signupForm, username: e.target.value })
            }
            style={{
              width: "100%",
              padding: "10px",
              borderRadius: "6px",
              border: "1px solid #ccc",
              boxSizing: "border-box",
            }}
          />
        </div>

        <div style={{ marginBottom: "12px" }}>
          <input
            type="password"
            placeholder="Password"
            value={signupForm.password}
            onChange={(e) =>
              setSignupForm({ ...signupForm, password: e.target.value })
            }
            style={{
              width: "100%",
              padding: "10px",
              borderRadius: "6px",
              border: "1px solid #ccc",
              boxSizing: "border-box",
            }}
          />
        </div>

        <button
          type="submit"
          disabled={isSigningUp}
          style={{
            padding: "10px 14px",
            borderRadius: "6px",
            border: "none",
            background: "#28a745",
            color: "white",
            cursor: isSigningUp ? "not-allowed" : "pointer",
            opacity: isSigningUp ? 0.7 : 1,
          }}
        >
          {isSigningUp ? "Creating..." : "Create Account"}
        </button>
      </form>
    </div>
  );
}

export default SignupPage;
