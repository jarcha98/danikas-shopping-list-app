import { Outlet, useLocation } from "react-router-dom";
import { useAuth } from "../auth/useAuth";
import AdminNav from "./AdminNav";
import AdminShell from "./AdminShell";
import { getAdminSection } from "./sections";

/** Layout for all /admin/* routes — shell, section nav, and nested page outlet */
export default function AdminLayout() {
  const { currentUser } = useAuth();
  const { pathname } = useLocation();
  const section = getAdminSection(pathname);

  return (
    <AdminShell user={currentUser} section={section}>
      <AdminNav />
      <Outlet />
    </AdminShell>
  );
}
