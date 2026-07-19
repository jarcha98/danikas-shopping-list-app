import { Link } from "react-router-dom";
import Logo from "./Logo";
import { AccountMenu, isAdmin, isAdminPath } from "../admin";

function Header({
  isAuthenticated,
  currentUser,
  onLogout,
  isLoggingOut,
  pathname,
  atTargetCount = 0,
}) {
  const isAdminRoute = isAdminPath(pathname);

  const navClass = (path) => {
    const isActive =
      path === "/list"
        ? pathname === "/list" || pathname.startsWith("/list/")
        : pathname === path || pathname.startsWith(`${path}/`);
    return `nav-link${isActive ? " nav-link--active" : ""}`;
  };

  const headerClass = [
    "site-header",
    isAdminRoute ? "site-header--admin" : "",
  ]
    .filter(Boolean)
    .join(" ");

  return (
    <header className={headerClass}>
      <div className="site-header__inner">
        <Link
          to={isAuthenticated ? "/list" : "/login"}
          className="site-header__brand"
        >
          <Logo size={36} className="site-header__logo" />
          <div className="site-header__brand-text">
            <div className="site-header__title">Wishlist</div>
            <div className="site-header__tagline">
              {isAdminRoute ? "Admin console" : "Save what you love"}
            </div>
          </div>
        </Link>

        {isAuthenticated ? (
          <>
            <nav
              className="site-header__nav site-header__nav--desktop"
              aria-label="Main"
            >
              <Link to="/list" className={navClass("/list")}>
                My List
                {atTargetCount > 0 && (
                  <span className="nav-badge" aria-label={`${atTargetCount} on sale`}>
                    {atTargetCount}
                  </span>
                )}
              </Link>
              <Link to="/dashboard" className={navClass("/dashboard")}>
                Overview
              </Link>
              {isAdmin(currentUser) && (
                <Link to="/admin" className={`${navClass("/admin")} nav-link--admin`}>
                  Admin
                </Link>
              )}
            </nav>

            <AccountMenu
              user={currentUser}
              onLogout={onLogout}
              isLoggingOut={isLoggingOut}
            />
          </>
        ) : (
          <nav
            className="site-header__nav site-header__nav--desktop"
            aria-label="Account"
          >
            <Link to="/login" className={navClass("/login")}>
              Log in
            </Link>
            <Link to="/signup" className={navClass("/signup")}>
              Sign up
            </Link>
          </nav>
        )}
      </div>
    </header>
  );
}

export default Header;
