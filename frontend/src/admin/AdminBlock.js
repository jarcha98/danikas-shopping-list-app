/** Shell for a single admin building block (theme studio, future tools, etc.) */
export default function AdminBlock({ title, description, children }) {
  return (
    <section className="admin-block">
      <header className="admin-block__header">
        <h2 className="admin-block__title">{title}</h2>
        {description && <p className="admin-block__desc">{description}</p>}
      </header>
      <div className="admin-block__body">{children}</div>
    </section>
  );
}
