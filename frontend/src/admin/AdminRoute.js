import { Navigate } from "react-router-dom";

export function useIsAdmin(currentUser) {
  return currentUser?.role === "admin";
}

export default function AdminRoute({ currentUser, children }) {
  if (!useIsAdmin(currentUser)) {
    return <Navigate to="/list" replace />;
  }

  return children;
}
