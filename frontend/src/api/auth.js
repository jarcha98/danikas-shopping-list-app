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

export function updateProfile(payload) {
  return apiClient("/profile-cookie", {
    method: "PUT",
    body: JSON.stringify(payload),
  });
}

export function changePassword(payload) {
  return apiClient("/change-password-cookie", {
    method: "POST",
    body: JSON.stringify(payload),
  });
}

export function verifyEmail(token) {
  return apiClient("/verify-email", {
    method: "POST",
    body: JSON.stringify({ token }),
  });
}

export function resendVerification(email) {
  return apiClient("/resend-verification", {
    method: "POST",
    body: JSON.stringify({ email }),
  });
}

export function forgotPassword(email) {
  return apiClient("/forgot-password", {
    method: "POST",
    body: JSON.stringify({ email }),
  });
}

export function resetPassword(token, newPassword) {
  return apiClient("/reset-password", {
    method: "POST",
    body: JSON.stringify({ token, new_password: newPassword }),
  });
}

export function getPasskeyRegisterOptions() {
  return apiClient("/passkey/register/options", { method: "POST" });
}

export function verifyPasskeyRegister(challengeKey, credential) {
  return apiClient("/passkey/register/verify", {
    method: "POST",
    body: JSON.stringify({ challenge_key: challengeKey, credential }),
  });
}

export function getPasskeyLoginOptions() {
  return apiClient("/passkey/login/options", { method: "POST" });
}

export function verifyPasskeyLogin(challengeKey, credential) {
  return apiClient("/passkey/login/verify", {
    method: "POST",
    body: JSON.stringify({ challenge_key: challengeKey, credential }),
  });
}
