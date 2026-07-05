function NotesPage({
  currentUser,
  noteForm,
  setNoteForm,
  handleCreateNote,
  handleUpdateNote,
  notesData,
  deleteNote,
  isCreatingNote,
  editingNoteId,
  isUpdatingNote,
  startEditNote,
  cancelEditNote,
  deletingNoteId,
}) {
  const isEditing = editingNoteId !== null;

  return (
    <div
      style={{
        background: "white",
        padding: "24px",
        borderRadius: "12px",
        boxShadow: "0 10px 30px rgba(0,0,0,0.08)",
      }}
    >
      <h2 style={{ marginTop: 0 }}>
        {currentUser?.role === "admin" ? "All Notes" : "My Notes"}
      </h2>

      <form
        onSubmit={isEditing ? handleUpdateNote : handleCreateNote}
        style={{ marginBottom: "20px" }}
      >
        <div style={{ marginBottom: "12px" }}>
          <input
            type="text"
            placeholder="Note title"
            value={noteForm.title}
            onChange={(e) =>
              setNoteForm({ ...noteForm, title: e.target.value })
            }
            autoFocus
            style={{
              width: "100%",
              padding: "10px",
              borderRadius: "6px",
              border: "1px solid #ccc",
              boxSizing: "border-box",
            }}
          />
        </div>

        <div style={{ marginBottom: "12px" }}>
          <textarea
            placeholder="Note content"
            value={noteForm.content}
            onChange={(e) =>
              setNoteForm({ ...noteForm, content: e.target.value })
            }
            rows={4}
            style={{
              width: "100%",
              padding: "10px",
              borderRadius: "6px",
              border: "1px solid #ccc",
              boxSizing: "border-box",
              resize: "vertical",
            }}
          />
        </div>

        <div style={{ display: "flex", gap: "10px" }}>
          <button
            type="submit"
            disabled={isCreatingNote || isUpdatingNote}
            style={{
              padding: "10px 14px",
              borderRadius: "6px",
              border: "none",
              background: "#007bff",
              color: "white",
              cursor:
                isCreatingNote || isUpdatingNote ? "not-allowed" : "pointer",
              opacity: isCreatingNote || isUpdatingNote ? 0.7 : 1,
            }}
          >
            {isEditing
              ? isUpdatingNote
                ? "Updating..."
                : "Update Note"
              : isCreatingNote
              ? "Creating..."
              : "Create Note"}
          </button>

          {isEditing && (
            <button
              type="button"
              onClick={cancelEditNote}
              disabled={isUpdatingNote}
              style={{
                padding: "10px 14px",
                borderRadius: "6px",
                border: "none",
                background: "#6c757d",
                color: "white",
                cursor: isUpdatingNote ? "not-allowed" : "pointer",
                opacity: isUpdatingNote ? 0.7 : 1,
              }}
            >
              Cancel
            </button>
          )}
        </div>
      </form>

      {notesData && (
        <>
          <div style={{ marginBottom: "16px" }}>
            <strong>Total notes:</strong> {notesData.count}
          </div>

          {notesData.count === 0 ? (
            <div style={{ color: "#666" }}>
              No notes yet. Create your first one 👇
            </div>
          ) : (
            <ul style={{ listStyle: "none", padding: 0, margin: 0 }}>
              {notesData.notes.map((note) => {
                const canManageNote =
                  currentUser?.role === "admin" ||
                  currentUser?.id === note.owner_id;

                return (
                  <li
                    key={note.id}
                    style={{
                      padding: "12px",
                      marginBottom: "10px",
                      background:
                        editingNoteId === note.id ? "#fff3cd" : "#f0f0f0",
                      border:
                        editingNoteId === note.id
                          ? "2px solid #ffc107"
                          : "1px solid #eee",
                      borderRadius: "6px",
                      display: "flex",
                      justifyContent: "space-between",
                      alignItems: "flex-start",
                      gap: "12px",
                    }}
                  >
                    <div style={{ textAlign: "left", flex: 1 }}>
                      <div
                        style={{ fontWeight: "bold", marginBottom: "6px" }}
                      >
                        {note.title}
                      </div>

                      <div style={{ marginBottom: "6px" }}>{note.content}</div>

                      {note.created_at && (
                        <div
                          style={{
                            fontSize: "12px",
                            color: "#666",
                            marginBottom: "4px",
                          }}
                        >
                          Created:{" "}
                          {new Date(note.created_at).toLocaleString(undefined, {
                            dateStyle: "medium",
                            timeStyle: "short",
                          })}
                        </div>
                      )}

                      {currentUser?.role === "admin" && (
                        <div
                          style={{
                            fontSize: "12px",
                            color: "#999",
                            marginBottom: "4px",
                          }}
                        >
                          Owner: {note.owner_username || "unknown"}
                        </div>
                      )}

                      <div style={{ fontSize: "12px", color: "#666" }}>
                        Note ID: {note.id}
                      </div>
                    </div>

                    <div style={{ display: "flex", gap: "8px" }}>
                      {canManageNote && (
                        <button
                          onClick={() => startEditNote(note)}
                          disabled={
                            (editingNoteId !== null &&
                              editingNoteId !== note.id) ||
                            deletingNoteId === note.id
                          }
                          style={{
                            background: "#ffc107",
                            color: "#111",
                            border: "none",
                            borderRadius: "4px",
                            padding: "5px 8px",
                            cursor:
                              (editingNoteId !== null &&
                                editingNoteId !== note.id) ||
                              deletingNoteId === note.id
                                ? "not-allowed"
                                : "pointer",
                            opacity:
                              (editingNoteId !== null &&
                                editingNoteId !== note.id) ||
                              deletingNoteId === note.id
                                ? 0.6
                                : 1,
                          }}
                        >
                          Edit
                        </button>
                      )}

                      {canManageNote && (
                        <button
                          onClick={() => deleteNote(note.id)}
                          disabled={deletingNoteId === note.id}
                          style={{
                            background: "red",
                            color: "white",
                            border: "none",
                            borderRadius: "4px",
                            padding: "5px 8px",
                            cursor:
                              deletingNoteId === note.id
                                ? "not-allowed"
                                : "pointer",
                            opacity: deletingNoteId === note.id ? 0.7 : 1,
                          }}
                        >
                          {deletingNoteId === note.id ? "..." : "X"}
                        </button>
                      )}
                    </div>
                  </li>
                );
              })}
            </ul>
          )}
        </>
      )}
    </div>
  );
}

export default NotesPage;