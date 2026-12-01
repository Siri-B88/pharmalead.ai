import { useEffect, useState } from "react";
import { api } from "../services/api";
import "./LeadIntelligence.css";
import AssignmentControls from "./AssignmentControls";

type Lead = {
  id: number;
  company_name: string;
  customer_type: string;
  city: string | null;
  specialty: string | null;
  product_interest: string[];
  qualification_score: string | number | null;
  qualification_status: string | null;
  priority: string | null;
  assigned_representative_id: number | null;
  assignment_score: string | number | null;
  status: string;
};

type Props = {
  token: string;
  role: "manager" | "representative";
};

export default function LeadIntelligence({
  token,
  role
}: Props) {

  const [leads, setLeads] = useState<Lead[]>([]);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");
  const [details, setDetails] = useState<unknown>(null);
  const [page, setPage] = useState(0);
  const [refresh, setRefresh] = useState(0);

  const isManager = role === "manager";
  const pageSize = 50;

  // Retrieve actual leads from the backend.

  useEffect(() => {

    const controller = new AbortController();

    async function loadLeads() {

      setLoading(true);
      setError("");

      try {

        const endpoint = isManager
          ? "/leads/"
          : "/assignment/my-leads";

        const data = await api<Lead[]>(
          `${endpoint}?skip=${page * pageSize}&limit=${pageSize}`,
          "GET",
          undefined,
          token,
          controller.signal
        );

        if (!controller.signal.aborted) {
          setLeads(data);
        }

      } catch (err) {

        if (!controller.signal.aborted) {
          setLeads([]);
          setError(
            err instanceof Error
              ? err.message
              : "Unable to load leads"
          );
        }

      } finally {

        if (!controller.signal.aborted) {
          setLoading(false);
        }

      }
    }

    loadLeads();

    return () => controller.abort();

  }, [token, isManager, page, refresh]);


  // Qualification and assignment API actions.

async function runAction(
  path: string,
  method: "GET" | "POST"
) {
  if (busy) return;

  setBusy(true);
  setError("");
  setMessage("");
  setDetails(null);

  try {
    const result = await api<{
      message?: string;
      total_processed?: number;
      successfully_assigned?: number;
      skipped?: number;
      recommended_representative_id?: number | null;
      reason?: string;
      summary?: {
        total_processed: number;
        qualified: number;
        needs_review: number;
        unqualified: number;
      };
    }>(
      path,
      method,
      undefined,
      token
    );

    setDetails(result);

    if (path === "/qualification/run") {
      const summary = result.summary;

      if (summary) {
        setMessage(
          `Qualification completed: ${
            summary.total_processed
          } processed, ${
            summary.qualified
          } qualified, ${
            summary.needs_review
          } need review, ${
            summary.unqualified
          } unqualified.`
        );
      }

    } else if (path === "/assignment/run") {

      if (result.total_processed === 0) {
        setMessage(
          "No eligible unassigned leads available."
        );
      } else {
        setMessage(
          `${result.successfully_assigned ?? 0} leads assigned. ${
            result.skipped ?? 0
          } skipped.`
        );
      }

    } else if (
      path.startsWith("/assignment/recommend/")
    ) {

      setMessage(
        result.recommended_representative_id != null
          ? `Recommended representative: ${
              result.recommended_representative_id
            }`
          : result.reason ||
            "No eligible representative found."
      );

    } else if (
      path.startsWith("/qualification/explanation/")
    ) {

      setMessage("Qualification explanation loaded.");

    } else {

      setMessage(
        result.message || "Operation completed."
      );

    }

    if (method === "POST") {
      setRefresh(value => value + 1);
    }

  } catch (err) {

    setError(
      err instanceof Error
        ? err.message
        : "Operation failed"
    );

  } finally {

    setBusy(false);

  }
}
  useEffect(() => {
    if (details !== null) {
      document
        .getElementById("ai-decision-details")
        ?.scrollIntoView({
          behavior: "smooth",
          block: "start"
        });
    }
  }, [details]);

  function priorityLabel(priority: string | null) {

    switch (priority) {

      case "high":
        return "Hot";

      case "medium":
        return "Warm";

      case "low":
        return "Cold";

      default:
        return "Pending";
    }
  }


  const qualified = leads.filter(
    lead => lead.qualification_status === "qualified"
  ).length;

  const needsReview = leads.filter(
    lead => lead.qualification_status === "needs_review"
  ).length;

  const assigned = leads.filter(
    lead => lead.assigned_representative_id != null
  ).length;


  return (

    <section className="intelligence-panel">

      <h2>
        {isManager
          ? "AI Lead Intelligence"
          : "My Assigned Leads"}
      </h2>

      <p>
        {isManager
          ? "Qualify, prioritize and intelligently assign customer leads."
          : "View your assigned customers and their business priority."}
      </p>

      <div className="intel-stats">

        <div className="intel-stat">
          <span>Leads on this page</span>
          <strong>{leads.length}</strong>
        </div>

        <div className="intel-stat">
          <span>Qualified</span>
          <strong>{qualified}</strong>
        </div>

        <div className="intel-stat">
          <span>Needs review</span>
          <strong>{needsReview}</strong>
        </div>

        <div className="intel-stat">
          <span>Assigned</span>
          <strong>{assigned}</strong>
        </div>

      </div>

      <div className="intel-actions">

        {isManager && (

          <>

            <button
              disabled={busy || loading}
              onClick={() =>
                runAction("/qualification/run", "POST")
              }
            >
              Qualify Leads
            </button>

            <button
              disabled={busy || loading}
              onClick={() =>
                runAction("/assignment/run", "POST")
              }
            >
              Auto Assign Leads
            </button>

          </>
        )}

        <button
          disabled={busy || loading}
          onClick={() => setRefresh(value => value + 1)}
        >
          Refresh
        </button>

      </div>

      {busy && <p>Processing request...</p>}

      {message && (
        <p className="intel-success">{message}</p>
      )}

      {error && (
        <p className="intel-error">{error}</p>
      )}

      {loading ? (

        <p>Loading leads...</p>

      ) : (

        <div className="intel-table-wrapper">

          <table className="intel-table">

            <thead>
              <tr>
                <th>Customer</th>
                <th>Location</th>
                <th>Score</th>
                <th>Priority</th>
                <th>Qualification</th>
                <th>Status</th>
                <th>Representative ID</th>
                {isManager && <th>Actions</th>}
              </tr>
            </thead>

            <tbody>

              {leads.map(lead => {

                const eligible =
                  lead.assigned_representative_id == null &&
                  ["new", "enriched", "qualified", "unqualified"]
                    .includes(lead.status);

                const canAssign =
                  eligible &&
                  lead.qualification_status === "qualified" &&
                  lead.status !== "unqualified";

                return (

                  <tr key={lead.id}>

                    <td>
                      <strong>{lead.company_name}</strong>
                      <br />
                      <small>{lead.customer_type}</small>
                    </td>

                    <td>{lead.city || "Unknown"}</td>

                    <td>
                      {lead.qualification_score == null
                        ? "Not scored"
                        : Number(
                            lead.qualification_score
                          ).toFixed(2)}
                    </td>

                    <td>
                      <span
                        className={
                          `intel-priority ${lead.priority || "pending"}`
                        }
                      >
                        {priorityLabel(lead.priority)}
                      </span>
                    </td>

                    <td>
                      {lead.qualification_status
                        ?.replaceAll("_", " ") || "Not scored"}
                    </td>

                    <td>{lead.status}</td>

                    <td>
                      {lead.assigned_representative_id
                        ?? "Unassigned"}
                    </td>

                    {isManager && (

                      <td>
                        <div className="intel-actions">

                          <button
                            disabled={busy || !eligible}
                            onClick={() =>
                              runAction(
                                `/qualification/lead/${lead.id}`,
                                "POST"
                              )
                            }
                          >
                            Qualify
                          </button>

                          <button
                            disabled={
                              busy ||
                              lead.qualification_score == null
                            }
                            onClick={() =>
                              runAction(
                                `/qualification/explanation/${lead.id}`,
                                "GET"
                              )
                            }
                          >
                            Explain
                          </button>

                          <button
                            disabled={busy || !canAssign}
                            onClick={() =>
                              runAction(
                                `/assignment/recommend/${lead.id}`,
                                "GET"
                              )
                            }
                          >
                            Recommend
                          </button>

                          <button
  disabled={busy || !canAssign}
  onClick={() =>
    runAction(
      `/assignment/auto/${lead.id}`,
      "POST"
    )
  }
>
  Assign
</button>

{lead.status === "assigned" &&
  lead.assigned_representative_id != null && (
    <AssignmentControls
      token={token}
      leadId={lead.id}
      disabled={busy || loading}
      onChanged={() =>
        setRefresh(value => value + 1)
      }
    />
)}

                        </div>
                      </td>

                    )}

                  </tr>
                );
              })}

              {leads.length === 0 && (

                <tr>
                  <td colSpan={isManager ? 8 : 7}>
                    No leads found.
                  </td>
                </tr>

              )}

            </tbody>

          </table>

        </div>

      )}

      <div className="intel-actions">

        <button
          disabled={page === 0 || loading || busy}
          onClick={() => setPage(value => value - 1)}
        >
          Previous
        </button>

        <span>Page {page + 1}</span>

        <button
          disabled={
            leads.length < pageSize || loading || busy
          }
          onClick={() => setPage(value => value + 1)}
        >
          Next
        </button>

      </div>

      {isManager && details !== null && (
<div
  id="ai-decision-details"
  className="intel-details"
>
        

          <div className="intel-actions">

            <h3>AI Decision Details</h3>

            <button onClick={() => setDetails(null)}>
              Close
            </button>

          </div>

          <pre>{JSON.stringify(details, null, 2)}</pre>

        </div>

      )}

    </section>
  );
}