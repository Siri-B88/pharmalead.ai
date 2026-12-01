import { useEffect, useState } from "react";
import {
  Bot,
  FileText,
  Mail,
  CalendarDays,
  Lightbulb,
  ClipboardList,
  Search
} from "lucide-react";
import NextBestAction from "./NextBestAction";
import { api } from "../services/api";

import "./SalesCopilot.css";


type Lead = {
  id: number;
  company_name: string;
};

type LeadContext = {
  lead: {
    id: number;
    company: string;
    status: string;
    consent_status: string;
    contact_allowed: boolean;
    qualification_score: number | null;
    priority: string | null;
  };
};

type AIResponse = {
  company_name: string;
  action: string;
  content: string;
  model: string;
  response_time_ms: number;
  truncated: boolean;
  human_review_required: boolean;
};

type Props = {
  token: string;
  role: "manager" | "representative";
};

const actions = [

  {
    key: "summary",
    title: "Customer Summary",
    icon: FileText,
    requiresConsent: false
  },

  {
    key: "email_draft",
    title: "Draft Email",
    icon: Mail,
    requiresConsent: true
  },

  {
    key: "meeting_brief",
    title: "Meeting Brief",
    icon: CalendarDays,
    requiresConsent: true
  },

  {
    key: "next_best_action",
    title: "Next Best Action",
    icon: Lightbulb,
    requiresConsent: false
  },

  {
    key: "followup_review",
    title: "Follow-up Review",
    icon: ClipboardList,
    requiresConsent: false
  },

  {
    key: "internal_review",
    title: "Internal Analysis",
    icon: Search,
    requiresConsent: false
  }

];


export default function SalesCopilot({
  token,
  role
}: Props) {

  const [leads, setLeads] = useState<Lead[]>([]);

  const [leadId, setLeadId] = useState(0);

  const [context, setContext] =
    useState<LeadContext | null>(null);

  const [result, setResult] =
    useState<AIResponse | null>(null);

  const [busy, setBusy] = useState(false);

  const [loading, setLoading] = useState(true);

  const [activeAction, setActiveAction] =
    useState("");

  const [error, setError] = useState("");

  const [refresh, setRefresh] = useState(0);

  const [copied, setCopied] = useState(false);


  // Load authorized customer list.

  useEffect(() => {

    const controller = new AbortController();

    setLoading(true);
    setError("");

    const endpoint = role === "manager"
      ? "/leads/?limit=200"
      : "/assignment/my-leads?limit=200";

    api<Lead[]>(
      endpoint,
      "GET",
      undefined,
      token,
      controller.signal
    )
      .then(data => {

        if (controller.signal.aborted) return;

        setLeads(data);

        setLeadId(previous =>
          data.some(item => item.id === previous)
            ? previous
            : data[0]?.id ?? 0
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

  }, [token, role, refresh]);


  // Load selected customer context.

  useEffect(() => {

    setContext(null);
    setResult(null);

    if (!leadId) return;

    const controller = new AbortController();

    api<LeadContext>(
      `/ai/context/lead/${leadId}`,
      "GET",
      undefined,
      token,
      controller.signal
    )
      .then(data => {

        if (!controller.signal.aborted) {
          setContext(data);
        }

      })
      .catch(err => {

        if (!controller.signal.aborted) {
          setError(err.message);
        }

      });

    return () => controller.abort();

  }, [leadId, token, refresh]);


  // Generate requested AI response.

  async function generate(action: string) {

    if (
      busy ||
      !context ||
      context.lead.id !== leadId
    ) return;

    setBusy(true);
    setError("");
    setResult(null);
    setCopied(false);
    setActiveAction(action);

    try {

      const response = await api<AIResponse>(
        `/ai/sales/lead/${leadId}`,
        "POST",
        { action },
        token
      );

      setResult(response);

    } catch (err) {

      setError(
        err instanceof Error
          ? err.message
          : "AI generation failed"
      );

    } finally {

      setBusy(false);
      setActiveAction("");

    }
  }


  async function copyResponse() {

    if (!result) return;

    try {

      await navigator.clipboard.writeText(
        result.content
      );

      setCopied(true);

    } catch {

      setError(
        "Unable to copy automatically. Select and copy the text manually."
      );

    }
  }


  const currentContext =
    context?.lead.id === leadId
      ? context
      : null;


  return (

    <section className="copilot-workspace">

      <div className="copilot-heading">

        <Bot size={36} />

        <div>
          <h2>AI Sales Copilot</h2>
          <p>
            Database-grounded customer intelligence
          </p>
        </div>

      </div>

      {error && (
        <p className="copilot-error">{error}</p>
      )}

      <label>Select customer</label>

      <div className="copilot-toolbar">

        <select
          disabled={busy || loading}
          value={leadId}
          onChange={event => {

            setContext(null);
            setResult(null);
            setError("");
            setLeadId(Number(event.target.value));

          }}
        >

          <option value={0} disabled>
            Select customer
          </option>

          {leads.map(lead => (

            <option
              key={lead.id}
              value={lead.id}
            >
              {lead.company_name}
            </option>

          ))}

        </select>

        <button
          disabled={busy || loading}
          onClick={() => {

            setContext(null);
            setResult(null);
            setRefresh(value => value + 1);

          }}
        >
          Refresh
        </button>

      </div>

      {loading && <p>Loading customers...</p>}

      {!loading && leads.length === 0 && (
        <p>No accessible customers available.</p>
      )}

      {currentContext && (

        <>
           <NextBestAction
         key={`${leadId}-${refresh}`}
         token={token}
         leadId={leadId}
         />
          <div className="copilot-customer">

            <strong>
              {currentContext.lead.company}
            </strong>

            <p>
              Qualification:
              {" "}
              {currentContext.lead.qualification_score
                ?? "Pending"}
            </p>

            <p>
              Status: {currentContext.lead.status}
            </p>

            <p>
              Consent:
              {" "}
              {currentContext.lead.consent_status}
            </p>

          </div>

          {!currentContext.lead.contact_allowed && (

            <p className="copilot-warning">
              Customer contact restricted.
              Email drafts and meeting briefs are disabled.
            </p>

          )}

          <div className="copilot-actions">

            {actions.map(action => {

              const Icon = action.icon;

              return (

                <button
                  key={action.key}
                  disabled={
                    busy ||
                    loading ||
                    (
                      action.requiresConsent &&
                      !currentContext.lead.contact_allowed
                    )
                  }
                  onClick={() => generate(action.key)}
                >

                  <Icon size={22}/>

                  <span>

                    {activeAction === action.key
                      ? "Generating..."
                      : action.title}

                  </span>

                </button>

              );
            })}

          </div>

        </>

      )}


      {busy && (

        <div className="copilot-loading">

          <span className="copilot-spinner"/>

          <div>

            <strong>Generating AI response...</strong>

            <p>
              Processing the selected customer context
              using the local language model.
            </p>

          </div>

        </div>

      )}


      {result && (

        <article className="copilot-result">

          <div className="copilot-heading">

            <Bot size={26}/>

            <div>

              <strong>PharmaLead AI</strong>

              <p>

                {result.model}

                {" · "}

                {(result.response_time_ms / 1000)
                  .toFixed(1)} seconds

              </p>

            </div>

          </div>

          <h3>{result.company_name}</h3>

          <div className="copilot-content">
            {result.content}
          </div>

          {result.truncated && (

            <p className="copilot-warning">
              Response reached its generation limit.
              Some content may be incomplete.
            </p>

          )}

          <button onClick={copyResponse}>
            {copied ? "Copied" : "Copy Response"}
          </button>

          <p className="copilot-disclaimer">
            AI-generated content may contain errors.
            Verify against business records before use.
            No external action has been executed.
          </p>

        </article>

      )}

    </section>
  );
}