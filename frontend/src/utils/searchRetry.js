const SEARCH_BLOCKED_KEY = "wishlist-search-blocked-until";

export function readSearchBlockedUntil() {
  try {
    const raw = window.sessionStorage.getItem(SEARCH_BLOCKED_KEY);
    const value = raw ? Number(raw) : 0;
    return Number.isFinite(value) ? value : 0;
  } catch {
    return 0;
  }
}

export function writeSearchBlockedUntil(untilMs) {
  try {
    if (untilMs > Date.now()) {
      window.sessionStorage.setItem(SEARCH_BLOCKED_KEY, String(untilMs));
      return;
    }
    window.sessionStorage.removeItem(SEARCH_BLOCKED_KEY);
  } catch {
    // ignore storage errors
  }
}

export function clearSearchBlockedUntil() {
  writeSearchBlockedUntil(0);
}

export function searchRetrySeconds(blockedUntilMs) {
  if (!blockedUntilMs || blockedUntilMs <= Date.now()) {
    return 0;
  }
  return Math.max(1, Math.ceil((blockedUntilMs - Date.now()) / 1000));
}

export function formatSearchRetryCountdown(totalSeconds) {
  if (totalSeconds <= 0) return "";
  const minutes = Math.floor(totalSeconds / 60);
  const seconds = totalSeconds % 60;
  if (minutes > 0) {
    return `${minutes}:${String(seconds).padStart(2, "0")}`;
  }
  return `${seconds}s`;
}

export function applySearchRetryFromResponse(data) {
  const retryAfter = Number(data?.retry_after_seconds || 0);
  const status = String(data?.status || "");
  if (
    retryAfter > 0 &&
    (status === "rate_limited" || status === "throttled")
  ) {
    const until = Date.now() + retryAfter * 1000;
    writeSearchBlockedUntil(until);
    return until;
  }
  if (status === "ok" && (data?.results || []).length > 0) {
    clearSearchBlockedUntil();
  }
  if (status === "empty" || status === "ok") {
    clearSearchBlockedUntil();
  }
  return readSearchBlockedUntil();
}

export function searchBlockedNotice(blockedUntilMs, fallbackNotice = "") {
  const retrySeconds = searchRetrySeconds(blockedUntilMs);
  if (retrySeconds <= 0) {
    return fallbackNotice;
  }

  const countdown = formatSearchRetryCountdown(retrySeconds);
  if (fallbackNotice.includes("too quickly")) {
    return `Searching too quickly — try again in ${countdown}. Paste a product link or use Add by name meanwhile.`;
  }

  return `Store lookup paused — try again in ${countdown}. Paste a product link or use Add by name meanwhile.`;
}
