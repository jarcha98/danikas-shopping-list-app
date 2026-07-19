export function normalizeCategory(value) {
  return String(value || "")
    .trim()
    .replace(/\s+/g, " ")
    .slice(0, 40);
}

export function categoryKey(value) {
  return normalizeCategory(value).toLowerCase();
}

export function collectCategories(items = []) {
  const seen = new Map();

  for (const item of items) {
    const label = normalizeCategory(item.category);
    if (!label) continue;

    const key = categoryKey(label);
    if (!seen.has(key)) {
      seen.set(key, label);
    }
  }

  return Array.from(seen.values()).sort((a, b) =>
    a.localeCompare(b, undefined, { sensitivity: "base" }),
  );
}

export function matchesCategory(item, filterKey) {
  if (!filterKey) return true;
  return categoryKey(item.category) === filterKey;
}
