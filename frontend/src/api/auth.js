import { apiClient } from "./client";

export function signupUser(payload) {
  return apiClient("/signup", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function loginWithCookie(payload) {
  return apiClient("/login-cookie", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function logoutWithCookie() {
  return apiClient("/logout-cookie", {
    method: "POST",
  });
}

export async function getCurrentUser() {
  try {
    const data = await apiClient("/me-cookie");
    return data?.user || null;
  } catch (err) {
    if (err.status === 401) {
      return null;
    }
    throw err;
  }
}