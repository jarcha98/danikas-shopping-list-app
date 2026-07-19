import { createContext, useEffect, useMemo, useState } from "react";
import {
  getCurrentUser,
  loginWithCookie,
  logoutWithCookie,
} from "../api/auth";
import {
  beginAuthGracePeriod,
  registerUnauthorizedHandler,
} from "../api/client";

export const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [currentUser, setCurrentUser] = useState(null);
  const [isAuthLoading, setIsAuthLoading] = useState(true);
  const [authMessage, setAuthMessage] = useState("");

  useEffect(() => {
    registerUnauthorizedHandler(() => {
      setCurrentUser(null);
      setAuthMessage("Session expired — please log in again");
    });
  }, []);

  useEffect(() => {
    const init = async () => {
      try {
        const user = await getCurrentUser();
        setCurrentUser(user);
      } catch {
        setCurrentUser(null);
        setAuthMessage(
          "Cannot reach the server — try restarting the backend (./restart-backend.sh)"
        );
      } finally {
        setIsAuthLoading(false);
      }
    };

    init();
  }, []);

  const login = async (credentials) => {
    beginAuthGracePeriod();
    const result = await loginWithCookie(credentials);
    const user = result?.user || (await getCurrentUser());
    setCurrentUser(user);
    setAuthMessage("");
    return user;
  };

  const logout = async () => {
    try {
      await logoutWithCookie();
    } finally {
      setCurrentUser(null);
      setAuthMessage("");
    }
  };

  const clearAuthMessage = () => {
    setAuthMessage("");
  };

  const updateCurrentUser = (user) => {
    setCurrentUser(user);
  };

  const value = useMemo(
    () => ({
      currentUser,
      isAuthenticated: Boolean(currentUser),
      isAuthLoading,
      authMessage,
      clearAuthMessage,
      updateCurrentUser,
      login,
      logout,
    }),
    [currentUser, isAuthLoading, authMessage]
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}