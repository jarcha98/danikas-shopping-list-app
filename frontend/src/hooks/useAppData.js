import { useState } from "react";
import {
  createListItem,
  createListItemFromUrl,
  createItemSource,
  deleteListItemById,
  clearCheckedItems,
  deleteItemSource,
  fetchItemImage,
  refreshItemFromSource,
  checkItemSourcePrice,
  checkAllPrices,
  getListItems,
  updateListItemById,
} from "../api/listItems";
import { deleteUserById, getUsers } from "../api/users";

export default function useAppData() {
  const [usersData, setUsersData] = useState(null);
  const [listItemsData, setListItemsData] = useState(null);

  const [loadingProtectedData, setLoadingProtectedData] = useState(false);

  const [isCreatingItem, setIsCreatingItem] = useState(false);
  const [isUpdatingItem, setIsUpdatingItem] = useState(false);
  const [togglingItemId, setTogglingItemId] = useState(null);
  const [categoryItemId, setCategoryItemId] = useState(null);
  const [deletingUserId, setDeletingUserId] = useState(null);
  const [deletingItemId, setDeletingItemId] = useState(null);
  const [isCreatingSource, setIsCreatingSource] = useState(false);
  const [isFetchingImage, setIsFetchingImage] = useState(false);
  const [isRefreshingFromSource, setIsRefreshingFromSource] = useState(false);
  const [checkingSourceId, setCheckingSourceId] = useState(null);
  const [isCheckingAllPrices, setIsCheckingAllPrices] = useState(false);
  const [isClearingChecked, setIsClearingChecked] = useState(false);
  const [deletingSourceId, setDeletingSourceId] = useState(null);

  const resetData = () => {
    setUsersData(null);
    setListItemsData(null);
  };

  const loadUsers = async () => {
    try {
      const data = await getUsers();
      setUsersData(data);
      return data;
    } catch {
      setUsersData(null);
      return null;
    }
  };

  const loadListItems = async () => {
    try {
      const data = await getListItems();
      setListItemsData(data);
      return data;
    } catch {
      setListItemsData(null);
      return null;
    }
  };

  const loadAll = async () => {
    setLoadingProtectedData(true);
    await loadUsers();
    await loadListItems();
    setLoadingProtectedData(false);
  };

  const parseTargetPrice = (value) => {
    if (value === "" || value === null || value === undefined) {
      return null;
    }
    const parsed = Number(value);
    return Number.isNaN(parsed) ? null : parsed;
  };

  const parseSourcePrice = (value) => parseTargetPrice(value);

  const looksLikeUrl = (value) => /^https?:\/\//i.test(String(value || "").trim());

  const buildItemPayload = (itemForm) => ({
    name: itemForm.name,
    checked: itemForm.checked,
    notes: itemForm.notes || "",
    target_price: parseTargetPrice(itemForm.target_price),
    image_url: itemForm.image_url || "",
    category: itemForm.category || "",
  });

  const createItemFromUrlHandler = async (url, setMessage, setError) => {
    setIsCreatingItem(true);
    try {
      const result = await createListItemFromUrl(url);
      setListItemsData({
        items: result.items,
        count: result.count,
        at_target_count: result.at_target_count,
        below_retail_count: result.below_retail_count,
      });
      setMessage(result.message || "Added from link");
      return result;
    } catch (err) {
      setError(err.message);
      throw err;
    } finally {
      setIsCreatingItem(false);
    }
  };

  const createItemHandler = async (itemForm, setMessage, setError) => {
    setIsCreatingItem(true);
    try {
      const input = itemForm.name.trim();
      const result = looksLikeUrl(input)
        ? await createListItemFromUrl(input)
        : await createListItem({
            name: input,
            notes: itemForm.notes || "",
            target_price: parseTargetPrice(itemForm.target_price),
          });
      setListItemsData({
        items: result.items,
        count: result.count,
        at_target_count: result.at_target_count,
        below_retail_count: result.below_retail_count,
      });
      setMessage(
        result.message || (looksLikeUrl(input) ? "Added from link" : "Item added")
      );
      return result;
    } catch (err) {
      setError(err.message);
      throw err;
    } finally {
      setIsCreatingItem(false);
    }
  };

  const updateItemHandler = async (id, itemForm, setMessage, setError) => {
    setIsUpdatingItem(true);
    try {
      const result = await updateListItemById(id, buildItemPayload(itemForm));
      setListItemsData({
        items: result.items,
        count: result.count,
      });
      setMessage(result.message || "Item updated");
      return result;
    } catch (err) {
      setError(err.message);
      throw err;
    } finally {
      setIsUpdatingItem(false);
    }
  };

  const toggleItemHandler = async (item, setMessage, setError) => {
    setTogglingItemId(item.id);
    try {
      const result = await updateListItemById(item.id, {
        name: item.name,
        checked: !item.checked,
        notes: item.notes || "",
        target_price: item.target_price ?? null,
        image_url: item.image_url || "",
        category: item.category || "",
      });
      setListItemsData({
        items: result.items,
        count: result.count,
      });
      return result;
    } catch (err) {
      setError(err.message);
      throw err;
    } finally {
      setTogglingItemId(null);
    }
  };

  const setItemCategoryHandler = async (item, category, setMessage, setError) => {
    setCategoryItemId(item.id);
    try {
      const result = await updateListItemById(item.id, {
        name: item.name,
        checked: item.checked,
        notes: item.notes || "",
        target_price: item.target_price ?? null,
        image_url: item.image_url || "",
        category: category || "",
      });
      setListItemsData({
        items: result.items,
        count: result.count,
        at_target_count: result.at_target_count,
        below_retail_count: result.below_retail_count,
      });
      return result;
    } catch (err) {
      setError(err.message);
      throw err;
    } finally {
      setCategoryItemId(null);
    }
  };

  const deleteItemHandler = async (id, setMessage, setError) => {
    setDeletingItemId(id);
    try {
      const result = await deleteListItemById(id);
      setListItemsData({
        items: result.items,
        count: result.count,
      });
      setMessage(result.message || "Item deleted");
      return result;
    } catch (err) {
      if (err?.status === 404) {
        // If the item was already removed (other tab/session), treat as deleted.
        await loadListItems();
        setMessage("Item already removed");
        return { items: listItemsData?.items || [], count: listItemsData?.count || 0 };
      }
      setError(err.message);
      throw err;
    } finally {
      setDeletingItemId(null);
    }
  };

  const deleteUserHandler = async (id, setMessage, setError) => {
    setDeletingUserId(id);
    try {
      const result = await deleteUserById(id);
      setUsersData(result);
      setMessage(result.message || "User deleted");
      return result;
    } catch (err) {
      setError(err.message);
      throw err;
    } finally {
      setDeletingUserId(null);
    }
  };

  const createSourceHandler = async (itemId, sourceForm, setMessage, setError) => {
    setIsCreatingSource(true);
    try {
      const result = await createItemSource(itemId, {
        retailer: sourceForm.retailer,
        url: sourceForm.url,
        price_seen: parseSourcePrice(sourceForm.price_seen),
      });
      setListItemsData({
        items: result.items,
        count: result.count,
      });
      setMessage(result.message || "Store link added");
      return result;
    } catch (err) {
      setError(err.message);
      throw err;
    } finally {
      setIsCreatingSource(false);
    }
  };

  const deleteSourceHandler = async (itemId, sourceId, setMessage, setError) => {
    setDeletingSourceId(sourceId);
    try {
      const result = await deleteItemSource(itemId, sourceId);
      setListItemsData({
        items: result.items,
        count: result.count,
      });
      setMessage(result.message || "Store link removed");
      return result;
    } catch (err) {
      setError(err.message);
      throw err;
    } finally {
      setDeletingSourceId(null);
    }
  };

  const fetchImageHandler = async (itemId, setMessage, setError, url = null) => {
    setIsFetchingImage(true);
    try {
      const result = await fetchItemImage(itemId, url);
      setListItemsData({
        items: result.items,
        count: result.count,
      });
      setMessage(result.message || "Image updated");
      return result;
    } catch (err) {
      setError(err.message);
      throw err;
    } finally {
      setIsFetchingImage(false);
    }
  };

  const refreshFromSourceHandler = async (itemId, setMessage, setError) => {
    setIsRefreshingFromSource(true);
    try {
      const result = await refreshItemFromSource(itemId);
      setListItemsData({
        items: result.items,
        count: result.count,
        at_target_count: result.at_target_count,
        below_retail_count: result.below_retail_count,
      });
      setMessage(result.message || "Updated from store link");
      return result;
    } catch (err) {
      setError(err.message);
      throw err;
    } finally {
      setIsRefreshingFromSource(false);
    }
  };

  const checkPriceHandler = async (itemId, sourceId, setMessage, setError) => {
    setCheckingSourceId(sourceId);
    try {
      const result = await checkItemSourcePrice(itemId, sourceId);
      setListItemsData({
        items: result.items,
        count: result.count,
      });
      setMessage(result.message || "Price checked");
      return result;
    } catch (err) {
      setError(err.message);
      throw err;
    } finally {
      setCheckingSourceId(null);
    }
  };

  const checkAllPricesHandler = async (setMessage, setError) => {
    setIsCheckingAllPrices(true);
    try {
      const result = await checkAllPrices();
      setListItemsData({
        items: result.items,
        count: result.count,
      });
      setMessage(result.message || "Prices checked");
      return result;
    } catch (err) {
      setError(err.message);
      throw err;
    } finally {
      setIsCheckingAllPrices(false);
    }
  };

  const clearCheckedItemsHandler = async (setMessage, setError) => {
    setIsClearingChecked(true);
    try {
      const result = await clearCheckedItems();
      setListItemsData({
        items: result.items,
        count: result.count,
        at_target_count: result.at_target_count,
        below_retail_count: result.below_retail_count,
      });
      setMessage(result.message || "Bought items cleared");
      return result;
    } catch (err) {
      setError(err.message);
      throw err;
    } finally {
      setIsClearingChecked(false);
    }
  };

  return {
    usersData,
    listItemsData,
    loadingProtectedData,
    isCreatingItem,
    isUpdatingItem,
    togglingItemId,
    categoryItemId,
    deletingUserId,
    deletingItemId,
    isCreatingSource,
    isFetchingImage,
    isRefreshingFromSource,
    checkingSourceId,
    isCheckingAllPrices,
    isClearingChecked,
    deletingSourceId,
    resetData,
    loadAll,
    createItemHandler,
    createItemFromUrlHandler,
    updateItemHandler,
    toggleItemHandler,
    setItemCategoryHandler,
    deleteItemHandler,
    createSourceHandler,
    deleteSourceHandler,
    fetchImageHandler,
    refreshFromSourceHandler,
    checkPriceHandler,
    checkAllPricesHandler,
    clearCheckedItemsHandler,
    deleteUserHandler,
  };
}
