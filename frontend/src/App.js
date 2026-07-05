import { useEffect, useState } from "react";
import {
  BrowserRouter,
  Navigate,
  Route,
  Routes,
  useLocation,
  useNavigate,
} from "react-router-dom";

import { signupUser, getCurrentUser } from "./api/auth";
import { AuthProvider } from "./auth/AuthContext";
import { useAuth } from "./auth/useAuth";
import ConfirmDialog from "./components/ConfirmDialog";
import Header from "./components/Header";
import useAppData from "./hooks/useAppData";
import DashboardPage from "./pages/DashboardPage";
import LoginPage from "./pages/LoginPage";
import NotesPage from "./pages/NotesPage";
import SignupPage from "./pages/SignupPage";

function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <AppShell />
      </AuthProvider>
    </BrowserRouter>
  );
}

function AppShell() {
  const {
    authMessage,
    clearAuthMessage,
    currentUser,
    isAuthenticated,
    isAuthLoading,
    login,
    logout,
  } = useAuth();

  const [loginForm, setLoginForm] = useState({
    username: "",
    password: "",
  });
  const [signupForm, setSignupForm] = useState({
    username: "",
    password: "",
  });
  const [noteForm, setNoteForm] = useState({
    title: "",
    content: "",
  });

  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  const {
    usersData,
    notesData,
    loadingProtectedData,
    isCreatingNote,
    isUpdatingNote,
    deletingUserId,
    deletingNoteId,
    resetData,
    loadAll,
    createNoteHandler,
    updateNoteHandler,
    deleteNoteHandler,
    deleteUserHandler,
  } = useAppData();

  const [isSigningUp, setIsSigningUp] = useState(false);
  const [isLoggingIn, setIsLoggingIn] = useState(false);
  const [isLoggingOut, setIsLoggingOut] = useState(false);
  const [editingNoteId, setEditingNoteId] = useState(null);

  const [confirmDialog, setConfirmDialog] = useState({
    isOpen: false,
    title: "",
    message: "",
    onConfirm: null,
  });

  const navigate = useNavigate();
  const location = useLocation();

  const clearFeedback = () => {
    setMessage("");
    setError("");
    clearAuthMessage();
  };

  const openConfirmDialog = ({ title, message, onConfirm }) => {
    setConfirmDialog({
      isOpen: true,
      title,
      message,
      onConfirm,
    });
  };

  const closeConfirmDialog = () => {
    setConfirmDialog({
      isOpen: false,
      title: "",
      message: "",
      onConfirm: null,
    });
  };

  const loadMeCookie = async (showExpiryMessage = false) => {
    try {
      const user = await getCurrentUser();

      if (!user) {
        resetData();

        if (showExpiryMessage) {
          setMessage("Session expired — please log in again");
        }

        return null;
      }

      return user;
    } catch {
      resetData();
      return null;
    }
  };

  const handleSignup = async (e) => {
    e.preventDefault();
    clearFeedback();
    setIsSigningUp(true);

    try {
      await signupUser(signupForm);
      await login(signupForm);
      await loadAll();

      setSignupForm({
        username: "",
        password: "",
      });

      setMessage("Account created and logged in");
      navigate("/dashboard");
    } catch (err) {
      setError(err.message);
    } finally {
      setIsSigningUp(false);
    }
  };

  const handleLogin = async (e) => {
    e.preventDefault();
    clearFeedback();
    setIsLoggingIn(true);

    try {
      const user = await login(loginForm);

      if (!user) {
        throw new Error("Cookie was set, but session could not be verified");
      }

      await loadAll();

      setMessage("Logged in");
      setLoginForm({
        username: "",
        password: "",
      });

      const from = location.state?.from?.pathname || "/dashboard";
      navigate(from, { replace: true });
    } catch (err) {
      setError(err.message);
      resetData();
    } finally {
      setIsLoggingIn(false);
    }
  };

  const handleLogout = async () => {
    clearFeedback();
    setIsLoggingOut(true);

    await logout();

    resetData();
    setNoteForm({
      title: "",
      content: "",
    });
    setEditingNoteId(null);
    setMessage("Logged out");
    navigate("/login");
    setIsLoggingOut(false);
  };

  const handleCreateNote = async (e) => {
    e.preventDefault();
    clearFeedback();

    try {
      await createNoteHandler(noteForm, setMessage, setError);

      setNoteForm({
        title: "",
        content: "",
      });
    } catch {}
  };

  const startEditNote = (note) => {
    clearFeedback();
    setEditingNoteId(note.id);
    setNoteForm({
      title: note.title,
      content: note.content,
    });

    window.scrollTo({ top: 0, behavior: "smooth" });
  };

  const cancelEditNote = () => {
    setEditingNoteId(null);
    setNoteForm({
      title: "",
      content: "",
    });
  };

  const handleUpdateNote = async (e) => {
    e.preventDefault();
    clearFeedback();

    try {
      await updateNoteHandler(editingNoteId, noteForm, setMessage, setError);

      setEditingNoteId(null);
      setNoteForm({
        title: "",
        content: "",
      });
    } catch {}
  };

  const deleteUser = async (userId) => {
    openConfirmDialog({
      title: "Delete user",
      message: "Are you sure you want to delete this user?",
      onConfirm: async () => {
        closeConfirmDialog();
        clearFeedback();

        try {
          await deleteUserHandler(userId, setMessage, setError);
        } catch {}
      },
    });
  };

  const deleteNote = async (noteId) => {
    openConfirmDialog({
      title: "Delete note",
      message: "Are you sure you want to delete this note?",
      onConfirm: async () => {
        closeConfirmDialog();
        clearFeedback();

        try {
          await deleteNoteHandler(noteId, setMessage, setError);

          if (editingNoteId === noteId) {
            setEditingNoteId(null);
            setNoteForm({
              title: "",
              content: "",
            });
          }
        } catch {}
      },
    });
  };

  useEffect(() => {
    const init = async () => {
      const me = await loadMeCookie(false);
      if (me) {
        await loadAll();
      }
    };

    init();
  }, []);

  useEffect(() => {
    const isAuthPage =
      location.pathname === "/login" || location.pathname === "/signup";

    if (!isAuthenticated && authMessage && !isAuthPage) {
      navigate("/login");
    }
  }, [isAuthenticated, authMessage, location.pathname, navigate]);

  if (isAuthLoading) {
    return (
      <div
        style={{
          minHeight: "100vh",
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
          fontFamily: "Arial, sans-serif",
          background: "#f5f5f5",
        }}
      >
        Loading app...
      </div>
    );
  }

  return (
    <div
      style={{
        minHeight: "100vh",
        background: "#f5f5f5",
        fontFamily: "Arial, sans-serif",
      }}
    >
      <Header
        isAuthenticated={isAuthenticated}
        currentUser={currentUser}
        onLogout={handleLogout}
        isLoggingOut={isLoggingOut}
        pathname={location.pathname}
      />

      <div style={{ maxWidth: "900px", margin: "0 auto", padding: "30px 20px" }}>
        {authMessage && (
          <div
            style={{
              marginBottom: "12px",
              padding: "10px",
              background: "#fff4e5",
              borderRadius: "6px",
              color: "#8a5700",
            }}
          >
            {authMessage}
          </div>
        )}

        {message && (
          <div
            style={{
              marginBottom: "12px",
              padding: "10px",
              background: "#e6ffed",
              borderRadius: "6px",
              color: "#1f6f3f",
            }}
          >
            {message}
          </div>
        )}

        {error && (
          <div
            style={{
              marginBottom: "12px",
              padding: "10px",
              background: "#ffe6e6",
              borderRadius: "6px",
              color: "#a33",
            }}
          >
            {error}
          </div>
        )}

        {loadingProtectedData && (
          <div style={{ marginBottom: "12px", color: "#666" }}>
            Loading data...
          </div>
        )}

        <Routes>
          <Route
            path="/"
            element={
              isAuthenticated ? (
                <Navigate to="/dashboard" replace />
              ) : (
                <Navigate to="/login" replace />
              )
            }
          />

          <Route
            path="/login"
            element={
              isAuthenticated ? (
                <Navigate to="/dashboard" replace />
              ) : (
                <LoginPage
                  loginForm={loginForm}
                  setLoginForm={setLoginForm}
                  handleLogin={handleLogin}
                  isLoggingIn={isLoggingIn}
                />
              )
            }
          />

          <Route
            path="/signup"
            element={
              isAuthenticated ? (
                <Navigate to="/dashboard" replace />
              ) : (
                <SignupPage
                  signupForm={signupForm}
                  setSignupForm={setSignupForm}
                  handleSignup={handleSignup}
                  isSigningUp={isSigningUp}
                />
              )
            }
          />

          <Route
            path="/dashboard"
            element={
              <ProtectedRoute isAuthenticated={isAuthenticated}>
                <DashboardPage
                  currentUser={currentUser}
                  loadingProtectedData={loadingProtectedData}
                  usersData={usersData}
                  notesData={notesData}
                  deleteUser={deleteUser}
                  deletingUserId={deletingUserId}
                />
              </ProtectedRoute>
            }
          />

          <Route
            path="/notes"
            element={
              <ProtectedRoute isAuthenticated={isAuthenticated}>
                <NotesPage
                  currentUser={currentUser}
                  noteForm={noteForm}
                  setNoteForm={setNoteForm}
                  handleCreateNote={handleCreateNote}
                  handleUpdateNote={handleUpdateNote}
                  notesData={notesData}
                  deleteNote={deleteNote}
                  isCreatingNote={isCreatingNote}
                  editingNoteId={editingNoteId}
                  isUpdatingNote={isUpdatingNote}
                  startEditNote={startEditNote}
                  cancelEditNote={cancelEditNote}
                  deletingNoteId={deletingNoteId}
                />
              </ProtectedRoute>
            }
          />

          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </div>

      <ConfirmDialog
        isOpen={confirmDialog.isOpen}
        title={confirmDialog.title}
        message={confirmDialog.message}
        onConfirm={confirmDialog.onConfirm}
        onCancel={closeConfirmDialog}
      />
    </div>
  );
}

function ProtectedRoute({ isAuthenticated, children }) {
  const location = useLocation();

  if (!isAuthenticated) {
    return <Navigate to="/login" state={{ from: location }} replace />;
  }

  return children;
}

export default App;