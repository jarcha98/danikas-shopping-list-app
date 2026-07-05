function DashboardPage({
  currentUser,
  loadingProtectedData,
  usersData,
  notesData,
  deleteUser,
  deletingUserId,
}) {
  const totalUsers = usersData?.count || 0;
  const totalNotes = notesData?.count || 0;
  const recentNotes = notesData?.notes?.slice(0, 5) || [];

  return (
    <div
      style={{
        background: "white",
        padding: "24px",
        borderRadius: "12px",
        boxShadow: "0 10px 30px rgba(0,0,0,0.08)",
      }}
    >
      <h2 style={{ marginTop: 0, marginBottom: "8px" }}>Dashboard</h2>

      <div style={{ color: "#666", marginBottom: "20px" }}>
        Welcome back{currentUser?.username ? `, ${currentUser.username}` : ""}.
      </div>

      <div
        style={{
          display: "grid",
          gridTemplateColumns: "1fr 1fr",
          gap: "12px",
          marginBottom: "24px",
        }}
      >
        <div
          style={{
            background: "#f8f9fa",
            padding: "16px",
            borderRadius: "10px",
            border: "1px solid #eee",
          }}
        >
          <div style={{ fontSize: "12px", color: "#666", marginBottom: "6px" }}>
            Total Users
          </div>
          <div style={{ fontSize: "24px", fontWeight: "bold" }}>
            {loadingProtectedData ? "..." : totalUsers}
          </div>
        </div>

        <div
          style={{
            background: "#f8f9fa",
            padding: "16px",
            borderRadius: "10px",
            border: "1px solid #eee",
          }}
        >
          <div style={{ fontSize: "12px", color: "#666", marginBottom: "6px" }}>
            {currentUser?.role === "admin" ? "All Notes" : "My Notes"}
          </div>
          <div style={{ fontSize: "24px", fontWeight: "bold" }}>
            {loadingProtectedData ? "..." : totalNotes}
          </div>
        </div>
      </div>

      {loadingProtectedData && (
        <div style={{ color: "#666", marginBottom: "20px" }}>
          Loading protected data...
        </div>
      )}

      {!loadingProtectedData && !usersData && !notesData && (
        <div style={{ color: "#666", marginBottom: "20px" }}>
          No dashboard data loaded yet.
        </div>
      )}

      {currentUser?.role === "admin" &&
        !loadingProtectedData &&
        usersData &&
        usersData.count > 0 && (
          <>
            <div style={{ marginBottom: "16px" }}>
              <strong>User List</strong>
            </div>

            <ul
              style={{
                listStyle: "none",
                padding: 0,
                margin: 0,
                marginBottom: "24px",
              }}
            >
              {usersData.users.map((user) => (
                <li
                  key={user.id}
                  style={{
                    padding: "10px 12px",
                    marginBottom: "8px",
                    background: "#f0f0f0",
                    borderRadius: "6px",
                    display: "flex",
                    justifyContent: "space-between",
                    alignItems: "center",
                  }}
                >
                  <div style={{ textAlign: "left" }}>
                    <div>{user.username}</div>
                    <div style={{ fontSize: "12px", color: "#666" }}>
                      ID: {user.id}
                    </div>
                  </div>

                  <button
                    onClick={() => deleteUser(user.id)}
                    disabled={deletingUserId === user.id}
                    style={{
                      background: "red",
                      color: "white",
                      border: "none",
                      borderRadius: "4px",
                      padding: "5px 8px",
                      cursor:
                        deletingUserId === user.id ? "not-allowed" : "pointer",
                      opacity: deletingUserId === user.id ? 0.7 : 1,
                    }}
                  >
                    {deletingUserId === user.id ? "..." : "X"}
                  </button>
                </li>
              ))}
            </ul>
          </>
        )}

      {!loadingProtectedData && (
        <>
          <div style={{ marginBottom: "16px" }}>
            <strong>Recent Notes</strong>
          </div>

          {recentNotes.length === 0 ? (
            <div
              style={{
                color: "#666",
                background: "#f8f9fa",
                border: "1px solid #eee",
                borderRadius: "10px",
                padding: "16px",
              }}
            >
              {currentUser?.role === "admin"
                ? "No notes have been created yet."
                : "You have no notes yet. Create your first one from the Notes page."}
            </div>
          ) : (
            <ul style={{ listStyle: "none", padding: 0, margin: 0 }}>
              {recentNotes.map((note) => (
                <li
                  key={note.id}
                  style={{
                    padding: "12px",
                    marginBottom: "10px",
                    background: "#f8f9fa",
                    borderRadius: "10px",
                    border: "1px solid #eee",
                  }}
                >
                  <div style={{ fontWeight: "bold", marginBottom: "6px" }}>
                    {note.title}
                  </div>

                  <div style={{ color: "#444", marginBottom: "8px" }}>
                    {note.content}
                  </div>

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

                  {currentUser?.role === "admin" && note.owner_username && (
                    <div style={{ fontSize: "12px", color: "#888" }}>
                      Owner: {note.owner_username}
                    </div>
                  )}
                </li>
              ))}
            </ul>
          )}
        </>
      )}
    </div>
  );
}

export default DashboardPage;