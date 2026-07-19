import { useEffect, useId, useRef, useState } from "react";
import { Link } from "react-router-dom";
import AdminRoleBadge from "./AdminRoleBadge";
import {
  formatAccountHeading,
  formatAccountSubline,
  getRoleLabel,
  isAdmin,
} from "./userDisplay";

/**
 * Account dropdown — username, role, admin entry, sign out.
 * Portable: pass app-specific links via `extraLinks` if needed later.
 */
export default function AccountMenu({
  user,
  onLogout,
  isLoggingOut = false,
  adminHref = "/admin",
}) {
  const [open, setOpen] = useState(false);
  const rootRef = useRef(null);
  const menuId = useId();

  useEffect(() => {
    if (!open) return undefined;

    const onPointerDown = (event) => {
      if (rootRef.current && !rootRef.current.contains(event.target)) {
        setOpen(false);
      }
    };

    const onKeyDown = (event) => {
      if (event.key === "Escape") setOpen(false);
    };

    document.addEventListener("mousedown", onPointerDown);
    document.addEventListener("keydown", onKeyDown);
    return () => {
      document.removeEventListener("mousedown", onPointerDown);
      document.removeEventListener("keydown", onKeyDown);
    };
  }, [open]);

  if (!user) return null;

  const heading = formatAccountHeading(user);
  const subline = formatAccountSubline(user);
  const roleLabel = getRoleLabel(user);

  return (
    <div className="account-menu" ref={rootRef}>
      <button
        type="button"
        className="account-menu__trigger"
        aria-expanded={open}
        aria-haspopup="menu"
        aria-controls={menuId}
        onClick={() => setOpen((prev) => !prev)}
      >
        {isAdmin(user) && <AdminRoleBadge user={user} size="sm" />}
        <span className="account-menu__trigger-label">{heading}</span>
        <svg
          className={`account-menu__chevron${open ? " account-menu__chevron--open" : ""}`}
          viewBox="0 0 16 16"
          aria-hidden="true"
        >
          <path
            d="M4 6l4 4 4-4"
            fill="none"
            stroke="currentColor"
            strokeWidth="1.5"
            strokeLinecap="round"
            strokeLinejoin="round"
          />
        </svg>
      </button>

      {open && (
        <div className="account-menu__panel" id={menuId} role="menu">
          <div className="account-menu__identity">
            <div className="account-menu__name">{heading}</div>
            {subline && <div className="account-menu__meta">{subline}</div>}
            {roleLabel && (
              <div className="account-menu__role">
                {isAdmin(user) && <AdminRoleBadge user={user} size="sm" />}
                <span>{roleLabel}</span>
              </div>
            )}
          </div>

          {isAdmin(user) && (
            <>
              <div className="account-menu__divider" role="separator" />
              <Link
                to={adminHref}
                className="account-menu__item account-menu__item--admin"
                role="menuitem"
                onClick={() => setOpen(false)}
              >
                Admin dashboard
              </Link>
            </>
          )}

          <div className="account-menu__divider" role="separator" />
          <button
            type="button"
            className="account-menu__item account-menu__item--logout"
            role="menuitem"
            onClick={() => {
              setOpen(false);
              onLogout();
            }}
            disabled={isLoggingOut}
          >
            {isLoggingOut ? "Logging out…" : "Log out"}
          </button>
        </div>
      )}
    </div>
  );
}
