import { Link } from "react-router-dom";
import AdminRoleBadge from "./AdminRoleBadge";

/**
 * Layout wrapper for /admin/* pages — breadcrumb + distinct chrome.
 * Nested pages render via <AdminLayout /> and <Outlet />.
 */
export default function AdminShell({
  user,
  appName = "Wishlist",
  section = null,
  children,
}) {
  return (
    <div className="admin-shell">
      <nav className="admin-shell__breadcrumb" aria-label="Breadcrumb">
        <Link to="/list">{appName}</Link>
        <span className="admin-shell__sep" aria-hidden="true">
          /
        </span>
        {section ? (
          <>
            <Link to="/admin">Admin</Link>
            <span className="admin-shell__sep" aria-hidden="true">
              /
            </span>
            <span aria-current="page">{section.label}</span>
          </>
        ) : (
          <span aria-current="page">Admin</span>
        )}
      </nav>

      <div className="admin-shell__banner">
        <AdminRoleBadge user={user} />
        <span className="admin-shell__banner-text">Administrator console</span>
      </div>

      {children}
    </div>
  );
}
