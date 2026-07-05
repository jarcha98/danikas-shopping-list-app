import { Link } from "react-router-dom";

function Header({ isAuthenticated, currentUser, onLogout, isLoggingOut, pathname }) {
  const navLinkStyle = (path) => ({
    color: pathname === path ? "#111" : "#3b5bdb",
    fontWeight: pathname === path ? "bold" : "normal",
    textDecoration: "none",
  });

  return (
    <div
      style={{
        background: "white",
        borderBottom: "1px solid #ddd",
      }}
    >
      <div
        style={{
          maxWidth: "900px",
          margin: "0 auto",
          padding: "14px 20px",
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
        }}
      >
        <div style={{ fontWeight: "bold", fontSize: "20px" }}>App Builder</div>

        <div style={{ display: "flex", gap: "14px", alignItems: "center" }}>
          {isAuthenticated ? (
            <>
              <Link to="/dashboard" style={navLinkStyle("/dashboard")}>
                Dashboard
              </Link>
              <Link to="/notes" style={navLinkStyle("/notes")}>
                Notes
              </Link>
              <span style={{ fontSize: "14px", color: "#555" }}>
                {currentUser?.username}
              </span>
              <button
                onClick={onLogout}
                disabled={isLoggingOut}
                style={{
                  padding: "8px 12px",
                  borderRadius: "6px",
                  border: "none",
                  background: "#6c757d",
                  color: "white",
                  cursor: isLoggingOut ? "not-allowed" : "pointer",
                  opacity: isLoggingOut ? 0.7 : 1,
                }}
              >
                {isLoggingOut ? "Logging out..." : "Logout"}
              </button>
            </>
          ) : (
            <>
              <Link to="/login" style={navLinkStyle("/login")}>
                Login
              </Link>
              <Link to="/signup" style={navLinkStyle("/signup")}>
                Sign Up
              </Link>
            </>
          )}
        </div>
      </div>
    </div>
  );
}

export default Header;
