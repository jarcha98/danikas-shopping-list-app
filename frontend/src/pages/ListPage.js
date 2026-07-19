import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { enrichSearchResults, searchProductListings } from "../api/listItems";
import ItemThumb from "../components/ItemThumb";
import CategoryAssignMenu from "../components/CategoryAssignMenu";
import {
  itemSummary,
  isOnSale,
  priceStatus,
  bestItemPrice,
  formatPrice,
  itemCardTitle,
  itemCardHint,
  itemCardEyebrow,
  isDraftItem,
  addedItemPrice,
  watchPriceStatus,
  isWatchReady,
  watchPriceBadge,
  watchPriceDelta,
  formatPriceDelta,
} from "../utils/itemDisplay";
import {
  categoryKey,
  collectCategories,
  matchesCategory,
} from "../utils/categories";
import {
  applySearchRetryFromResponse,
  clearSearchBlockedUntil,
  readSearchBlockedUntil,
  searchBlockedNotice,
  searchRetrySeconds,
  writeSearchBlockedUntil,
} from "../utils/searchRetry";

function formatHostname(url) {
  try {
    return new URL(url).hostname.replace(/^www\./i, "");
  } catch {
    return "";
  }
}

function sortByDeals(a, b) {
  const rank = (item) => {
    const status = priceStatus(item);
    if (status === "below_retail") return 0;
    if (status === "below_target") return 1;
    return 2;
  };
  const diff = rank(a) - rank(b);
  if (diff !== 0) return diff;
  return a.id - b.id;
}

function looksLikeUrl(value) {
  return /^https?:\/\//i.test(String(value || "").trim());
}

const CHECKED_SECTION_KEY = "wishlist-show-checked";
const DRAFTS_SECTION_KEY = "wishlist-show-drafts";

function readCheckedSectionPref() {
  try {
    return window.localStorage.getItem(CHECKED_SECTION_KEY) === "true";
  } catch {
    return false;
  }
}

function readDraftsSectionPref() {
  try {
    return window.localStorage.getItem(DRAFTS_SECTION_KEY) === "true";
  } catch {
    return false;
  }
}

function ListPage({
  currentUser,
  itemForm,
  setItemForm,
  handleCreateItem,
  onAddFromUrl,
  listItemsData,
  toggleItemChecked,
  setItemCategory,
  handleCheckAllPrices,
  clearCheckedItems,
  isCreatingItem,
  isCheckingAllPrices,
  isClearingChecked,
  togglingItemId,
  categoryItemId,
}) {
  const [searchQuery, setSearchQuery] = useState("");
  const [searchResults, setSearchResults] = useState([]);
  const [searchNotice, setSearchNotice] = useState("");
  const [searchBlockedUntil, setSearchBlockedUntil] = useState(readSearchBlockedUntil);
  const [, setSearchRetryTick] = useState(0);
  const [isSearching, setIsSearching] = useState(false);
  const [isEnriching, setIsEnriching] = useState(false);
  const [addingUrl, setAddingUrl] = useState(null);
  const [showChecked, setShowChecked] = useState(readCheckedSectionPref);
  const [showDrafts, setShowDrafts] = useState(readDraftsSectionPref);
  const [categoryFilter, setCategoryFilter] = useState("");
  const [openCategoryItemId, setOpenCategoryItemId] = useState(null);

  const inputValue = itemForm.name.trim();
  const isUrl = looksLikeUrl(inputValue);
  const canSearch = inputValue.length >= 3 && !isUrl;
  const showSearch = canSearch;
  const searchRetryRemaining = searchRetrySeconds(searchBlockedUntil);
  const displaySearchNotice = searchBlockedNotice(searchBlockedUntil, searchNotice);

  useEffect(() => {
    if (searchRetryRemaining <= 0) {
      return undefined;
    }

    const timer = window.setInterval(() => {
      if (Date.now() >= searchBlockedUntil) {
        writeSearchBlockedUntil(0);
        setSearchBlockedUntil(0);
        setSearchNotice("");
      }
      setSearchRetryTick((tick) => tick + 1);
    }, 1000);

    return () => window.clearInterval(timer);
  }, [searchBlockedUntil, searchRetryRemaining]);

  const runStoreSearch = async (query, { manual = false } = {}) => {
    const cleaned = String(query || "").trim();
    if (cleaned.length < 3 || looksLikeUrl(cleaned)) {
      return;
    }

    if (!manual && searchRetrySeconds(searchBlockedUntil) > 0) {
      return;
    }

    if (manual) {
      clearSearchBlockedUntil();
      setSearchBlockedUntil(0);
    }

    setSearchQuery(cleaned);
    setIsSearching(true);
    setIsEnriching(false);
    setSearchResults([]);
    setSearchNotice("");

    try {
      const data = await searchProductListings(cleaned);
      const blockedUntil = applySearchRetryFromResponse(data);
      setSearchBlockedUntil(blockedUntil);

      const quickResults = data.results || [];
      setSearchResults(quickResults);
      setSearchNotice(data.notice || "");
      setIsSearching(false);

      if (!quickResults.length) {
        return;
      }

      setIsEnriching(true);
      const enriched = await enrichSearchResults(quickResults);
      const enrichedResults = enriched.results || [];
      setSearchResults(
        enrichedResults.length > 0 ? enrichedResults : quickResults,
      );
    } catch (err) {
      setSearchResults([]);
      const retryAfter = Number(err?.data?.retry_after_seconds || 0);
      if (retryAfter > 0) {
        const until = Date.now() + retryAfter * 1000;
        writeSearchBlockedUntil(until);
        setSearchBlockedUntil(until);
      }
      setSearchNotice(
        err?.status === 429
          ? err.message
          : "Couldn't reach store lookup — paste a product link or add by name."
      );
    } finally {
      setIsSearching(false);
      setIsEnriching(false);
    }
  };

  useEffect(() => {
    if (!canSearch) {
      setSearchResults([]);
      setSearchNotice("");
      setSearchQuery("");
      setIsSearching(false);
      setIsEnriching(false);
      return undefined;
    }

    if (searchRetrySeconds(searchBlockedUntil) > 0) {
      setSearchResults([]);
      setIsSearching(false);
      setIsEnriching(false);
      return undefined;
    }

    let cancelled = false;
    const timer = window.setTimeout(() => {
      if (!cancelled) {
        runStoreSearch(inputValue);
      }
    }, 1000);

    return () => {
      cancelled = true;
      window.clearTimeout(timer);
    };
  }, [inputValue, canSearch, searchBlockedUntil]);

  const handlePickResult = async (url) => {
    setAddingUrl(url);
    try {
      await onAddFromUrl(url);
      setSearchResults([]);
      setSearchQuery("");
    } catch {
      // Parent shows error
    } finally {
      setAddingUrl(null);
    }
  };

  const addButtonLabel = isUrl
    ? isCreatingItem
      ? "…"
      : "Add link"
    : isCreatingItem
      ? "…"
      : "Add by name";

  const allItems = listItemsData?.items || [];
  const items = currentUser
    ? allItems.filter((item) => item.owner_id === currentUser.id)
    : allItems;
  const categories = collectCategories(items);
  const activeItems = items.filter((item) => !item.checked);
  const readyItems = activeItems.filter((item) => !isDraftItem(item));
  const draftItems = activeItems.filter((item) => isDraftItem(item));
  const unchecked = readyItems
    .filter((item) => matchesCategory(item, categoryFilter))
    .sort(sortByDeals);
  const checked = items.filter((item) => item.checked);
  const onSaleItems = readyItems.filter((item) => isOnSale(item));
  const needsSetupCount = readyItems.filter((item) => !isWatchReady(item)).length;
  const hasCheckableStores = readyItems.some((item) =>
    item.sources?.some((source) => source.url)
  );

  const toggleCheckedSection = () => {
    setShowChecked((open) => {
      const next = !open;
      try {
        window.localStorage.setItem(CHECKED_SECTION_KEY, String(next));
      } catch {
        // ignore storage errors
      }
      return next;
    });
  };

  const toggleDraftsSection = () => {
    setShowDrafts((open) => {
      const next = !open;
      try {
        window.localStorage.setItem(DRAFTS_SECTION_KEY, String(next));
      } catch {
        // ignore storage errors
      }
      return next;
    });
  };

  const renderCard = (item) => {
    const status = priceStatus(item);
    const bestPrice = bestItemPrice(item);
    const addedPrice = addedItemPrice(item);
    const watchStatus = watchPriceStatus(item);
    const watchBadge = watchPriceBadge(watchStatus);
    const watchReady = isWatchReady(item);
    const priceDelta = watchPriceDelta(item);
    const cardTitle = itemCardTitle(item);
    const cardHint = itemCardHint(item);
    const cardEyebrow = itemCardEyebrow(item);
    const cardSummary = itemSummary(item);
    const hasImage = Boolean(item.image_url);
    const isDraft = isDraftItem(item);
    const detailHref = watchReady ? `/list/${item.id}` : `/list/${item.id}?setup=watch`;

    return (
      <li
        key={item.id}
        className={`catalog-item${
          watchStatus === "lower" ? " catalog-item--watch-lower" : ""
        }${watchStatus === "higher" ? " catalog-item--watch-higher" : ""}${
          watchStatus === "same" ? " catalog-item--watch-same" : ""
        }${status === "below_target" ? " catalog-item--at-target-soft" : ""}${
          hasImage ? " catalog-item--has-image" : ""
        }${isDraft ? " catalog-item--draft" : ""}${
          openCategoryItemId === item.id ? " catalog-item--menu-open" : ""
        }`}
      >
        <div className="catalog-item__check">
          <input
            type="checkbox"
            checked={item.checked}
            disabled={togglingItemId === item.id}
            onChange={(e) => {
              e.stopPropagation();
              toggleItemChecked(item);
            }}
            aria-label={`Mark ${item.name} as ${item.checked ? "not bought" : "bought"}`}
          />
        </div>

        <div className="catalog-item__main">
          <Link to={detailHref} className="catalog-item__link">
            <ItemThumb
              name={cardTitle}
              imageUrl={item.image_url}
              checked={item.checked}
            />
            <div className="catalog-item__body">
              {cardEyebrow ? (
                <p className="catalog-item__eyebrow">{cardEyebrow}</p>
              ) : (
                <p className="catalog-item__eyebrow catalog-item__eyebrow--muted">
                  No store link
                </p>
              )}
              <div className="catalog-item__title-row">
                <h3
                  className={`catalog-item__title${
                    item.checked ? " catalog-item__title--checked" : ""
                  }`}
                >
                  {cardTitle}
                </h3>
                {status === "below_target" && (
                  <span className="catalog-item__badge catalog-item__badge--good-soft">
                    At your price
                  </span>
                )}
                {status === "above_target" && (
                  <span className="catalog-item__badge catalog-item__badge--high">
                    Above target
                  </span>
                )}
                {!watchReady && !isDraft && (
                  <span className="catalog-item__badge catalog-item__badge--setup">
                    Needs setup
                  </span>
                )}
              </div>
              {cardHint && (
                <p className="catalog-item__hint">{cardHint}</p>
              )}
              {cardSummary && (
                <p className="catalog-item__summary">{cardSummary}</p>
              )}
            </div>
            {bestPrice != null ? (
              <div
                className="catalog-item__price-col"
                aria-label={
                  watchBadge
                    ? `${formatPrice(bestPrice)}, ${watchBadge.label}`
                    : `Price ${formatPrice(bestPrice)}`
                }
              >
                <span className="catalog-item__price">{formatPrice(bestPrice)}</span>
                {watchBadge && (
                  <span
                    className={`catalog-item__watch catalog-item__watch--${watchStatus}`}
                  >
                    {watchStatus === "lower" && "↓ "}
                    {watchStatus === "higher" && "↑ "}
                    {watchStatus === "same" && "— "}
                    {watchBadge.short}
                    {formatPriceDelta(priceDelta) && (
                      <span className="catalog-item__watch-delta">
                        {" "}
                        {formatPriceDelta(priceDelta)}
                      </span>
                    )}
                  </span>
                )}
                {addedPrice != null &&
                  watchStatus &&
                  watchStatus !== "same" && (
                    <span className="catalog-item__was-price">
                      was {formatPrice(addedPrice)}
                    </span>
                  )}
              </div>
            ) : (
              <div className="catalog-item__price-col catalog-item__price-col--empty">
                <span className="catalog-item__no-price">No price</span>
              </div>
            )}
            <span className="catalog-item__chevron" aria-hidden="true">
              ›
            </span>
          </Link>
          <div className="catalog-item__category-bar">
            <CategoryAssignMenu
              item={item}
              categories={categories}
              onAssign={setItemCategory}
              isSaving={categoryItemId === item.id}
              isOpen={openCategoryItemId === item.id}
              onOpenChange={(open) =>
                setOpenCategoryItemId(open ? item.id : null)
              }
            />
          </div>
        </div>
      </li>
    );
  };

  return (
    <div>
      <div className="list-page-header">
        <div className="list-page-header__row">
          <div>
            <h1 className="page-title">My List</h1>
            <p className="page-subtitle">Things you&apos;re eyeing</p>
          </div>
          {hasCheckableStores && (
            <button
              type="button"
              className="btn btn--secondary btn--sm"
              onClick={handleCheckAllPrices}
              disabled={isCheckingAllPrices}
            >
              {isCheckingAllPrices ? "Checking…" : "Check all prices"}
            </button>
          )}
        </div>
      </div>

      {onSaleItems.length > 0 && (
        <div className="alert alert--success list-alert">
          {onSaleItems.length === 1 ? (
            <>
              <strong>{onSaleItems[0].name}</strong> is below retail
              {bestItemPrice(onSaleItems[0]) != null &&
                ` (${formatPrice(bestItemPrice(onSaleItems[0]))})`}
              !
            </>
          ) : (
            <>
              <strong>{onSaleItems.length} items</strong> are below retail —{" "}
              {onSaleItems.map((item) => item.name).join(", ")}
            </>
          )}
        </div>
      )}

      <form className="card quick-add" onSubmit={handleCreateItem}>
        <label className="form-label" htmlFor="quick-add-name">
          Find or add something
        </label>
        <p className="page-subtitle quick-add__hint">
          Store options appear as you type, or tap Find stores. You can also
          paste a product link or add by name only.
        </p>
        <div className="quick-add__row">
          <input
            id="quick-add-name"
            type="text"
            className="form-input"
            placeholder="e.g. Smeg kettle or https://…"
            value={itemForm.name}
            onChange={(e) => setItemForm({ ...itemForm, name: e.target.value })}
            onKeyDown={(e) => {
              if (e.key === "Enter" && canSearch) {
                e.preventDefault();
                runStoreSearch(inputValue);
              }
            }}
            autoComplete="off"
          />
        </div>
        <div className="quick-add__actions">
          {canSearch && (
            <button
              type="button"
              className="btn btn--secondary"
              onClick={() => runStoreSearch(inputValue, { manual: true })}
              disabled={
                isSearching ||
                isEnriching ||
                !inputValue
              }
            >
              {isSearching || isEnriching ? "Searching…" : "Find stores"}
            </button>
          )}
          <button
            type="submit"
            className="btn btn--primary"
            disabled={isCreatingItem || !inputValue}
          >
            {addButtonLabel}
          </button>
        </div>

        {showSearch && (
          <div className="product-search" aria-live="polite">
            <div className="product-search__heading">
              {isSearching
                ? "Searching stores…"
                : isEnriching
                  ? "Loading photos and prices…"
                  : "Pick a place to buy"}
            </div>
            {!isSearching && searchResults.length === 0 && (
              <p className="product-search__empty">
                {displaySearchNotice ||
                  "No matches yet — try different words or paste a link directly."}
              </p>
            )}
            {searchResults.length > 0 && (
              <ul className="product-search__list">
                {searchResults.map((result) => {
                  const hostname = formatHostname(result.url);
                  const priceLabel = formatPrice(result.price);
                  const label = result.display_title || result.title;
                  const showNoPhoto = !result.image_url && !isEnriching;
                  const showNoPrice = result.price == null && !isEnriching;

                  return (
                  <li key={result.url}>
                    <button
                      type="button"
                      className="product-search__item"
                      onClick={() => handlePickResult(result.url)}
                      disabled={Boolean(addingUrl) || isCreatingItem}
                    >
                      <div className="product-search__thumb-wrap">
                        <ItemThumb
                          name={label}
                          imageUrl={result.image_url}
                          size="md"
                        />
                        {showNoPhoto && (
                          <span className="product-search__hint product-search__hint--thumb">
                            No photo
                          </span>
                        )}
                      </div>
                      <div className="product-search__body">
                        <span className="product-search__retailer">
                          {result.retailer}
                        </span>
                        <span className="product-search__title">{label}</span>
                        <span className="product-search__meta">
                          {priceLabel ? (
                            <span className="product-search__price">{priceLabel}</span>
                          ) : showNoPrice ? (
                            <span className="product-search__hint">Price not listed</span>
                          ) : null}
                          {hostname && (
                            <span className="product-search__host">{hostname}</span>
                          )}
                        </span>
                      </div>
                      <span className="product-search__action">
                        {addingUrl === result.url ? "Adding…" : "Add this one"}
                      </span>
                    </button>
                  </li>
                  );
                })}
              </ul>
            )}
          </div>
        )}
      </form>

      {items.length === 0 ? (
        <div className="empty-state">
          Nothing here yet — add your first item above.
        </div>
      ) : (
        <>
          {needsSetupCount > 0 && (
            <div className="alert alert--info list-alert">
              <strong>{needsSetupCount} item{needsSetupCount === 1 ? "" : "s"} need setup</strong>{" "}
              — alerts only work after adding a baseline price and checking a
              current price once.
            </div>
          )}
          {categories.length > 0 && (
            <div className="category-filters" role="group" aria-label="Filter by category">
              <button
                type="button"
                className={`category-chip${categoryFilter === "" ? " category-chip--active" : ""}`}
                onClick={() => setCategoryFilter("")}
              >
                All
              </button>
              {categories.map((category) => {
                const key = categoryKey(category);
                return (
                  <button
                    key={key}
                    type="button"
                    className={`category-chip${
                      categoryFilter === key ? " category-chip--active" : ""
                    }`}
                    onClick={() => setCategoryFilter(key)}
                  >
                    {category}
                  </button>
                );
              })}
            </div>
          )}
          {unchecked.length === 0 && categoryFilter && readyItems.length > 0 ? (
            <div className="empty-state empty-state--inline">
              No items in this category — try another filter or clear it.
            </div>
          ) : null}
          {unchecked.length > 0 && (
            <section className="catalog-section">
              <h2 className="list-section-title">
                To buy
                <span className="list-section-count">{unchecked.length}</span>
              </h2>
              <ul className="catalog-grid">{unchecked.map(renderCard)}</ul>
            </section>
          )}
          {draftItems.length > 0 && (
            <section className="catalog-section catalog-section--drafts">
              <div className="list-section-header">
                <button
                  type="button"
                  className="list-section-toggle"
                  onClick={toggleDraftsSection}
                  aria-expanded={showDrafts}
                  aria-controls="draft-items-list"
                >
                  <span className="list-section-toggle__label">
                    Drafts
                    <span className="list-section-count">{draftItems.length}</span>
                  </span>
                  <span className="list-section-toggle__chevron" aria-hidden="true">
                    {showDrafts ? "▾" : "▸"}
                  </span>
                </button>
              </div>
              {!showDrafts && (
                <p className="catalog-section__hint">
                  Incomplete adds from store links — expand to finish or delete.
                </p>
              )}
              {showDrafts && (
                <ul id="draft-items-list" className="catalog-grid">
                  {draftItems.map(renderCard)}
                </ul>
              )}
            </section>
          )}
          {checked.length > 0 && (
            <section className="catalog-section catalog-section--checked">
              <div className="list-section-header">
                <button
                  type="button"
                  className="list-section-toggle"
                  onClick={toggleCheckedSection}
                  aria-expanded={showChecked}
                  aria-controls="checked-items-list"
                >
                  <span className="list-section-toggle__label">
                    Checked off
                    <span className="list-section-count">{checked.length}</span>
                  </span>
                  <span className="list-section-toggle__chevron" aria-hidden="true">
                    {showChecked ? "▾" : "▸"}
                  </span>
                </button>
                {showChecked && (
                  <button
                    type="button"
                    className="btn btn--ghost btn--sm"
                    onClick={() => clearCheckedItems(checked.length)}
                    disabled={isClearingChecked}
                  >
                    {isClearingChecked ? "Clearing…" : "Clear bought items"}
                  </button>
                )}
              </div>
              {showChecked && (
                <ul id="checked-items-list" className="catalog-grid">
                  {checked.map(renderCard)}
                </ul>
              )}
            </section>
          )}
        </>
      )}
    </div>
  );
}

export default ListPage;
