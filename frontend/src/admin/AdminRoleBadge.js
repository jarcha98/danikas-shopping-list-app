import { isAdmin } from "./userDisplay";

/** Small pill indicating administrator — show anywhere the role must be obvious */
export default function AdminRoleBadge({ user, className = "", size = "md" }) {
  if (!isAdmin(user)) return null;

  return (
    <span
      className={`admin-role-badge admin-role-badge--${size}${className ? ` ${className}` : ""}`}
      title="Administrator"
    >
      Admin
    </span>
  );
}
