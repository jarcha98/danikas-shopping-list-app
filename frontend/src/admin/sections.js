/**
 * Admin section registry — add a row here when you add a new /admin/* page.
 * Each section is one primary admin function (users, themes, settings, etc.).
 */
export const ADMIN_SECTIONS = [
  {
    id: "users",
    path: "/admin/users",
    label: "Users & roles",
    description: "Promote, demote, and remove accounts.",
    navLabel: "Users",
  },
  {
    id: "themes",
    path: "/admin/themes",
    label: "Theme studio",
    description: "Preview palettes and switch the app theme.",
    navLabel: "Themes",
  },
];

export function getAdminSection(pathname) {
  return ADMIN_SECTIONS.find(
    (section) =>
      pathname === section.path || pathname.startsWith(`${section.path}/`),
  );
}

export function isAdminPath(pathname) {
  return pathname === "/admin" || pathname.startsWith("/admin/");
}
