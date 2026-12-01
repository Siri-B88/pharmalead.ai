import { useEffect, useState } from "react";
import type { FormEvent } from "react";
import { api } from "../services/api";
import "./CRMWorkspace.css";

type Lead = {
  id: number;
  company_name: string;
  status: string;
  consent_status: string;
  priority: string | null;
  qualification_score: string | number | null;
  assigned_representative_id: number | null;
};

type Activity = {
  id: number;
  activity_type: string;
  subject: string;
  description: string;
  created_at: string;
};

type Opportunity = {
  id: number;
  title: string;
  expected_value: string | number;
  actual_value: string | number | null;
  expected_close_date: string | null;
  stage: string;
};

type Task = {
  id: number;
  title: string;
  description: string | null;
  task_type: string;
  due_at: string;
  status: string;
  timing: string;
  blocked_reason: string | null;
};

type WorkspaceData = {
  leadId: number;
  activities: Activity[];
  opportunity: Opportunity | null;
  tasks: Task[];
};

type Tab =
  | "activities"
  | "opportunities"
  | "followups"
  | "calendar";

type Props = {
  token: string;
  role: "manager" | "representative";
};

const transitions: Record<string, string[]> = {
  discovery: ["demo", "lost"],
  demo: ["quotation", "lost"],
  quotation: ["negotiation", "lost"],
  negotiation: ["won", "lost"],
  won: [],
  lost: []
};

const activityTypes = [
  "internal_note",
  "call",
  "email",
  "meeting",
  "demo",
  "quotation",
  "negotiation"
];

const taskTypes = [
  "internal_review",
  "call",
  "email",
  "meeting",
  "demo",
  "quotation"
];

function label(value: string) {
  return value.replaceAll("_", " ");
}

function money(value: string | number) {
  return Number(value).toLocaleString("en-IN", {
    style: "currency",
    currency: "INR"
  });
}

function formValue(data: FormData, name: string) {
  return String(data.get(name) ?? "").trim();
}

export default function CRMWorkspace({
  token,
  role
}: Props) {

  const [leads, setLeads] = useState<Lead[]>([]);
  const [selectedId, setSelectedId] = useState(0);
  const [tab, setTab] = useState<Tab>("activities");

  const [workspace, setWorkspace] =
    useState<WorkspaceData | null>(null);

  const [refresh, setRefresh] = useState(0);
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");
  const [nextStage, setNextStage] = useState("");

  const isManager = role === "manager";

  const lead = leads.find(item =>
    item.id === selectedId
  );

  const data =
    workspace?.leadId === selectedId
      ? workspace
      : null;

  const consentGranted =
    lead?.consent_status === "granted";

  const isActive =
    lead?.assigned_representative_id != null &&
    ["assigned", "contacted", "opportunity"]
      .includes(lead.status);


  // 1. Load accessible customer leads.

  useEffect(() => {

    const controller = new AbortController();

    const endpoint = isManager
      ? "/leads/?limit=200"
      : "/assignment/my-leads?limit=200";

    api<Lead[]>(
      endpoint,
      "GET",
      undefined,
      token,
      controller.signal
    )
      .then(result => {

        if (controller.signal.aborted) return;

        const assigned = result.filter(item =>
          item.assigned_representative_id != null
        );

        setLeads(assigned);

        setSelectedId(previous =>
          assigned.some(item => item.id === previous)
            ? previous
            : assigned[0]?.id ?? 0
        );

      })
      .catch(err => {
        if (!controller.signal.aborted) {
          setError(err.message);
        }
      })
      .finally(() => {
        if (!controller.signal.aborted) {
          setLoading(false);
        }
      });

    return () => controller.abort();

  }, [token, isManager, refresh]);


  // 2. Load CRM information for selected customer.

  useEffect(() => {

    if (!selectedId) return;

    const controller = new AbortController();

    setWorkspace(null);

    async function loadWorkspace() {

      try {

        const [activities, opportunity, tasks] =
          await Promise.all([

            api<{ activities: Activity[] }>(
              `/crm/leads/${selectedId}/activities?limit=100`,
              "GET",
              undefined,
              token,
              controller.signal
            ),

            api<Opportunity>(
              `/opportunities/lead/${selectedId}`,
              "GET",
              undefined,
              token,
              controller.signal
            ).catch(err => {
              if (err.status === 404) return null;
              throw err;
            }),

            api<{ tasks: Task[] }>(
              `/follow-ups/?lead_id=${selectedId}&limit=200`,
              "GET",
              undefined,
              token,
              controller.signal
            )

          ]);

        if (controller.signal.aborted) return;

        setWorkspace({
          leadId: selectedId,
          activities: activities.activities,
          opportunity,
          tasks: tasks.tasks
        });

      } catch (err) {

        if (!controller.signal.aborted) {
          setError(
            err instanceof Error
              ? err.message
              : "Unable to load CRM workspace"
          );
        }

      }
    }

    loadWorkspace();

    return () => controller.abort();

  }, [selectedId, token, refresh]);


  // 3. Perform authenticated CRM operations.

  async function run(
    path: string,
    method: "POST" | "PATCH",
    body?: object
  ) {

    if (busy) return;

    setBusy(true);
    setError("");
    setMessage("");

    try {

      const result = await api<{ message: string }>(
        path,
        method,
        body,
        token
      );

      setMessage(
        result.message || "Operation completed"
      );

      setNextStage("");
      setRefresh(value => value + 1);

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


  function submit(
    event: FormEvent<HTMLFormElement>,
    path: string,
    method: "POST" | "PATCH",
    buildBody: (form: FormData) => object
  ) {

    event.preventDefault();

    try {

      const body = buildBody(
        new FormData(event.currentTarget)
      );

      void run(path, method, body);

    } catch (err) {

      setError(
        err instanceof Error
          ? err.message
          : "Invalid form data"
      );

    }
  }


  const opportunity = data?.opportunity;

  const pendingTasks =
    data?.tasks.filter(task =>
      task.status === "pending"
    ) ?? [];


  return (

    <section className="crm-workspace">

      <h2>CRM Workspace</h2>

      <p>
        Manage customer interactions, opportunities
        and follow-ups.
      </p>

      {error && <p className="crm-error">{error}</p>}

      {message && (
        <p className="crm-success">{message}</p>
      )}

      {loading && <p>Loading customers...</p>}

      <div className="crm-toolbar">

        <select
          value={selectedId}
          disabled={busy}
          onChange={event => {
            setSelectedId(Number(event.target.value));
            setNextStage("");
            setError("");
            setMessage("");
          }}
        >

          <option value={0} disabled>
            Select assigned customer
          </option>

          {leads.map(item => (
            <option key={item.id} value={item.id}>
              {item.company_name}
            </option>
          ))}

        </select>

        <button
          disabled={busy}
          onClick={() => {
            setError("");
            setRefresh(value => value + 1);
          }}
        >
          Refresh
        </button>

      </div>

      {!loading && leads.length === 0 && (
        <p>No assigned customers available.</p>
      )}

      {lead && (

        <div key={lead.id}>

          <div className="crm-grid">

            <article className="crm-card">
              <small>Lead score</small>
              <h3>{lead.qualification_score ?? "Pending"}</h3>
            </article>

            <article className="crm-card">
              <small>Customer status</small>
              <h3>{label(lead.status)}</h3>
            </article>

            <article className="crm-card">
              <small>Consent</small>
              <h3>{lead.consent_status}</h3>
            </article>

          </div>


          {/* MANAGER CONSENT MANAGEMENT */}

          {isManager && (

            <form
              className="crm-card"
              onSubmit={event =>
                submit(
                  event,
                  `/lifecycle/leads/${lead.id}/consent`,
                  "PATCH",
                  form => ({
                    consent_status:
                      formValue(form, "consent"),
                    evidence_reference:
                      formValue(form, "evidence"),
                    reason:
                      formValue(form, "reason")
                  })
                )
              }
            >

              <h3>Customer consent management</h3>

              <fieldset disabled={busy}>

                <label>Consent status</label>

                <select name="consent" required>
                  <option value="granted">Granted</option>
                  <option value="denied">Denied</option>
                  <option value="revoked">Revoked</option>
                </select>

                <label>Documented evidence reference</label>

                <input
                  name="evidence"
                  required
                  minLength={5}
                  maxLength={500}
                />

                <label>Reason</label>

                <textarea
                  name="reason"
                  required
                  minLength={5}
                  maxLength={500}
                />

                <button>Update consent</button>

              </fieldset>

            </form>

          )}


          {/* CRM NAVIGATION */}

          <div className="crm-tabs">

            {([
              ["activities", "Activities"],
              ["opportunities", "Opportunities"],
              ["followups", "Follow-ups"],
              ["calendar", "Calendar"]
            ] as [Tab, string][]).map(([key, title]) => (

              <button
                type="button"
                key={key}
                className={tab === key ? "active" : ""}
                onClick={() => setTab(key)}
              >
                {title}
              </button>

            ))}

          </div>

          {!data && <p>CRM details not loaded yet.</p>}

          {data && tab === "activities" && (

            <>

              <form
                className="crm-card"
                onSubmit={event =>
                  submit(
                    event,
                    `/crm/leads/${lead.id}/activities`,
                    "POST",
                    form => ({
                      activity_type:
                        formValue(form, "type"),
                      subject:
                        formValue(form, "subject"),
                      description:
                        formValue(form, "description")
                    })
                  )
                }
              >

                <h3>Record customer activity</h3>

                <fieldset disabled={busy || !isActive}>

                  <label>Activity type</label>

                  <select name="type">

                    {activityTypes
                      .filter(type =>
                        consentGranted ||
                        type === "internal_note"
                      )
                      .map(type => (
                        <option key={type} value={type}>
                          {label(type)}
                        </option>
                      ))}

                  </select>

                  <label>Subject</label>

                  <input
                    name="subject"
                    required
                    minLength={3}
                    maxLength={200}
                  />

                  <label>Description</label>

                  <textarea
                    name="description"
                    required
                    minLength={3}
                    maxLength={2000}
                  />

                  <button>Save activity</button>

                </fieldset>

              </form>

              {lead.status === "assigned" && (

                <button
                  disabled={busy || !consentGranted}
                  onClick={() =>
                    run(
                      `/lifecycle/leads/${lead.id}/mark-contacted`,
                      "POST"
                    )
                  }
                >
                  Mark as contacted
                </button>

              )}

              <h3>Activity timeline</h3>

              {data.activities.length === 0 && (
                <p>No recorded activities.</p>
              )}

              {data.activities.map(item => (

                <article
                  className="crm-timeline"
                  key={item.id}
                >
                  <small>{label(item.activity_type)}</small>
                  <h4>{item.subject}</h4>
                  <p>{item.description}</p>
                  <small>
                    {new Date(item.created_at).toLocaleString()}
                  </small>
                </article>

              ))}

            </>

          )}


          {/* OPPORTUNITY MANAGEMENT */}

          {data && tab === "opportunities" && (

            <>

              {!opportunity && (

                <form
                  className="crm-card"
                  onSubmit={event =>
                    submit(
                      event,
                      `/opportunities/lead/${lead.id}`,
                      "POST",
                      form => ({
                        title:
                          formValue(form, "title"),
                        expected_value:
                          formValue(form, "value"),
                        expected_close_date:
                          formValue(form, "date") || null
                      })
                    )
                  }
                >

                  <h3>Create opportunity</h3>

                  {lead.status !== "contacted" && (
                    <p>Mark the customer as contacted first.</p>
                  )}

                  <fieldset disabled={
                    busy ||
                    lead.status !== "contacted" ||
                    !consentGranted
                  }>

                    <label>Opportunity title</label>
                    <input name="title" required minLength={3} maxLength={200}/>

                    <label>Expected deal value (INR)</label>
                    <input name="value" type="number" min="0.01" step="0.01" required/>

                    <label>Expected closing date</label>
                    <input name="date" type="date"/>

                    <button>Create opportunity</button>

                  </fieldset>

                </form>

              )}

              {opportunity && (

                <article className="crm-card">

                  <h3>{opportunity.title}</h3>

                  <h2>{money(opportunity.expected_value)}</h2>

                  <p>
                    Current stage:
                    {" "}{label(opportunity.stage)}
                  </p>

                  <p>
                    Expected closing:
                    {" "}{opportunity.expected_close_date ?? "Unknown"}
                  </p>

                  {opportunity.actual_value != null && (
                    <p>
                      Actual revenue:
                      {" "}{money(opportunity.actual_value)}
                    </p>
                  )}

                  <div className="crm-pipeline">

                    {[
                      "discovery", "demo", "quotation",
                      "negotiation", "won", "lost"
                    ].map(stage => (

                      <span
                        key={stage}
                        className={
                          stage === opportunity.stage
                            ? "current"
                            : ""
                        }
                      >
                        {label(stage)}
                      </span>

                    ))}

                  </div>

                  {(transitions[opportunity.stage] ?? []).length > 0 && (

                    <form
                      onSubmit={event =>
                        submit(
                          event,
                          `/opportunities/lead/${lead.id}/stage`,
                          "PATCH",
                          form => ({
                            stage: nextStage,
                            reason: formValue(form, "reason"),
                            actual_value:
                              nextStage === "won"
                                ? formValue(form, "actual")
                                : null
                          })
                        )
                      }
                    >

                      <fieldset disabled={busy}>

                        <label>Next stage</label>

                        <select
                          value={nextStage}
                          required
                          onChange={event =>
                            setNextStage(event.target.value)
                          }
                        >

                          <option value="">
                            Select next stage
                          </option>

                          {(transitions[opportunity.stage] ?? [])
                            .filter(stage =>
                              consentGranted ||
                              stage === "lost"
                            )
                            .map(stage => (
                              <option key={stage} value={stage}>
                                {label(stage)}
                              </option>
                            ))}

                        </select>

                        <label>Reason for stage change</label>

                        <textarea
                          name="reason"
                          minLength={5}
                          maxLength={500}
                          required
                        />

                        {nextStage === "won" && (

                          <>

                            <label>Actual sale value (INR)</label>

                            <input
                              name="actual"
                              type="number"
                              step="0.01"
                              min="0"
                              required
                            />

                          </>

                        )}

                        <button>Update sales stage</button>

                      </fieldset>

                    </form>

                  )}

                </article>

              )}

            </>

          )}


          {/* FOLLOW-UP TASK MANAGEMENT */}

          {data && tab === "followups" && (

            <>

              <form
                className="crm-card"
                onSubmit={event =>
                  submit(
                    event,
                    `/follow-ups/lead/${lead.id}`,
                    "POST",
                    form => ({
                      title: formValue(form, "title"),
                      description:
                        formValue(form, "description"),
                      task_type: formValue(form, "type"),
                      due_at: new Date(
                        formValue(form, "due")
                      ).toISOString()
                    })
                  )
                }
              >

                <h3>Schedule follow-up</h3>

                <fieldset disabled={busy || !isActive}>

                  <label>Task title</label>

                  <input
                    name="title"
                    required
                    minLength={3}
                    maxLength={200}
                  />

                  <label>Task type</label>

                  <select name="type">

                    {taskTypes
                      .filter(type =>
                        consentGranted ||
                        type === "internal_review"
                      )
                      .map(type => (
                        <option key={type} value={type}>
                          {label(type)}
                        </option>
                      ))}

                  </select>

                  <label>Deadline (local time)</label>

                  <input
                    name="due"
                    type="datetime-local"
                    required
                  />

                  <label>Description</label>

                  <textarea
                    name="description"
                    maxLength={2000}
                  />

                  <button>Schedule task</button>

                </fieldset>

              </form>

              <h3>Customer tasks</h3>

              {data.tasks.length === 0 && (
                <p>No tasks scheduled.</p>
              )}

              {data.tasks.map(task => (

                <article className="crm-card" key={task.id}>

                  <h4>{task.title}</h4>

                  <span className={`crm-timing ${task.timing}`}>
                    {label(task.timing)}
                  </span>

                  <p>
                    {new Date(task.due_at).toLocaleString()}
                  </p>

                  <p>{task.description}</p>

                  {task.blocked_reason && (
                    <p className="crm-error">
                      {task.blocked_reason}
                    </p>
                  )}

                  {task.status === "pending" && (

                    <form
                      onSubmit={event =>
                        submit(
                          event,
                          `/follow-ups/${task.id}/resolve`,
                          "PATCH",
                          form => ({
                            status: formValue(form, "status"),
                            reason: formValue(form, "reason")
                          })
                        )
                      }
                    >

                      <fieldset disabled={busy}>

                        <select name="status">

                          {!task.blocked_reason && (
                            <option value="completed">
                              Complete
                            </option>
                          )}

                          <option value="cancelled">
                            Cancel
                          </option>

                        </select>

                        <input
                          name="reason"
                          placeholder="Resolution note"
                          required
                          minLength={3}
                          maxLength={500}
                        />

                        <button>Save task status</button>

                      </fieldset>

                    </form>

                  )}

                </article>

              ))}

            </>

          )}


          {/* CALENDAR AGENDA */}

          {data && tab === "calendar" && (

            <div className="crm-card">

              <h3>Scheduled customer agenda</h3>

              <p>
                {pendingTasks.length} pending tasks
              </p>

              {pendingTasks.length === 0 && (
                <p>No scheduled follow-ups.</p>
              )}

              {[...pendingTasks]
                .sort((a, b) =>
                  new Date(a.due_at).getTime() -
                  new Date(b.due_at).getTime()
                )
                .map(task => (

                  <article
                    className="crm-timeline"
                    key={task.id}
                  >

                    <small>
                      {new Date(task.due_at).toLocaleString()}
                    </small>

                    <h4>{task.title}</h4>

                    <span className={`crm-timing ${task.timing}`}>
                      {label(task.timing)}
                    </span>

                    {task.blocked_reason && (
                      <p className="crm-error">
                        {task.blocked_reason}
                      </p>
                    )}

                  </article>

                ))}

            </div>

          )}

        </div>

      )}

    </section>
  );
}