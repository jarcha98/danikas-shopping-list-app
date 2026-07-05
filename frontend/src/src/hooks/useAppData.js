import { useState } from "react";
import {
  createNote,
  deleteNoteById,
  getNotes,
  updateNoteById,
} from "../api/notes";
import { deleteUserById, getUsers } from "../api/users";

export default function useAppData() {
  const [usersData, setUsersData] = useState(null);
  const [notesData, setNotesData] = useState(null);

  const [loadingProtectedData, setLoadingProtectedData] = useState(false);

  const [isCreatingNote, setIsCreatingNote] = useState(false);
  const [isUpdatingNote, setIsUpdatingNote] = useState(false);
  const [deletingUserId, setDeletingUserId] = useState(null);
  const [deletingNoteId, setDeletingNoteId] = useState(null);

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

  const loadNotes = async () => {
    try {
      const data = await getNotes();
      setNotesData(data);
      return data;
    } catch {
      setNotesData(null);
      return null;
    }
  };

  const loadAll = async () => {
    setLoadingProtectedData(true);
    await loadUsers();
    await loadNotes();
    setLoadingProtectedData(false);
  };

  const createNoteHandler = async (noteForm, setMessage, setError) => {
    setIsCreatingNote(true);
    try {
      const result = await createNote(noteForm);
      setNotesData({
        notes: result.notes,
        count: result.count,
      });
      setMessage(result.message || "Note created");
    } catch (err) {
      setError(err.message);
    } finally {
      setIsCreatingNote(false);
    }
  };

  const updateNoteHandler = async (id, noteForm, setMessage, setError) => {
    setIsUpdatingNote(true);
    try {
      const result = await updateNoteById(id, noteForm);
      setNotesData({
        notes: result.notes,
        count: result.count,
      });
      setMessage(result.message || "Note updated");
    } catch (err) {
      setError(err.message);
    } finally {
      setIsUpdatingNote(false);
    }
  };

  const deleteNoteHandler = async (id, setMessage, setError) => {
    setDeletingNoteId(id);
    try {
      const result = await deleteNoteById(id);
      setNotesData({
        notes: result.notes,
        count: result.count,
      });
      setMessage(result.message || "Note deleted");
    } catch (err) {
      setError(err.message);
    } finally {
      setDeletingNoteId(null);
    }
  };

  const deleteUserHandler = async (id, setMessage, setError) => {
    setDeletingUserId(id);
    try {
      const result = await deleteUserById(id);
      setUsersData(result);
      setMessage(result.message || "User deleted");
    } catch (err) {
      setError(err.message);
    } finally {
      setDeletingUserId(null);
    }
  };

  return {
    usersData,
    notesData,
    loadingProtectedData,
    isCreatingNote,
    isUpdatingNote,
    deletingUserId,
    deletingNoteId,
    loadAll,
    createNoteHandler,
    updateNoteHandler,
    deleteNoteHandler,
    deleteUserHandler,
  };
}