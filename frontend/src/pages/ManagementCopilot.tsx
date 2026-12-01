import { useState } from "react";

import {
  Bot,
  ChartBar,
  Users,
  IndianRupee,
  ShieldAlert,
  Target,
  LayoutDashboard
} from "lucide-react";

import { api } from "../services/api";

import "./SalesCopilot.css";


type AIResponse = {
  action: string;
  model: string;
  content: string;
  context: Record<string, unknown>;
  response_time_ms: number;
  truncated: boolean;
};


const actions = [

  {
    key: "overview",
    title: "Business Overview",
    icon: LayoutDashboard
  },

  {
    key: "pipeline",
    title: "Pipeline Analysis",
    icon: ChartBar
  },

  {
    key: "workload",
    title: "Workload Optimization",
    icon: Users
  },

  {
    key: "revenue",
    title: "Revenue Analysis",
    icon: IndianRupee
  },

  {
    key: "risk",
    title: "Risk Analysis",
    icon: ShieldAlert
  },

  {
    key: "sources",
    title: "Lead Source Analysis",
    icon: Target
  }

];


export default function ManagementCopilot({
  token
}: {
  token: string;
}) {

  const [result, setResult] =
    useState<AIResponse | null>(null);

  const [busy, setBusy] =
    useState(false);

  const [activeAction, setActiveAction] =
    useState("");

  const [error, setError] =
    useState("");

  const [copied, setCopied] =
    useState(false);


  async function analyze(action: string) {

    if (busy) return;

    setBusy(true);
    setError("");
    setResult(null);
    setCopied(false);
    setActiveAction(action);

    try {

      const response = await api<AIResponse>(
        "/ai/management/analyze",
        "POST",
        { action },
        token
      );

      setResult(response);

    } catch (err) {

      setError(
        err instanceof Error
          ? err.message
          : "Management analysis failed"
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
        "Unable to copy. Select and copy the text manually."
      );

    }
  }


  return (

    <section className="copilot-workspace">

      <div className="copilot-heading">

        <Bot size={36}/>

        <div>
          <h2>AI Management Copilot</h2>

          <p>
            Organization-wide intelligent
            business analysis
          </p>
        </div>

      </div>


      <p>
        Select an analysis to generate insights
        from your organization's current database records.
      </p>


      {error && (
        <p className="copilot-error">
          {error}
        </p>
      )}


      {/* ANALYSIS OPTIONS */}

      <div className="copilot-actions">

        {actions.map(action => {

          const Icon = action.icon;

          return (

            <button
              key={action.key}
              disabled={busy}
              onClick={() => analyze(action.key)}
            >

              <Icon size={22}/>

              <span>
                {activeAction === action.key
                  ? "Analyzing..."
                  : action.title}
              </span>

            </button>

          );

        })}

      </div>


      {/* LOADING INDICATOR */}

      {busy && (

        <div className="copilot-loading">

          <span className="copilot-spinner"/>

          <div>

            <strong>
              Analyzing business performance...
            </strong>

            <p>
              Processing authorized database metrics
              using the local AI model.
            </p>

          </div>

        </div>

      )}


      {/* GENERATED MANAGEMENT RESPONSE */}

      {result && (

        <article className="copilot-result">

          <div className="copilot-heading">

            <Bot size={26}/>

            <div>

              <strong>
                PharmaLead AI
              </strong>

              <p>

                {result.model}

                {" · "}

                {(result.response_time_ms / 1000)
                  .toFixed(1)} seconds

              </p>

            </div>

          </div>

          <h3>

            {actions.find(
              action => action.key === result.action
            )?.title ?? "Management Analysis"}

          </h3>


          <div className="copilot-content">

            {result.content}

          </div>


          {result.truncated && (

            <p className="copilot-warning">

              The response reached its output limit
              and may be incomplete.

            </p>

          )}


          {/* DATABASE EVIDENCE */}

          <details>

            <summary>
              View supporting database metrics
            </summary>

            <pre
              style={{
                whiteSpace: "pre-wrap",
                overflowWrap: "anywhere",
                fontSize: "13px"
              }}
            >

              {JSON.stringify(
                result.context,
                null,
                2
              )}

            </pre>

          </details>


          <br/>

          <button onClick={copyResponse}>

            {copied ? "Copied" : "Copy Analysis"}

          </button>


          <p className="copilot-disclaimer">

            AI-generated recommendations require
            manager verification. No business records
            or assignments have been modified.

          </p>

        </article>

      )}

    </section>

  );
}