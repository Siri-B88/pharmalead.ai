import ManagementCopilot from "./ManagementCopilot";
import SalesCopilot from "./SalesCopilot";
import SalesAnalytics from "./SalesAnalytics";
import CRMWorkspace from "./CRMWorkspace";
import RepresentativeDashboard from "./RepresentativeDashboard";
import LeadsPage from "./LeadsPage";
import LeadIntelligence from "./LeadIntelligence";
import type {
  RepresentativeProfile
} from "./RepresentativeDashboard";
import ManagerDashboard from "./ManagerDashboard";
import { useEffect, useState } from "react";
import { Navigate, useParams } from "react-router-dom";

import { api, ApiError } from "../services/api";
import type { Session } from "../services/api";
import AdminDashboard from "./AdminDashboard";
import type { AdminOverview } from "./AdminDashboard";
import NotificationBell from "./NotificationBell";
import OpportunityRisks from "./OpportunityRisks";

interface Props {
  session: Session;
  onLogout: () => void;
}

interface DashboardData {
  dashboard: string;
  welcome: string;
  role: string;
  organization_id?: number;
  overview?: AdminOverview;
  representative_profile?: RepresentativeProfile;
} 

export default function Dashboard({
  session,
  onLogout
}: Props) {

  const { role } = useParams();
  const [activePage, setActivePage] =
  useState<"dashboard" | "leads">("dashboard");
  const [data, setData] =
    useState<DashboardData | null>(null);

  const [error, setError] = useState("");

  useEffect(() => {

    if (role !== session.user.role) return;

    const controller = new AbortController();

    api<DashboardData>(
      `/dashboard/${session.user.role}`,
      "GET",
      undefined,
      session.token,
      controller.signal
    )
      .then(setData)
      .catch(err => {

        if (controller.signal.aborted) return;

        if (err instanceof ApiError && err.status === 401) {
          onLogout();
        } else {
          setError("Unable to load dashboard.");
        }
      });

    return () => controller.abort();

  }, [session, role, onLogout]);

  if (role !== session.user.role) {
    return (
      <Navigate
        to={`/dashboard/${session.user.role}`}
        replace
      />
    );
  }

  return (
    <div className="dashboard-layout">

      <aside className="sidebar">

        <h2>PharmaLead AI</h2>

        <p>{session.user.role.toUpperCase()}</p>

        <button
  className={
    activePage === "dashboard"
      ? "nav-button nav-active"
      : "nav-button"
  }
  onClick={() => setActivePage("dashboard")}
>
  Dashboard
</button>

{session.user.role === "manager" && (
  <button
    className={
      activePage === "leads"
        ? "nav-button nav-active"
        : "nav-button"
    }
    onClick={() => setActivePage("leads")}
  >
    Leads
  </button>
)}
        

        <button
          className="logout-button"
          onClick={onLogout}
        >
          Logout
        </button>

      </aside>

      <main className="dashboard-main">

        <h1>{data?.dashboard || "Dashboard"}</h1>

        <p>Welcome, {session.user.full_name}</p>

        {error ? (

          <div className="error-message" role="alert">
            {error}
          </div>

        ) : data && session.user.role === "admin"
                 && data.overview ? (

          <AdminDashboard overview={data.overview} />

) : data && session.user.role === "manager" ? (

 activePage === "leads" ? (

  <LeadsPage
    session={session}
    onLogout={onLogout}
  />

) : (

  <ManagerDashboard
    session={session}
    onLogout={onLogout}
  />

)
) : data &&
    session.user.role === "representative" &&
    data.representative_profile ? (

  <RepresentativeDashboard
    profile={data.representative_profile}
  />

) : data ? (

          <div className="profile-card">

            <h2>Account Information</h2>

            <p>Name: {session.user.full_name}</p>
            <p>Email: {session.user.email}</p>
            <p>Role: {data.role}</p>

            <p>
              Organization: {
                session.user.organization_id
                ?? "Platform administrator"
              }
            </p>

            <span className="connected-label">
              Authenticated successfully
            </span>

          </div>

        ) : (

          <p>Loading dashboard...</p>

        )}
{session.user.role === "manager" &&
  activePage === "leads" && (
    <LeadIntelligence
      token={session.token}
      role="manager"
    />
)}

{session.user.role === "representative" && (
  <>
    <NotificationBell token={session.token} />

    <LeadIntelligence
      token={session.token}
      role="representative"
    />
  </>
)}      
{session.user.role === "manager" &&
  activePage === "leads" && (
    <CRMWorkspace
      token={session.token}
      role="manager"
    />
)}

{session.user.role === "representative" && (
  <CRMWorkspace
    token={session.token}
    role="representative"
  />
)}
{session.user.role === "manager" &&
  activePage === "dashboard" && (
    <SalesAnalytics token={session.token} />
)}
{session.user.role === "manager" &&
  activePage === "dashboard" && (
    <OpportunityRisks token={session.token} />
)}

{session.user.role === "representative" && (
  <OpportunityRisks token={session.token} />
)}
{session.user.role === "representative" && (
  <SalesCopilot
    token={session.token}
    role="representative"
  />
)}

{session.user.role === "manager" &&
  activePage === "leads" && (
    <SalesCopilot
      token={session.token}
      role="manager"
    />
)}
{session.user.role === "manager" &&
  activePage === "dashboard" && (
    <ManagementCopilot
      token={session.token}
    />
)}
      </main>

    </div>
  );
}
