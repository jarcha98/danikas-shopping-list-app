import { useEffect } from "react";
import { countDealItems, updateAppBadge } from "../utils/appBadge";

export default function useWishlistBadge(listItemsData) {
  const count =
    listItemsData?.below_retail_count ??
    countDealItems(listItemsData?.items || []);

  useEffect(() => {
    updateAppBadge(count);
  }, [count]);

  return count;
}
