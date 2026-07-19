import { apiClient } from "./client";

export function getUsers() {
  return apiClient("/users-cookie");
}

export function deleteUserById(userId) {
  return apiClient(`/users-cookie/${userId}`, {
    method: "DELETE",
  });
}

export function updateUserRole(userId, role) {
  return apiClient(`/users-cookie/${userId}/role`, {
    method: "PATCH",
    body: JSON.stringify({ role }),
  });
}