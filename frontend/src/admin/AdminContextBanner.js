import AdminRoleBadge from "./AdminRoleBadge";

/**
 * Context strip for pages where admins see cross-user or privileged data.
 * Reusable outside /admin routes (e.g. overview, support views).
 */
export default function AdminContextBanner({
  user,
  message,
  className = "",
}) {
  if (!user || user.role !== "admin") return null;

  return (
    <div
      className={`admin-context-banner${className ? ` ${className}` : ""}`}
      role="status"
    >
      <AdminRoleBadge user={user} size="sm" />
      <span className="admin-context-banner__text">
        {message || (
          <>
            Viewing as <strong>administrator</strong>
          </>
        )}
      </span>
    </div>
  );
}
