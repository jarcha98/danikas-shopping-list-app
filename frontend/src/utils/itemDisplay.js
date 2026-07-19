export function formatPrice(value) {
  if (value == null || value === "") return null;
  return `$${Number(value).toFixed(2)}`;
}

const WEAK_TITLE_PATTERN = /^\d{3,6}[a-zA-Z]?$/;

export function isDraftItem(item) {
  if (item?.is_draft != null) return Boolean(item.is_draft);
  return isGenericProductTitle(item?.name, primaryRetailer(item));
}

export function isWeakItemTitle(name) {
  return isGenericProductTitle(name);
}

function isGenericProductTitle(name, retailer = null) {
  const trimmed = (name || "").trim();
  if (!trimmed || trimmed.length < 4) return true;
  if (WEAK_TITLE_PATTERN.test(trimmed)) return true;
  if (/^(product|item|untitled|new item)$/i.test(trimmed)) return true;
  if (retailer && trimmed.toLowerCase() === retailer.trim().toLowerCase()) {
    return true;
  }
  const suffixMatch = trimmed.match(/^(.+)\s+(product|item)$/i);
  if (suffixMatch && retailer) {
    if (suffixMatch[1].toLowerCase() === retailer.trim().toLowerCase()) {
      return true;
    }
  }
  return false;
}

export function primaryRetailer(item) {
  const retailers = (item.sources || [])
    .map((source) => source.retailer?.trim())
    .filter(Boolean);
  if (retailers.length === 0) return null;
  return retailers[0];
}

function retailerFromUrl(url) {
  try {
    const host = new URL(url).hostname.replace(/^www\./i, "");
    const label = host.split(".")[0].replace(/-/g, " ");
    return label
      .split(" ")
      .filter(Boolean)
      .map((word) => word.charAt(0).toUpperCase() + word.slice(1).toLowerCase())
      .join(" ");
  } catch {
    return null;
  }
}

/** Shop name for card eyebrow — always prefer an explicit retailer, else hostname. */
export function retailerLabel(item) {
  const named = primaryRetailer(item);
  if (named) return named;

  const sourceUrl = (item.sources || []).find((source) => source.url)?.url;
  if (sourceUrl) {
    return retailerFromUrl(sourceUrl);
  }
  return null;
}

export function itemCardTitle(item) {
  const name = (item.name || "").trim();
  if (!isWeakItemTitle(name)) return name;
  const retailer = primaryRetailer(item);
  if (retailer) return `${retailer} item`;
  return name || "Unnamed item";
}

export function itemCardHint(item) {
  if (isDraftItem(item)) {
    return "Draft — open to name this or delete";
  }
  const name = (item.name || "").trim();
  const retailer = primaryRetailer(item);
  if (isGenericProductTitle(name, retailer) && item.image_url) {
    return "Tap to give this a proper name";
  }
  if (!isWeakItemTitle(name)) return null;
  if (/^\d{3,6}[a-zA-Z]?$/.test(name)) {
    return `Ref ${name} — tap to rename`;
  }
  return "Tap to add a clearer name";
}

export function itemCardEyebrow(item) {
  return retailerLabel(item);
}

export function addedItemPrice(item) {
  if (item.added_price != null) return item.added_price;
  const seen = (item.sources || [])
    .map((source) => source.price_seen)
    .filter((price) => price != null);
  if (seen.length > 0) return seen[0];
  return item.retail_price ?? null;
}

export function watchPriceStatus(item) {
  if (item.watch_status) return item.watch_status;
  const added = addedItemPrice(item);
  const current = bestItemPrice(item);
  if (added == null || current == null) return null;
  if (Math.abs(current - added) < 0.01) return "same";
  return current < added ? "lower" : "higher";
}

export function isWatchReady(item) {
  if (item?.watch_ready != null) return Boolean(item.watch_ready);
  const hasStoreLink = (item.sources || []).some((source) => source.url);
  return hasStoreLink && addedItemPrice(item) != null && bestItemPrice(item) != null;
}

export function watchPriceDelta(item) {
  const added = addedItemPrice(item);
  const current = bestItemPrice(item);
  if (added == null || current == null) return null;
  return current - added;
}

export function watchPriceBadge(status) {
  switch (status) {
    case "lower":
      return { label: "Price drop", short: "Lower" };
    case "higher":
      return { label: "Price up", short: "Higher" };
    case "same":
      return { label: "Same as added", short: "Same" };
    default:
      return null;
  }
}

export function formatPriceDelta(delta) {
  if (delta == null || Math.abs(delta) < 0.01) return null;
  const sign = delta > 0 ? "+" : "−";
  return `${sign}${formatPrice(Math.abs(delta))}`;
}

export function itemInitial(name) {
  const trimmed = (name || "").trim();
  return trimmed ? trimmed.charAt(0).toUpperCase() : "?";
}

export function formatCheckedAt(isoString) {
  if (!isoString) return null;
  return new Date(isoString).toLocaleString(undefined, {
    dateStyle: "medium",
    timeStyle: "short",
  });
}

export function sourceDisplayPrice(source) {
  return source.last_price ?? source.price_seen ?? null;
}

export function bestItemPrice(item) {
  if (item.best_price != null) return item.best_price;
  const prices = (item.sources || [])
    .map(sourceDisplayPrice)
    .filter((p) => p != null);
  if (prices.length === 0) return null;
  return Math.min(...prices);
}

export function priceStatus(item) {
  if (item.price_status) return item.price_status;
  if (item.deal_status === "below_retail") return "below_retail";
  if (item.target_price == null) return null;
  const best = bestItemPrice(item);
  if (best == null) return null;
  return best <= item.target_price ? "below_target" : "above_target";
}

export function isOnSale(item) {
  return priceStatus(item) === "below_retail";
}

export function itemSummary(item) {
  const parts = [];
  const storeCount = item.sources?.length || 0;

  if (storeCount > 1) {
    parts.push(`${storeCount} stores`);
  }

  if (item.target_price != null) {
    parts.push(`Target ${formatPrice(item.target_price)}`);
  }

  if (parts.length > 0) {
    return parts.join(" · ");
  }

  if (item.notes) {
    const short = item.notes.trim();
    return short.length > 72 ? `${short.slice(0, 72)}…` : short;
  }

  return null;
}
