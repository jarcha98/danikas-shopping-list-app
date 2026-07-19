export function countDealItems(items = []) {
  return items.filter(
    (item) =>
      !item.checked &&
      (item.deal_status === "below_retail" || item.price_status === "below_retail")
  ).length;
}

/** @deprecated use countDealItems */
export function countAtTargetItems(items = []) {
  return countDealItems(items);
}

export function updateAppBadge(count) {
  if (typeof navigator === "undefined" || !navigator.setAppBadge) {
    return;
  }

  if (count > 0) {
    navigator.setAppBadge(count).catch(() => {});
    return;
  }

  if (navigator.clearAppBadge) {
    navigator.clearAppBadge().catch(() => {});
  }
}
