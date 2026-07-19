import { Link, useLocation, useNavigate, useParams } from "react-router-dom";
import { useEffect, useState } from "react";
import {
  formatPrice,
  formatCheckedAt,
  sourceDisplayPrice,
  priceStatus,
  bestItemPrice,
  isWeakItemTitle,
  primaryRetailer,
} from "../utils/itemDisplay";
import { collectCategories } from "../utils/categories";
import ItemThumb from "../components/ItemThumb";

const emptySourceForm = {
  retailer: "",
  url: "",
  price_seen: "",
};

function ItemDetailPage({
  currentUser,
  listItemsData,
  itemForm,
  setItemForm,
  handleUpdateItem,
  toggleItemChecked,
  handleCreateSource,
  deleteSource,
  deleteItem,
  handleFetchImage,
  handleRefreshFromSource,
  handleCheckPrice,
  isUpdatingItem,
  isCreatingSource,
  isFetchingImage,
  isRefreshingFromSource,
  checkingSourceId,
  deletingSourceId,
  togglingItemId,
  deletingItemId,
}) {
  const { itemId } = useParams();
  const location = useLocation();
  const navigate = useNavigate();
  const numericId = Number(itemId);

  const item = listItemsData?.items?.find((i) => i.id === numericId);

  const [sourceForm, setSourceForm] = useState(emptySourceForm);
  const [showSourceForm, setShowSourceForm] = useState(false);
  const [copiedSourceId, setCopiedSourceId] = useState(null);

  useEffect(() => {
    if (item) {
      setItemForm({
        name: item.name,
        checked: item.checked,
        notes: item.notes || "",
        target_price:
          item.target_price != null ? String(item.target_price) : "",
        image_url: item.image_url || "",
        category: item.category || "",
      });
    }
  }, [item, setItemForm]);

  if (!listItemsData) {
    return (
      <div className="card">
        <p className="page-subtitle">Loading item…</p>
      </div>
    );
  }

  if (!item) {
    return (
      <div className="card">
        <h1 className="page-title">Item not found</h1>
        <p className="page-subtitle">It may have been removed.</p>
        <Link to="/list" className="btn btn--secondary">
          ← Back to list
        </Link>
      </div>
    );
  }

  const searchWeb = () => {
    window.open(
      `https://www.google.com/search?tbm=shop&q=${encodeURIComponent(item.name)}`,
      "_blank",
      "noopener,noreferrer"
    );
  };

  const onUpdate = async (e) => {
    e.preventDefault();
    await handleUpdateItem(e, numericId);
  };

  const onAddSource = async (e) => {
    e.preventDefault();
    await handleCreateSource(numericId, sourceForm);
    setSourceForm(emptySourceForm);
    setShowSourceForm(false);
  };

  const onDelete = () => {
    deleteItem(numericId, () => navigate("/list"));
  };

  const copyIssueTemplate = async (source) => {
    if (!source?.url) return;
    const payload = [
      "Wishlist link issue",
      `Item: ${item.name}`,
      `Store: ${source.retailer || "Unknown"}`,
      `URL: ${source.url}`,
      "",
      "Problem: Could not auto-read price/details.",
    ].join("\n");
    try {
      await navigator.clipboard.writeText(payload);
      setCopiedSourceId(source.id);
      window.setTimeout(() => setCopiedSourceId(null), 1800);
    } catch {
      // ignore clipboard failures
    }
  };

  const sources = item.sources || [];
  const hasStoreLink = sources.some((source) => source.url);
  const showRefreshName = hasStoreLink && isWeakItemTitle(item.name);
  const showWatchSetup = new URLSearchParams(location.search).get("setup") === "watch";
  const status = priceStatus(item);
  const bestPrice = bestItemPrice(item);
  const categorySuggestions = collectCategories(listItemsData?.items || []);

  return (
    <div className="detail-page">
      <Link to="/list" className="detail-page__back">
        ← Back to list
      </Link>

      {item.is_draft && (
        <div className="alert alert--info list-alert">
          <strong>Draft item</strong> — we couldn&apos;t read a proper product name from
          the store link. Rename it below, or delete if it was added by mistake.
        </div>
      )}
      {showWatchSetup && (
        <div className="alert alert--info list-alert">
          <strong>Needs setup</strong> — to enable alerts, set a baseline price
          (Price seen) and run at least one check on a store link.
        </div>
      )}

      <div className="card detail-card">
        <div className="detail-card__hero">
          <ItemThumb
            name={item.name}
            imageUrl={item.image_url || itemForm.image_url}
            size="lg"
            checked={item.checked}
          />
          <div className="detail-card__hero-text">
            <h1 className="page-title detail-card__title">{item.name}</h1>
            {item.target_price != null && (
              <p className="detail-card__target">
                Target {formatPrice(item.target_price)}
              </p>
            )}
            {status && bestPrice != null && (
              <p
                className={`price-badge price-badge--${
                  status === "below_target" ? "good" : "high"
                }`}
              >
                {status === "below_target"
                  ? `At or below target — ${formatPrice(bestPrice)}`
                  : `Above target — ${formatPrice(bestPrice)}`}
              </p>
            )}
            {currentUser?.role === "admin" && item.owner_username && (
              <p className="recent-item__meta">{item.owner_username}</p>
            )}
          </div>
        </div>

        <div className="detail-card__actions-row">
          <label className="detail-check">
            <input
              type="checkbox"
              checked={item.checked}
              disabled={togglingItemId === item.id}
              onChange={() => toggleItemChecked(item)}
            />
            <span>{item.checked ? "Checked off" : "Mark as bought"}</span>
          </label>
          <div className="form-row">
            <button
              type="button"
              className="btn btn--ghost btn--sm"
              onClick={searchWeb}
            >
              Search web
            </button>
            <button
              type="button"
              className="btn btn--danger btn--sm"
              onClick={onDelete}
              disabled={deletingItemId === item.id}
            >
              {deletingItemId === item.id ? "…" : "Delete"}
            </button>
          </div>
        </div>

        <form onSubmit={onUpdate} className="detail-form">
          <h2 className="section-heading">Details</h2>

          <div className="form-group">
            <label className="form-label" htmlFor="detail-name">
              Name
            </label>
            <input
              id="detail-name"
              type="text"
              className="form-input"
              value={itemForm.name}
              onChange={(e) =>
                setItemForm({ ...itemForm, name: e.target.value })
              }
            />
            {showRefreshName && (
              <div className="form-row" style={{ marginTop: "0.5rem" }}>
                <button
                  type="button"
                  className="btn btn--ghost btn--sm"
                  onClick={() => handleRefreshFromSource(numericId)}
                  disabled={isRefreshingFromSource}
                >
                  {isRefreshingFromSource
                    ? "Reading store link…"
                    : "Fix name from store link"}
                </button>
              </div>
            )}
            {showRefreshName && (
              <p className="form-hint">
                This looks like a product code — we can try to read the real name
                from your store link{primaryRetailer(item) ? ` (${primaryRetailer(item)})` : ""}.
              </p>
            )}
          </div>

          <div className="form-group">
            <label className="form-label" htmlFor="detail-category">
              Category
            </label>
            <input
              id="detail-category"
              type="text"
              className="form-input"
              list="category-suggestions"
              placeholder="e.g. Home, Clothes, Gifts"
              value={itemForm.category}
              onChange={(e) =>
                setItemForm({ ...itemForm, category: e.target.value })
              }
              maxLength={40}
            />
            <p className="form-hint">Optional — shows as a filter on My List.</p>
            <datalist id="category-suggestions">
              {categorySuggestions.map((category) => (
                <option key={category} value={category} />
              ))}
            </datalist>
          </div>

          <div className="form-group">
            <label className="form-label" htmlFor="detail-notes">
              Notes
            </label>
            <textarea
              id="detail-notes"
              className="form-textarea"
              placeholder="Size, colour, model, preferences…"
              value={itemForm.notes}
              onChange={(e) =>
                setItemForm({ ...itemForm, notes: e.target.value })
              }
              rows={3}
            />
          </div>

          <div className="form-group">
            <label className="form-label" htmlFor="detail-target">
              Target price
            </label>
            <input
              id="detail-target"
              type="number"
              step="0.01"
              min="0"
              className="form-input"
              placeholder="Optional"
              value={itemForm.target_price}
              onChange={(e) =>
                setItemForm({ ...itemForm, target_price: e.target.value })
              }
            />
          </div>

          <div className="form-group">
            <label className="form-label" htmlFor="detail-image">
              Photo
            </label>
            <p className="form-hint">
              Filled automatically when you add from a link. Only paste a direct
              image URL if you need to override it.
            </p>
            <input
              id="detail-image"
              type="url"
              className="form-input"
              placeholder="Usually left blank"
              value={itemForm.image_url}
              onChange={(e) =>
                setItemForm({ ...itemForm, image_url: e.target.value })
              }
            />
          </div>

          {hasStoreLink && (
            <div className="form-row" style={{ marginBottom: "1rem" }}>
              <button
                type="button"
                className="btn btn--secondary btn--sm"
                disabled={isFetchingImage}
                onClick={() => handleFetchImage(numericId)}
              >
                {isFetchingImage ? "Fetching…" : "Use image from store link"}
              </button>
            </div>
          )}

          <button
            type="submit"
            className="btn btn--primary"
            disabled={isUpdatingItem}
          >
            {isUpdatingItem ? "Saving…" : "Save changes"}
          </button>
        </form>

        <section
          className={`detail-sources${showWatchSetup ? " detail-sources--highlight" : ""}`}
        >
          <h2 className="section-heading">Where to buy</h2>

          {sources.length === 0 ? (
            <p className="recent-item__meta">No stores saved yet.</p>
          ) : (
            <ul className="source-list">
              {sources.map((source) => {
                const displayPrice = sourceDisplayPrice(source);
                const checkedAt = formatCheckedAt(source.last_checked);

                return (
                <li key={source.id} className="source-card">
                  <div>
                    <div className="source-card__retailer">{source.retailer}</div>
                    {displayPrice != null && (
                      <div className="source-card__price">
                        {formatPrice(displayPrice)}
                        {source.last_price != null &&
                          source.price_seen != null &&
                          source.last_price !== source.price_seen && (
                            <span className="source-card__was">
                              {" "}
                              (listed {formatPrice(source.price_seen)})
                            </span>
                          )}
                      </div>
                    )}
                    {checkedAt && (
                      <div className="source-card__checked">
                        Last checked {checkedAt}
                      </div>
                    )}
                    {source.url && (
                      <a
                        href={source.url}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="source-card__link"
                      >
                        View product →
                      </a>
                    )}
                    {source.url && (
                      <button
                        type="button"
                        className="source-card__report"
                        onClick={() => copyIssueTemplate(source)}
                      >
                        {copiedSourceId === source.id
                          ? "Copied issue details"
                          : "Copy link for support"}
                      </button>
                    )}
                  </div>
                  <div className="source-card__actions">
                    {source.url && (
                      <button
                        type="button"
                        className="btn btn--secondary btn--sm"
                        onClick={() => handleCheckPrice(item.id, source.id)}
                        disabled={checkingSourceId === source.id}
                      >
                        {checkingSourceId === source.id
                          ? "Checking…"
                          : "Check price"}
                      </button>
                    )}
                    <button
                      type="button"
                      className="btn btn--ghost btn--sm"
                      onClick={() => deleteSource(item.id, source.id)}
                      disabled={deletingSourceId === source.id}
                    >
                      {deletingSourceId === source.id ? "…" : "Remove"}
                    </button>
                  </div>
                </li>
              );
              })}
            </ul>
          )}

          {showSourceForm ? (
            <form className="source-form" onSubmit={onAddSource}>
              <div className="form-group">
                <input
                  type="text"
                  className="form-input"
                  placeholder="Store name"
                  value={sourceForm.retailer}
                  onChange={(e) =>
                    setSourceForm({ ...sourceForm, retailer: e.target.value })
                  }
                />
              </div>
              <div className="form-group">
                <input
                  type="url"
                  className="form-input"
                  placeholder="Product link (optional)"
                  value={sourceForm.url}
                  onChange={(e) =>
                    setSourceForm({ ...sourceForm, url: e.target.value })
                  }
                />
              </div>
              <div className="form-group">
                <input
                  type="number"
                  step="0.01"
                  min="0"
                  className="form-input"
                  placeholder="Price seen (optional)"
                  value={sourceForm.price_seen}
                  onChange={(e) =>
                    setSourceForm({ ...sourceForm, price_seen: e.target.value })
                  }
                />
              </div>
              <div className="form-row">
                <button
                  type="submit"
                  className="btn btn--primary btn--sm"
                  disabled={isCreatingSource}
                >
                  {isCreatingSource ? "Saving…" : "Save store"}
                </button>
                <button
                  type="button"
                  className="btn btn--ghost btn--sm"
                  onClick={() => {
                    setShowSourceForm(false);
                    setSourceForm(emptySourceForm);
                  }}
                >
                  Cancel
                </button>
              </div>
            </form>
          ) : (
            <button
              type="button"
              className="btn btn--secondary btn--sm"
              onClick={() => setShowSourceForm(true)}
            >
              + Add store
            </button>
          )}
        </section>
      </div>
    </div>
  );
}

export default ItemDetailPage;
