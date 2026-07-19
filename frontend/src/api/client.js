// Empty base = same-origin (/api → backend via setupProxy.js in dev).
const API_BASE =
  process.env.REACT_APP_API_BASE_URL !== undefined
    ? process.env.REACT_APP_API_BASE_URL
    : "";
const API_VERSION = "/api/v1";
const REQUEST_TIMEOUT_MS = 10000;

const SKIP_REFRESH_PATHS = new Set(["/me-cookie", "/refresh"]);

let onUnauthorized = null;
let refreshPromise = null;
let authGraceUntil = 0;

/** Ignore 401 → session-expired during fresh login (cookies may lag one tick). */
export function beginAuthGracePeriod(ms = 5000) {
  authGraceUntil = Date.now() + ms;
}

export function registerUnauthorizedHandler(handler) {
  onUnauthorized = handler;
}

export class ApiError extends Error {
  constructor(message, status, data = null) {
    super(message);
    this.name = "ApiError";
    this.status = status;
    this.data = data;
  }
}

function unwrapResponse(data) {
  if (data && typeof data === "object" && data.success === true) {
    return {
      ...(data.data || {}),
      ...(data.message ? { message: data.message } : {}),
    };
  }

  return data;
}

async function attemptRefresh() {
  if (!refreshPromise) {
    refreshPromise = fetch(`${API_BASE}${API_VERSION}/refresh`, {
      method: "POST",
      credentials: "include",
    }).finally(() => {
      refreshPromise = null;
    });
  }

  try {
    const response = await refreshPromise;
    if (!response.ok) {
      return false;
    }

    const data = await response.json();
    return data?.success === true;
  } catch {
    return false;
  }
}

export async function apiClient(path, options = {}, retried = false) {
  let response;
  const controller = new AbortController();
  const timeoutId = setTimeout(() => controller.abort(), REQUEST_TIMEOUT_MS);

  try {
    response = await fetch(`${API_BASE}${API_VERSION}${path}`, {
      credentials: "include",
      headers: {
        "Content-Type": "application/json",
        ...(options.headers || {}),
      },
      ...options,
      signal: controller.signal,
    });
  } catch (err) {
    if (err.name === "AbortError") {
      throw new ApiError(
        "Server is not responding — try restarting the backend (./restart-backend.sh)",
        0
      );
    }
    throw new ApiError(
      "Cannot reach the server — try restarting the backend (./restart-backend.sh)",
      0
    );
  } finally {
    clearTimeout(timeoutId);
  }

  let data = null;

  const contentType = response.headers.get("content-type") || "";
  if (contentType.includes("application/json")) {
    try {
      data = await response.json();
    } catch {
      data = null;
    }
  } else {
    try {
      data = await response.text();
    } catch {
      data = null;
    }
  }

  if (
    response.status === 401 &&
    !retried &&
    !SKIP_REFRESH_PATHS.has(path)
  ) {
    const refreshed = await attemptRefresh();
    if (refreshed) {
      return apiClient(path, options, true);
    }
  }

  if (
    response.status === 401 &&
    onUnauthorized &&
    path !== "/me-cookie" &&
    Date.now() > authGraceUntil
  ) {
    onUnauthorized({
      path,
      status: response.status,
      data,
    });
  }

  if (!response.ok) {
    const message =
      (data && typeof data === "object" && (data.detail || data.error)) ||
      (typeof data === "string" && data) ||
      `Request failed with status ${response.status}`;

    throw new ApiError(message, response.status, data);
  }

  return unwrapResponse(data);
}
