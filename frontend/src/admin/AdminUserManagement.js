import { useCallback, useEffect, useMemo, useState } from "react";
import { deleteUserById, getUsers, updateUserRole } from "../api/users";
import { useAuth } from "../auth/useAuth";
import AdminBlock from "./AdminBlock";
import AdminRoleBadge from "./AdminRoleBadge";
import { getRoleLabel, isAdmin } from "./userDisplay";

const ROLE_FILTERS = [
  { id: "all", label: "All" },
  { id: "admin", label: "Admins" },
  { id: "user", label: "Members" },
];

function canDemote(user, currentUser, adminCount) {
  if (!isAdmin(user)) return false;
  if (user.id === currentUser?.id) return false;
  if (adminCount <= 1) return false;
  return true;
}

function matchesSearch(user, query) {
  if (!query) return true;
  const haystack = `${user.username} ${user.email || ""}`.toLowerCase();
  return haystack.includes(query);
}

function matchesRoleFilter(user, roleFilter) {
  if (roleFilter === "all") return true;
  if (roleFilter === "admin") return isAdmin(user);
  return user.role === "user";
}

export default function AdminUserManagement({ showBlockChrome = true }) {
  const { currentUser } = useAuth();
  const [users, setUsers] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");
  const [busyUserId, setBusyUserId] = useState(null);
  const [searchQuery, setSearchQuery] = useState("");
  const [roleFilter, setRoleFilter] = useState("all");

  const adminCount = users.filter((user) => user.role === "admin").length;
  const normalizedSearch = searchQuery.trim().toLowerCase();

  const filteredUsers = useMemo(
    () =>
      users.filter(
        (user) =>
          matchesSearch(user, normalizedSearch) &&
          matchesRoleFilter(user, roleFilter),
      ),
    [users, normalizedSearch, roleFilter],
  );

  const roleCounts = useMemo(
    () => ({
      all: users.length,
      admin: users.filter((user) => isAdmin(user)).length,
      user: users.filter((user) => user.role === "user").length,
    }),
    [users],
  );

  const loadUsers = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const data = await getUsers();
      setUsers(data?.users || []);
    } catch (err) {
      setError(err.message || "Could not load users");
      setUsers([]);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadUsers();
  }, [loadUsers]);

  const handleRoleChange = async (user, newRole) => {
    const demoting = newRole === "user" && isAdmin(user);
    if (
      demoting &&
      !window.confirm(
        `Remove administrator access from ${user.username}? They will keep their account as a regular member.`,
      )
    ) {
      return;
    }

    setBusyUserId(user.id);
    setMessage("");
    setError("");

    try {
      const data = await updateUserRole(user.id, newRole);
      setUsers(data?.users || []);
      setMessage(data?.message || "Role updated");
    } catch (err) {
      setError(err.message || "Could not update role");
    } finally {
      setBusyUserId(null);
    }
  };

  const handleDelete = async (user) => {
    if (
      !window.confirm(
        `Permanently delete ${user.username}? Their wishlist and data will be removed.`,
      )
    ) {
      return;
    }

    setBusyUserId(user.id);
    setMessage("");
    setError("");

    try {
      const data = await deleteUserById(user.id);
      setUsers(data?.users || []);
      setMessage(data?.message || "User deleted");
    } catch (err) {
      setError(err.message || "Could not delete user");
    } finally {
      setBusyUserId(null);
    }
  };

  const panel = (
    <>
      {message && <div className="alert alert--success admin-users__alert">{message}</div>}
      {error && <div className="alert alert--error admin-users__alert">{error}</div>}

      {!loading && users.length > 0 && (
        <div className="admin-users__toolbar">
          <label className="admin-users__search">
            <span className="visually-hidden">Search users</span>
            <input
              type="search"
              className="form-input admin-users__search-input"
              placeholder="Search by name or email…"
              value={searchQuery}
              onChange={(event) => setSearchQuery(event.target.value)}
              autoComplete="off"
            />
          </label>

          <div
            className="admin-users__filters"
            role="tablist"
            aria-label="Filter by role"
          >
            {ROLE_FILTERS.map((filter) => (
              <button
                key={filter.id}
                type="button"
                role="tab"
                aria-selected={roleFilter === filter.id}
                className={`admin-users__filter${roleFilter === filter.id ? " admin-users__filter--active" : ""}`}
                onClick={() => setRoleFilter(filter.id)}
              >
                {filter.label}
                <span className="admin-users__filter-count">
                  {roleCounts[filter.id]}
                </span>
              </button>
            ))}
          </div>
        </div>
      )}

      {loading ? (
        <p className="admin-users__meta">Loading users…</p>
      ) : users.length === 0 ? (
        <p className="admin-users__meta">No users found.</p>
      ) : filteredUsers.length === 0 ? (
        <p className="admin-users__meta">
          No users match your search
          {roleFilter !== "all" ? ` in ${ROLE_FILTERS.find((f) => f.id === roleFilter)?.label}` : ""}.
        </p>
      ) : (
        <ul className="admin-users__list">
          {filteredUsers.map((user) => {
            const busy = busyUserId === user.id;
            const isSelf = user.id === currentUser?.id;
            const demotable = canDemote(user, currentUser, adminCount);

            return (
              <li key={user.id} className="admin-users__row">
                <div className="admin-users__identity">
                  <div className="admin-users__name">
                    {user.username}
                    {isSelf && <span className="admin-users__you">(you)</span>}
                  </div>
                  <div className="admin-users__meta">
                    {user.email || "No email"}
                    {user.email && !user.email_verified && " · unverified"}
                  </div>
                  <div className="admin-users__role-line">
                    {isAdmin(user) ? (
                      <AdminRoleBadge user={user} size="sm" />
                    ) : (
                      <span className="admin-users__member">{getRoleLabel(user)}</span>
                    )}
                  </div>
                </div>

                <div className="admin-users__actions">
                  {isAdmin(user) ? (
                    <button
                      type="button"
                      className="btn btn--ghost btn--sm"
                      disabled={busy || !demotable}
                      title={
                        isSelf
                          ? "You cannot remove your own admin access"
                          : adminCount <= 1
                            ? "At least one administrator is required"
                            : "Remove administrator access"
                      }
                      onClick={() => handleRoleChange(user, "user")}
                    >
                      {busy ? "…" : "Remove admin"}
                    </button>
                  ) : (
                    <button
                      type="button"
                      className="btn btn--secondary btn--sm"
                      disabled={busy}
                      onClick={() => handleRoleChange(user, "admin")}
                    >
                      {busy ? "…" : "Make admin"}
                    </button>
                  )}

                  {!isSelf && (
                    <button
                      type="button"
                      className="btn btn--danger btn--sm"
                      disabled={busy || (isAdmin(user) && adminCount <= 1)}
                      title={
                        isAdmin(user) && adminCount <= 1
                          ? "Cannot delete the last administrator"
                          : "Delete account"
                      }
                      onClick={() => handleDelete(user)}
                    >
                      {busy ? "…" : "Delete"}
                    </button>
                  )}
                </div>
              </li>
            );
          })}
        </ul>
      )}

      <p className="admin-users__foot">
        {adminCount} administrator{adminCount === 1 ? "" : "s"} · {users.length} total
        {filteredUsers.length !== users.length && (
          <> · showing {filteredUsers.length}</>
        )}
      </p>
    </>
  );

  if (!showBlockChrome) {
    return panel;
  }

  return (
    <AdminBlock
      title="Users & roles"
      description="Promote members to administrator or remove admin access. At least one administrator must remain."
    >
      {panel}
    </AdminBlock>
  );
}
