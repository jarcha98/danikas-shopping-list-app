import { AdminPageHeader, AdminUserManagement } from "../../admin";

export default function AdminUsersPage() {
  return (
    <div className="admin-page card">
      <AdminPageHeader
        title="Users & roles"
        description="Promote members to administrator or remove admin access. At least one administrator must remain."
      />
      <div className="admin-page__body">
        <AdminUserManagement showBlockChrome={false} />
      </div>
    </div>
  );
}
