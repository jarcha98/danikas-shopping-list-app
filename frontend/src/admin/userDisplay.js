/** Role / account labels — portable across apps using this admin kit */

export function isAdmin(user) {
  return user?.role === "admin";
}

/** Short label for nav, menus, compact UI */
export function formatUserLabel(user) {
  if (!user?.username) return "";
  if (user.username === "admin" && isAdmin(user)) {
    return "Admin";
  }
  if (isAdmin(user)) {
    return `${user.username} (Admin)`;
  }
  return user.username;
}

/** Full role name for account menu and banners */
export function getRoleLabel(user) {
  if (!user?.role) return null;
  if (user.role === "admin") return "Administrator";
  if (user.role === "user") return "Member";
  return user.role;
}

/** Primary line in account menu trigger */
export function formatAccountHeading(user) {
  if (!user?.username) return "Account";
  if (user.username === "admin" && isAdmin(user)) {
    return "Admin";
  }
  return user.username;
}

/** Secondary line — email or role hint */
export function formatAccountSubline(user) {
  if (user?.email) return user.email;
  const role = getRoleLabel(user);
  return role || "";
}
