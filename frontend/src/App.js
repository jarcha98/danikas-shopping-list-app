import { useEffect, useState } from "react";
import {
  BrowserRouter,
  Navigate,
  Route,
  Routes,
  useLocation,
  useNavigate,
} from "react-router-dom";

import {
  signupUser,
  getCurrentUser,
  updateProfile,
  resendVerification,
  forgotPassword,
  resetPassword,
  verifyEmail,
  changePassword,
  getPasskeyLoginOptions,
  verifyPasskeyLogin,
  getPasskeyRegisterOptions,
  verifyPasskeyRegister,
} from "./api/auth";
import { beginAuthGracePeriod } from "./api/client";
import { AuthProvider } from "./auth/AuthContext";
import { useAuth } from "./auth/useAuth";
import ConfirmDialog from "./components/ConfirmDialog";
import Header from "./components/Header";
import Footer from "./components/Footer";
import BottomNav from "./components/BottomNav";
import InstallPrompt from "./components/InstallPrompt";
import { AdminLayout, AdminRoute, isAdminPath } from "./admin";
import useAppData from "./hooks/useAppData";
import useWishlistBadge from "./hooks/useWishlistBadge";
import { updateAppBadge } from "./utils/appBadge";
import { hideSplashScreen } from "./utils/splash";
import DashboardPage from "./pages/DashboardPage";
import ItemDetailPage from "./pages/ItemDetailPage";
import ListPage from "./pages/ListPage";
import LoginPage from "./pages/LoginPage";
import SignupPage from "./pages/SignupPage";
import CheckEmailPage from "./pages/CheckEmailPage";
import ForgotPasswordPage from "./pages/ForgotPasswordPage";
import VerifyEmailPage from "./pages/VerifyEmailPage";
import ResetPasswordPage from "./pages/ResetPasswordPage";
import AdminOverviewPage from "./pages/admin/AdminOverviewPage";
import AdminUsersPage from "./pages/admin/AdminUsersPage";
import AdminThemesPage from "./pages/admin/AdminThemesPage";
import {
  createPasskeyFromOptions,
  getPasskeyAssertionFromOptions,
} from "./utils/passkey";
import { isPasswordStrong } from "./utils/password";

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
    updateCurrentUser,
  } = useAuth();

  const [loginForm, setLoginForm] = useState({
    email: "",
    password: "",
  });
  const [signupForm, setSignupForm] = useState({
    email: "",
    password: "",
    confirmPassword: "",
  });
  const [forgotEmail, setForgotEmail] = useState("");
  const [resetPasswordForm, setResetPasswordForm] = useState({
    new_password: "",
    confirm_password: "",
  });
  const [itemForm, setItemForm] = useState({
    name: "",
    checked: false,
    notes: "",
    target_price: "",
    image_url: "",
    category: "",
  });

  const [message, setMessage] = useState("");
  const [error, setError] = useState("");

  const {
    usersData,
    listItemsData,
    loadingProtectedData,
    isCreatingItem,
    isUpdatingItem,
    togglingItemId,
    categoryItemId,
    deletingUserId,
    deletingItemId,
    resetData,
    loadAll,
    createItemHandler,
    createItemFromUrlHandler,
    updateItemHandler,
    toggleItemHandler,
    setItemCategoryHandler,
    deleteItemHandler,
    createSourceHandler,
    deleteSourceHandler,
    fetchImageHandler,
    refreshFromSourceHandler,
    checkPriceHandler,
    checkAllPricesHandler,
    clearCheckedItemsHandler,
    deleteUserHandler,
    isCreatingSource,
    isFetchingImage,
    isRefreshingFromSource,
    isCheckingAllPrices,
    isClearingChecked,
    checkingSourceId,
    deletingSourceId,
  } = useAppData();

  const atTargetCount = useWishlistBadge(listItemsData);

  const [isSigningUp, setIsSigningUp] = useState(false);
  const [isLoggingIn, setIsLoggingIn] = useState(false);
  const [isLoggingOut, setIsLoggingOut] = useState(false);
  const [isPasskeyLoggingIn, setIsPasskeyLoggingIn] = useState(false);
  const [isResendingVerification, setIsResendingVerification] = useState(false);
  const [isSendingReset, setIsSendingReset] = useState(false);
  const [isResettingPassword, setIsResettingPassword] = useState(false);
  const [isRegisteringPasskey, setIsRegisteringPasskey] = useState(false);
  const [isUpdatingProfile, setIsUpdatingProfile] = useState(false);
  const [profileForm, setProfileForm] = useState({
    email: "",
    email_alerts_enabled: false,
  });
  const [passwordForm, setPasswordForm] = useState({
    current_password: "",
    new_password: "",
    confirm_password: "",
  });
  const [isChangingPassword, setIsChangingPassword] = useState(false);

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

    if (!isPasswordStrong(signupForm.password)) {
      setError("Please choose a stronger password.");
      return;
    }

    if (signupForm.password !== signupForm.confirmPassword) {
      setError("Passwords do not match.");
      return;
    }

    setIsSigningUp(true);

    try {
      await signupUser({
        email: signupForm.email,
        password: signupForm.password,
      });

      const email = signupForm.email;
      setSignupForm({
        email: "",
        password: "",
        confirmPassword: "",
      });

      navigate("/check-email", { state: { email } });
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

      clearAuthMessage();
      setMessage("Logged in");
      setLoginForm({
        email: "",
        password: "",
      });

      const from = location.state?.from?.pathname || "/list";
      navigate(from, { replace: true });
      loadAll();
    } catch (err) {
      setError(err.message);
      resetData();
    } finally {
      setIsLoggingIn(false);
    }
  };

  const handlePasskeyLogin = async () => {
    clearFeedback();
    setIsPasskeyLoggingIn(true);

    try {
      beginAuthGracePeriod();
      const { options, challenge_key: challengeKey } =
        await getPasskeyLoginOptions();
      const credential = await getPasskeyAssertionFromOptions(options);
      const result = await verifyPasskeyLogin(challengeKey, credential);
      updateCurrentUser(result.user);
      clearAuthMessage();
      setMessage(result.message || "Signed in with passkey");
      navigate("/list", { replace: true });
      loadAll();
    } catch (err) {
      setError(err.message || "Passkey sign-in failed");
      resetData();
    } finally {
      setIsPasskeyLoggingIn(false);
    }
  };

  const handleResendVerification = async (email) => {
    clearFeedback();
    setIsResendingVerification(true);
    try {
      const result = await resendVerification(email);
      setMessage(result.message || "Confirmation email sent");
    } catch (err) {
      setError(err.message);
    } finally {
      setIsResendingVerification(false);
    }
  };

  const handleVerifyEmailToken = async (token) => verifyEmail(token);

  const handleForgotPassword = async (e) => {
    e.preventDefault();
    clearFeedback();
    setIsSendingReset(true);
    try {
      const result = await forgotPassword(forgotEmail);
      setMessage(result.message || "If that account exists, we sent a reset link.");
      setForgotEmail("");
    } catch (err) {
      setError(err.message);
    } finally {
      setIsSendingReset(false);
    }
  };

  const handleResetPassword = async (e, token) => {
    e.preventDefault();
    clearFeedback();
    if (resetPasswordForm.new_password !== resetPasswordForm.confirm_password) {
      setError("Passwords do not match.");
      return;
    }
    if (!isPasswordStrong(resetPasswordForm.new_password)) {
      setError("Please choose a stronger password.");
      return;
    }
    setIsResettingPassword(true);
    try {
      const result = await resetPassword(token, resetPasswordForm.new_password);
      setMessage(result.message || "Password reset — you can log in now.");
      setResetPasswordForm({ new_password: "", confirm_password: "" });
      navigate("/login", { replace: true });
    } catch (err) {
      setError(err.message);
    } finally {
      setIsResettingPassword(false);
    }
  };

  const handleRegisterPasskey = async () => {
    clearFeedback();
    setIsRegisteringPasskey(true);
    try {
      const { options, challenge_key: challengeKey } =
        await getPasskeyRegisterOptions();
      const credential = await createPasskeyFromOptions(options);
      const result = await verifyPasskeyRegister(challengeKey, credential);
      const user = await getCurrentUser();
      if (user) updateCurrentUser(user);
      setMessage(result.message || "Passkey added");
    } catch (err) {
      setError(err.message || "Could not add passkey");
    } finally {
      setIsRegisteringPasskey(false);
    }
  };

  const handleLogout = async () => {
    clearFeedback();
    setIsLoggingOut(true);

    await logout();
    updateAppBadge(0);

    resetData();
    setItemForm({
      name: "",
      checked: false,
      notes: "",
      target_price: "",
      image_url: "",
      category: "",
    });
    setMessage("Logged out");
    navigate("/login");
    setIsLoggingOut(false);
  };

  const handleCreateItem = async (e) => {
    e.preventDefault();
    clearFeedback();

    try {
      const result = await createItemHandler(itemForm, setMessage, setError);

      setItemForm({
        name: "",
        checked: false,
        notes: "",
        target_price: "",
        image_url: "",
        category: "",
      });

      if (result?.item?.id) {
        navigate(`/list/${result.item.id}`);
      }
    } catch {}
  };

  const handleAddFromUrl = async (url) => {
    clearFeedback();

    try {
      const result = await createItemFromUrlHandler(url, setMessage, setError);

      setItemForm({
        name: "",
        checked: false,
        notes: "",
        target_price: "",
        image_url: "",
        category: "",
      });

      if (result?.item?.id) {
        navigate(`/list/${result.item.id}`);
      }
    } catch {}
  };

  const handleUpdateItem = async (e, itemId) => {
    e.preventDefault();
    clearFeedback();

    if (!itemId) return;

    try {
      await updateItemHandler(itemId, itemForm, setMessage, setError);
    } catch {}
  };

  const toggleItemChecked = async (item) => {
    clearFeedback();

    try {
      await toggleItemHandler(item, setMessage, setError);
    } catch {}
  };

  const setItemCategory = async (item, category) => {
    clearFeedback();

    try {
      await setItemCategoryHandler(item, category, setMessage, setError);
    } catch {}
  };

  const handleCreateSource = async (itemId, sourceForm) => {
    clearFeedback();

    try {
      await createSourceHandler(itemId, sourceForm, setMessage, setError);
    } catch {}
  };

  const deleteSource = async (itemId, sourceId) => {
    openConfirmDialog({
      title: "Remove store link",
      message: "Remove this store from the item?",
      onConfirm: async () => {
        closeConfirmDialog();
        clearFeedback();

        try {
          await deleteSourceHandler(itemId, sourceId, setMessage, setError);
        } catch {}
      },
    });
  };

  const handleFetchImage = async (itemId, url = null) => {
    clearFeedback();
    try {
      const result = await fetchImageHandler(itemId, setMessage, setError, url);
      if (result?.item?.image_url) {
        setItemForm((prev) => ({
          ...prev,
          image_url: result.item.image_url,
        }));
      }
    } catch {}
  };

  const handleRefreshFromSource = async (itemId) => {
    clearFeedback();
    try {
      const result = await refreshFromSourceHandler(itemId, setMessage, setError);
      if (result?.item) {
        setItemForm({
          name: result.item.name,
          checked: result.item.checked,
          notes: result.item.notes || "",
          target_price:
            result.item.target_price != null ? String(result.item.target_price) : "",
          image_url: result.item.image_url || "",
          category: result.item.category || "",
        });
      }
    } catch {}
  };

  const handleCheckPrice = async (itemId, sourceId) => {
    clearFeedback();
    try {
      await checkPriceHandler(itemId, sourceId, setMessage, setError);
    } catch {}
  };

  const handleCheckAllPrices = async () => {
    clearFeedback();
    try {
      await checkAllPricesHandler(setMessage, setError);
    } catch {}
  };

  const handleUpdateProfile = async (e) => {
    e.preventDefault();
    clearFeedback();
    setIsUpdatingProfile(true);

    try {
      const result = await updateProfile(profileForm);
      updateCurrentUser(result.user);
      setMessage(result.message || "Profile updated");
    } catch (err) {
      setError(err.message);
    } finally {
      setIsUpdatingProfile(false);
    }
  };

  const handleChangePassword = async (e) => {
    e.preventDefault();
    clearFeedback();
    if (passwordForm.new_password !== passwordForm.confirm_password) {
      setError("Passwords do not match.");
      return;
    }
    if (!isPasswordStrong(passwordForm.new_password)) {
      setError("Please choose a stronger password.");
      return;
    }

    setIsChangingPassword(true);
    try {
      const result = await changePassword({
        current_password: passwordForm.current_password,
        new_password: passwordForm.new_password,
      });
      setMessage(
        result.message ||
          "Password updated. Other sessions were signed out for security."
      );
      setPasswordForm({
        current_password: "",
        new_password: "",
        confirm_password: "",
      });
    } catch (err) {
      setError(err.message);
    } finally {
      setIsChangingPassword(false);
    }
  };

  useEffect(() => {
    if (currentUser) {
      setProfileForm({
        email: currentUser.email || "",
        email_alerts_enabled: Boolean(currentUser.email_alerts_enabled),
      });
    }
  }, [currentUser]);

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

  const deleteItem = (itemId, onDeleted) => {
    openConfirmDialog({
      title: "Delete item",
      message: "Remove this from your list?",
      onConfirm: async () => {
        closeConfirmDialog();
        clearFeedback();

        try {
          await deleteItemHandler(itemId, setMessage, setError);
          if (onDeleted) onDeleted();
        } catch {}
      },
    });
  };

  const clearCheckedItems = (count) => {
    openConfirmDialog({
      title: "Clear bought items",
      message: `Remove ${count} bought ${count === 1 ? "item" : "items"} from your list? This can't be undone.`,
      onConfirm: async () => {
        closeConfirmDialog();
        clearFeedback();

        try {
          await clearCheckedItemsHandler(setMessage, setError);
        } catch {}
      },
    });
  };

  useEffect(() => {
    if (!isAuthLoading) {
      hideSplashScreen();
    }
  }, [isAuthLoading]);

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
      <div className="app-loading">
        <div className="app-loading__spinner" aria-hidden="true" />
        <span>Loading your wishlist…</span>
      </div>
    );
  }

  return (
    <div
      className={`app-shell${isAuthenticated ? " app-shell--with-nav" : ""}${
        isAdminPath(location.pathname) ? " app-shell--admin" : ""
      }`}
    >
      <Header
        isAuthenticated={isAuthenticated}
        currentUser={currentUser}
        onLogout={handleLogout}
        isLoggingOut={isLoggingOut}
        pathname={location.pathname}
        atTargetCount={atTargetCount}
      />

      <main className="app-main">
        {isAuthenticated && <InstallPrompt />}
        {authMessage && <div className="alert alert--info">{authMessage}</div>}
        {message && <div className="alert alert--success">{message}</div>}
        {error && <div className="alert alert--error">{error}</div>}
        {loadingProtectedData && (
          <div className="recent-item__meta" style={{ marginBottom: "1rem" }}>
            Loading…
          </div>
        )}

        <Routes>
          <Route
            path="/"
            element={
              isAuthenticated ? (
                <Navigate to="/list" replace />
              ) : (
                <Navigate to="/login" replace />
              )
            }
          />

          <Route
            path="/login"
            element={
              isAuthenticated ? (
                <Navigate to="/list" replace />
              ) : (
                <LoginPage
                  loginForm={loginForm}
                  setLoginForm={setLoginForm}
                  handleLogin={handleLogin}
                  handlePasskeyLogin={handlePasskeyLogin}
                  isLoggingIn={isLoggingIn}
                  isPasskeyLoggingIn={isPasskeyLoggingIn}
                />
              )
            }
          />

          <Route
            path="/signup"
            element={
              isAuthenticated ? (
                <Navigate to="/list" replace />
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
            path="/check-email"
            element={
              isAuthenticated ? (
                <Navigate to="/list" replace />
              ) : (
                <CheckEmailPage
                  resendVerification={handleResendVerification}
                  isResending={isResendingVerification}
                />
              )
            }
          />

          <Route
            path="/forgot-password"
            element={
              isAuthenticated ? (
                <Navigate to="/list" replace />
              ) : (
                <ForgotPasswordPage
                  email={forgotEmail}
                  setEmail={setForgotEmail}
                  handleForgotPassword={handleForgotPassword}
                  isSubmitting={isSendingReset}
                />
              )
            }
          />

          <Route
            path="/reset-password"
            element={
              isAuthenticated ? (
                <Navigate to="/list" replace />
              ) : (
                <ResetPasswordPage
                  resetPasswordForm={resetPasswordForm}
                  setResetPasswordForm={setResetPasswordForm}
                  handleResetPassword={handleResetPassword}
                  isSubmitting={isResettingPassword}
                />
              )
            }
          />

          <Route
            path="/verify-email"
            element={
              isAuthenticated ? (
                <Navigate to="/list" replace />
              ) : (
                <VerifyEmailPage verifyEmailToken={handleVerifyEmailToken} />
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
                  listItemsData={listItemsData}
                  profileForm={profileForm}
                  setProfileForm={setProfileForm}
                  passwordForm={passwordForm}
                  setPasswordForm={setPasswordForm}
                  handleChangePassword={handleChangePassword}
                  handleUpdateProfile={handleUpdateProfile}
                  isChangingPassword={isChangingPassword}
                  isUpdatingProfile={isUpdatingProfile}
                  onLogout={handleLogout}
                  isLoggingOut={isLoggingOut}
                  onRegisterPasskey={handleRegisterPasskey}
                  isRegisteringPasskey={isRegisteringPasskey}
                />
              </ProtectedRoute>
            }
          />

          <Route
            path="/admin"
            element={
              <ProtectedRoute isAuthenticated={isAuthenticated}>
                <AdminRoute currentUser={currentUser}>
                  <AdminLayout />
                </AdminRoute>
              </ProtectedRoute>
            }
          >
            <Route
              index
              element={
                <AdminOverviewPage
                  loadingProtectedData={loadingProtectedData}
                  usersData={usersData}
                  listItemsData={listItemsData}
                />
              }
            />
            <Route path="users" element={<AdminUsersPage />} />
            <Route path="themes" element={<AdminThemesPage />} />
            <Route path="*" element={<Navigate to="/admin" replace />} />
          </Route>

          <Route
            path="/list"
            element={
              <ProtectedRoute isAuthenticated={isAuthenticated}>
                <ListPage
                  currentUser={currentUser}
                  itemForm={itemForm}
                  setItemForm={setItemForm}
                  handleCreateItem={handleCreateItem}
                  onAddFromUrl={handleAddFromUrl}
                  listItemsData={listItemsData}
                  toggleItemChecked={toggleItemChecked}
                  setItemCategory={setItemCategory}
                  handleCheckAllPrices={handleCheckAllPrices}
                  clearCheckedItems={clearCheckedItems}
                  isCreatingItem={isCreatingItem}
                  isCheckingAllPrices={isCheckingAllPrices}
                  isClearingChecked={isClearingChecked}
                  togglingItemId={togglingItemId}
                  categoryItemId={categoryItemId}
                />
              </ProtectedRoute>
            }
          />

          <Route
            path="/list/:itemId"
            element={
              <ProtectedRoute isAuthenticated={isAuthenticated}>
                <ItemDetailPage
                  currentUser={currentUser}
                  listItemsData={listItemsData}
                  itemForm={itemForm}
                  setItemForm={setItemForm}
                  handleUpdateItem={handleUpdateItem}
                  toggleItemChecked={toggleItemChecked}
                  handleCreateSource={handleCreateSource}
                  deleteSource={deleteSource}
                  deleteItem={deleteItem}
                  handleFetchImage={handleFetchImage}
                  handleRefreshFromSource={handleRefreshFromSource}
                  handleCheckPrice={handleCheckPrice}
                  isUpdatingItem={isUpdatingItem}
                  isCreatingSource={isCreatingSource}
                  isFetchingImage={isFetchingImage}
                  isRefreshingFromSource={isRefreshingFromSource}
                  checkingSourceId={checkingSourceId}
                  deletingSourceId={deletingSourceId}
                  togglingItemId={togglingItemId}
                  deletingItemId={deletingItemId}
                />
              </ProtectedRoute>
            }
          />

          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </main>

      <Footer isAuthenticated={isAuthenticated} />

      {isAuthenticated && (
        <BottomNav
          pathname={location.pathname}
          atTargetCount={atTargetCount}
          currentUser={currentUser}
        />
      )}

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