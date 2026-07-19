import { Link } from "react-router-dom";
import { isAdmin, isAdminPath } from "../admin";

function NavIcon({ name }) {
  if (name === "list") {
    return (
      <svg viewBox="0 0 24 24" fill="none" aria-hidden="true">
        <path
          d="M4 7h16M4 12h16M4 17h10"
          stroke="currentColor"
          strokeWidth="1.75"
          strokeLinecap="round"
        />
      </svg>
    );
  }

  if (name === "admin") {
    return (
      <svg viewBox="0 0 24 24" fill="none" aria-hidden="true">
        <path
          d="M12 3l7 4v6c0 4.2-2.9 7.4-7 8-4.1-.6-7-3.8-7-8V7l7-4z"
          stroke="currentColor"
          strokeWidth="1.75"
          strokeLinejoin="round"
        />
        <path
          d="M9 12l2 2 4-4"
          stroke="currentColor"
          strokeWidth="1.75"
          strokeLinecap="round"
          strokeLinejoin="round"
        />
      </svg>
    );
  }

  return (
    <svg viewBox="0 0 24 24" fill="none" aria-hidden="true">
      <circle cx="12" cy="8" r="3.25" stroke="currentColor" strokeWidth="1.75" />
      <path
        d="M5.5 19.5c0-3.038 2.91-5.5 6.5-5.5s6.5 2.462 6.5 5.5"
        stroke="currentColor"
        strokeWidth="1.75"
        strokeLinecap="round"
      />
    </svg>
  );
}

function BottomNav({ pathname, atTargetCount = 0, currentUser }) {
  const isListActive =
    pathname === "/list" || pathname.startsWith("/list/");
  const isOverviewActive = pathname === "/dashboard";
  const isAdminActive = isAdminPath(pathname);
  const showAdmin = isAdmin(currentUser);

  return (
    <nav className="bottom-nav" aria-label="Main">
      <Link
        to="/list"
        className={`bottom-nav__item${isListActive ? " bottom-nav__item--active" : ""}`}
      >
        <span className="bottom-nav__icon-wrap">
          <NavIcon name="list" />
          {atTargetCount > 0 && (
            <span className="bottom-nav__badge" aria-label={`${atTargetCount} on sale`}>
              {atTargetCount}
            </span>
          )}
        </span>
        <span className="bottom-nav__label">My List</span>
      </Link>

      <Link
        to="/dashboard"
        className={`bottom-nav__item${isOverviewActive ? " bottom-nav__item--active" : ""}`}
      >
        <span className="bottom-nav__icon-wrap">
          <NavIcon name="overview" />
        </span>
        <span className="bottom-nav__label">Overview</span>
      </Link>

      {showAdmin && (
        <Link
          to="/admin"
          className={`bottom-nav__item bottom-nav__item--admin${isAdminActive ? " bottom-nav__item--active" : ""}`}
        >
          <span className="bottom-nav__icon-wrap">
            <NavIcon name="admin" />
          </span>
          <span className="bottom-nav__label">Admin</span>
        </Link>
      )}
    </nav>
  );
}

export default BottomNav;
