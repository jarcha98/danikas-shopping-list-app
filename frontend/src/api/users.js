import { apiClient } from "./client";

export function getUsers() {
  return apiClient("/users-cookie");
}

export function deleteUserById(userId) {
  return apiClient(`/users-cookie/${userId}`, {
    method: "DELETE",
  });
}