import { Link } from "react-router-dom";
import { ADMIN_SECTIONS, AdminPageHeader } from "../../admin";
import { countDealItems } from "../../utils/appBadge";
import { recentItems } from "../../utils/listItems";

function formatPrice(value) {
  if (value == null || value === "") return null;
  return `$${Number(value).toFixed(2)}`;
}

export default function AdminOverviewPage({
  loadingProtectedData,
  usersData,
  listItemsData,
}) {
  const allItems = listItemsData?.items || [];
  const householdDeals = countDealItems(allItems);
  const householdChecked = allItems.filter((item) => item.checked).length;
  const activity = recentItems(allItems, 5);

  return (
    <div className="admin-page card">
      <AdminPageHeader
        title="Household"
        description="Aggregate activity across all accounts. Open My List to browse every item."
      />

      <div className="stats-grid admin-household-stats">
        <div className="stat-card">
          <div className="stat-card__label">Users</div>
          <div className="stat-card__value">
            {loadingProtectedData ? "…" : usersData?.count || 0}
          </div>
        </div>
        <div className="stat-card">
          <div className="stat-card__label">All items</div>
          <div className="stat-card__value">
            {loadingProtectedData ? "…" : listItemsData?.count || 0}
          </div>
        </div>
        <div className="stat-card">
          <div className="stat-card__label">On sale</div>
          <div className="stat-card__value stat-card__value--good">
            {loadingProtectedData ? "…" : householdDeals}
          </div>
        </div>
        <div className="stat-card">
          <div className="stat-card__label">Checked off</div>
          <div className="stat-card__value">
            {loadingProtectedData ? "…" : householdChecked}
          </div>
        </div>
      </div>

      <section className="admin-household-activity">
        <div className="admin-household-activity__header">
          <h2 className="section-heading">Recent activity</h2>
          <Link to="/list" className="btn btn--ghost btn--sm">
            Open My List
          </Link>
        </div>
        {activity.length === 0 ? (
          <div className="empty-state">No items yet across the household.</div>
        ) : (
          <ul className="admin-activity-list">
            {activity.map((item) => (
              <li key={item.id} className="recent-item">
                <div
                  className={`recent-item__name${
                    item.checked ? " recent-item__name--checked" : ""
                  }`}
                >
                  {item.name}
                </div>
                <div className="recent-item__meta">
                  {item.owner_username || "Unknown user"}
                  {" · "}
                  {item.checked ? "Checked off" : "Still looking"}
                  {item.target_price != null &&
                    ` · Target ${formatPrice(item.target_price)}`}
                  {item.price_status === "below_retail" && " · On sale"}
                </div>
              </li>
            ))}
          </ul>
        )}
      </section>

      <h2 className="section-heading">Admin tools</h2>
      <div className="admin-overview">
        {ADMIN_SECTIONS.map((section) => (
          <Link key={section.id} to={section.path} className="admin-overview__card">
            <h2 className="admin-overview__title">{section.label}</h2>
            <p className="admin-overview__desc">{section.description}</p>
            <span className="admin-overview__cta">Open →</span>
          </Link>
        ))}
      </div>
    </div>
  );
}
