import { useState } from "react";
import type { FormEvent } from "react";
import { Link } from "react-router-dom";

import { api } from "../services/api";
import type { User, Session } from "../services/api";

interface Props {
  mode: "login" | "register";
  onLogin: (session: Session) => void;
}

export default function AuthPage({ mode, onLogin }: Props) {

  const isRegister = mode === "register";

  const [organization, setOrganization] = useState("");
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setLoading(true);
    setError("");

    try {

      if (isRegister) {
        await api("/auth/register", "POST", {
          organization_name: organization,
          full_name: name,
          email,
          password
        });
      }

      const result = await api<{
        access_token: string;
      }>("/auth/login", "POST", {
        email,
        password
      });

      const user = await api<User>(
        "/auth/me",
        "GET",
        undefined,
        result.access_token
      );

      onLogin({
        token: result.access_token,
        user
      });

    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Authentication failed"
      );
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="auth-layout">

      <section className="brand-panel">

        <h2>PharmaLead AI</h2>

        <div className="brand-content">
          <span className="tag">
            INTELLIGENT SALES PLATFORM
          </span>

          <h1>
            Intelligence that accelerates
            pharmaceutical sales.
          </h1>

          <p>
            Transform business inquiries into valuable
            opportunities using intelligent automation.
          </p>

          <ul>
            <li>AI-powered lead qualification</li>
            <li>Intelligent representative assignment</li>
            <li>Predictive opportunity analytics</li>
            <li>Generative AI sales assistance</li>
            <li>Secure organization management</li>
          </ul>
        </div>

        <small>Intelligent CRM for life sciences</small>

      </section>

      <section className="form-panel">

        <form className="auth-form" onSubmit={handleSubmit}>

          <h1>
            {isRegister
              ? "Create your workspace"
              : "Welcome back"}
          </h1>

          <p className="muted">
            {isRegister
              ? "Register your pharmaceutical organization"
              : "Sign in to your workspace"}
          </p>

          {error && (
            <div className="error-message" role="alert">
              {error}
            </div>
          )}

          {isRegister && (
            <>
              <label htmlFor="organization">
                Organization Name
              </label>

              <input
                id="organization"
                value={organization}
                onChange={e => setOrganization(e.target.value)}
                minLength={2}
                maxLength={200}
                required
              />

              <label htmlFor="name">Full Name</label>

              <input
                id="name"
                value={name}
                onChange={e => setName(e.target.value)}
                minLength={2}
                maxLength={150}
                required
              />
            </>
          )}

          <label htmlFor="email">Email Address</label>

          <input
            id="email"
            type="email"
            placeholder="name@company.com"
            value={email}
            onChange={e => setEmail(e.target.value)}
            required
          />

          <label htmlFor="password">Password</label>

          <input
            id="password"
            type="password"
            value={password}
            placeholder="Enter your password"
            onChange={e => setPassword(e.target.value)}
            minLength={isRegister ? 12 : 1}
            maxLength={128}
            autoComplete={
              isRegister ? "new-password" : "current-password"
            }
            required
          />

          <button type="submit" disabled={loading}>
            {loading
              ? "Processing..."
              : isRegister
              ? "Create Organization"
              : "Sign In"}
          </button>

          <p className="switch-page">
            {isRegister
              ? "Already have an account? "
              : "New organization? "}

            <Link to={isRegister ? "/login" : "/register"}>
              {isRegister ? "Sign in" : "Register"}
            </Link>
          </p>

        </form>

      </section>

    </div>
  );
}