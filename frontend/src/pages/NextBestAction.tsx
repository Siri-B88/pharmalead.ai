import { useEffect, useState } from "react";
import { Lightbulb } from "lucide-react";
import { api } from "../services/api";

import "./SalesCopilot.css";


type Recommendation = {
  company_name: string;
  recommended_action: string;
  urgency: string;
  reason: string;
  risk_score: number | null;
  overdue_tasks: number;
  contact_allowed: boolean;
};

type Props = {
  token: string;
  leadId: number;
};


export default function NextBestAction({
  token,
  leadId
}: Props) {

  const [data, setData] =
    useState<Recommendation | null>(null);

  const [loading, setLoading] =
    useState(true);

  const [error, setError] =
    useState("");

  const [refresh, setRefresh] =
    useState(0);


  useEffect(() => {

    const controller = new AbortController();

    setLoading(true);
    setData(null);
    setError("");

    api<Recommendation>(
      `/ai/next-best-action/${leadId}`,
      "GET",
      undefined,
      token,
      controller.signal
    )
      .then(result => {

        if (!controller.signal.aborted) {
          setData(result);
        }

      })
      .catch(err => {

        if (!controller.signal.aborted) {
          setError(
            err instanceof Error
              ? err.message
              : "Unable to load recommendation"
          );
        }

      })
      .finally(() => {

        if (!controller.signal.aborted) {
          setLoading(false);
        }

      });

    return () => controller.abort();

  }, [token, leadId, refresh]);


  return (

    <article className="copilot-result">

      <div className="copilot-heading">

        <Lightbulb size={30}/>

        <div>
          <h3>Intelligent Next Best Action</h3>
          <p>Instant rule-based recommendation</p>
        </div>

      </div>

      {loading && <p>Evaluating customer...</p>}

      {error && (
        <p className="copilot-error">{error}</p>
      )}

      {data && (

        <>

          <p>
            Customer: {data.company_name}
          </p>

          <p
            style={{
              color:
                data.urgency === "critical"
                  ? "#dc2626"
                  : data.urgency === "high"
                    ? "#d97706"
                    : "#0f766e",

              fontWeight: 600,

              textTransform: "uppercase"
            }}
          >
            {data.urgency} priority
          </p>

          <h3>{data.recommended_action}</h3>

          <p>{data.reason}</p>

          <p>
            Overdue tasks: {data.overdue_tasks}
          </p>

          <p>
            Opportunity risk:
            {" "}
            {data.risk_score === null
              ? "Not applicable"
              : `${data.risk_score}/100`}
          </p>

          {!data.contact_allowed && (

            <p className="copilot-warning">
              Customer contact is restricted.
            </p>

          )}

          <small>
            Recommendation only.
            Human review is required.
          </small>

        </>

      )}

      <br/>

      <button
        disabled={loading}
        onClick={() =>
          setRefresh(value => value + 1)
        }
      >
        Refresh Recommendation
      </button>

    </article>

  );
}