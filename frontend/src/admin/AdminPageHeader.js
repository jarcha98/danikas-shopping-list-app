/** Page header for a single /admin/* function */
export default function AdminPageHeader({ eyebrow = "Admin only", title, description }) {
  return (
    <header className="admin-page__header">
      {eyebrow && <p className="admin-page__eyebrow">{eyebrow}</p>}
      <h1 className="page-title">{title}</h1>
      {description && <p className="page-subtitle admin-page__intro">{description}</p>}
    </header>
  );
}
