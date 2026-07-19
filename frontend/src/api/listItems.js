import { apiClient } from "./client";

export async function getListItems() {
  return apiClient("/list-items-cookie");
}

export async function createListItem(itemData) {
  return apiClient("/list-items-cookie", {
    method: "POST",
    body: JSON.stringify(itemData),
  });
}

export async function createListItemFromUrl(url) {
  return apiClient("/list-items-cookie/from-url", {
    method: "POST",
    body: JSON.stringify({ url }),
  });
}

export async function searchProductListings(query) {
  return apiClient("/list-items-cookie/search-products", {
    method: "POST",
    body: JSON.stringify({ query }),
  });
}

export async function enrichSearchResults(results) {
  return apiClient("/list-items-cookie/enrich-search-results", {
    method: "POST",
    body: JSON.stringify({ results }),
  });
}

export async function updateListItemById(itemId, itemData) {
  return apiClient(`/list-items-cookie/${itemId}`, {
    method: "PUT",
    body: JSON.stringify(itemData),
  });
}

export async function deleteListItemById(itemId) {
  return apiClient(`/list-items-cookie/${itemId}`, {
    method: "DELETE",
  });
}

export async function clearCheckedItems() {
  return apiClient("/list-items-cookie/clear-checked", {
    method: "POST",
  });
}

export async function createItemSource(itemId, sourceData) {
  return apiClient(`/list-items-cookie/${itemId}/sources-cookie`, {
    method: "POST",
    body: JSON.stringify(sourceData),
  });
}

export async function deleteItemSource(itemId, sourceId) {
  return apiClient(`/list-items-cookie/${itemId}/sources-cookie/${sourceId}`, {
    method: "DELETE",
  });
}

export async function fetchItemImage(itemId, url = null) {
  return apiClient(`/list-items-cookie/${itemId}/fetch-image-cookie`, {
    method: "POST",
    body: JSON.stringify(url ? { url } : {}),
  });
}

export async function refreshItemFromSource(itemId) {
  return apiClient(`/list-items-cookie/${itemId}/refresh-from-source-cookie`, {
    method: "POST",
  });
}

export async function checkItemSourcePrice(itemId, sourceId) {
  return apiClient(
    `/list-items-cookie/${itemId}/sources-cookie/${sourceId}/check-price-cookie`,
    { method: "POST" }
  );
}

export async function checkAllPrices() {
  return apiClient("/list-items-cookie/check-prices-cookie", {
    method: "POST",
  });
}
