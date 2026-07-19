import { AdminPageHeader, AdminThemeStudio } from "../../admin";

export default function AdminThemesPage() {
  return (
    <div className="admin-page card">
      <AdminPageHeader
        title="Theme studio"
        description="Try palettes on the live app — great for showing options on a phone or tablet."
      />
      <div className="admin-page__body">
        <AdminThemeStudio showBlockChrome={false} />
      </div>
    </div>
  );
}
