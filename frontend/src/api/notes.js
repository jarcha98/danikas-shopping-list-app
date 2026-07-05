import { apiClient } from "./client";

export async function getNotes() {
  return apiClient("/notes-cookie");
}

export async function createNote(noteData) {
  return apiClient("/notes-cookie", {
    method: "POST",
    body: JSON.stringify(noteData),
  });
}

export async function updateNoteById(noteId, noteData) {
  return apiClient(`/notes-cookie/${noteId}`, {
    method: "PUT",
    body: JSON.stringify(noteData),
  });
}

export async function deleteNoteById(noteId) {
  return apiClient(`/notes-cookie/${noteId}`, {
    method: "DELETE",
  });
}