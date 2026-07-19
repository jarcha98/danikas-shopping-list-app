export function itemsForUser(items, userId) {
  if (!userId) return items || [];
  return (items || []).filter((item) => item.owner_id === userId);
}

export function recentItems(items, limit = 5) {
  return [...(items || [])]
    .sort((a, b) => {
      const aTime = a.created_at ? new Date(a.created_at).getTime() : 0;
      const bTime = b.created_at ? new Date(b.created_at).getTime() : 0;
      return bTime - aTime;
    })
    .slice(0, limit);
}
