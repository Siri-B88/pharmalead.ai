import { useState, useCallback } from "react";

import {
  BrowserRouter,
  Routes,
  Route,
  Navigate
} from "react-router-dom";

import AuthPage from "./pages/AuthPage";
import Dashboard from "./pages/Dashboard";
import type { Session } from "./services/api";

import "./App.css";
import "./index.css";

function App() {

  const [session, setSession] =
    useState<Session | null>(null);

  const logout = useCallback(() => {
    setSession(null);
  }, []);

  const home = session
    ? `/dashboard/${session.user.role}`
    : "/login";

  return (
    <BrowserRouter>
      <Routes>

        <Route
          path="/"
          element={<Navigate to={home} replace />}
        />

        <Route
          path="/login"
          element={
            session
              ? <Navigate to={home} replace />
              : <AuthPage
                  key="login"
                  mode="login"
                  onLogin={setSession}
                />
          }
        />

        <Route
          path="/register"
          element={
            session
              ? <Navigate to={home} replace />
              : <AuthPage
                  key="register"
                  mode="register"
                  onLogin={setSession}
                />
          }
        />

        <Route
          path="/dashboard/:role"
          element={
            session
              ? <Dashboard
                  session={session}
                  onLogout={logout}
                />
              : <Navigate to="/login" replace />
          }
        />

        <Route
          path="*"
          element={<Navigate to={home} replace />}
        />

      </Routes>
    </BrowserRouter>
  );
}

export default App;