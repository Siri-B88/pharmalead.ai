import { useEffect, useState } from "react";
import { api } from "../services/api";
import "./OpportunityRisks.css";

type Risk = {
  opportunity_id: number;
  lead_id: number;
  company_name: string;
  title: string;
  stage: string;
  expected_value: string;
  currency: string;
  risk_score: number;
  risk_level: string;
  consent_status: string;
  contact_allowed: boolean;
  overdue_tasks: number;

  risk_factors: {
    code: string;
    description: string;
    points: number;
  }[];

  recommendations: string[];
};

type RiskResponse = {
  total_opportunities: number;
  attention_required: number;
  summary: Record<string, number>;
  opportunities: Risk[];
};

export default function OpportunityRisks({
  token
}: {
  token: string;
}) {

  const [data, setData] =
    useState<RiskResponse | null>(null);

  const [loading, setLoading] =
    useState(true);

  const [error, setError] =
    useState("");

  const [refresh, setRefresh] =
    useState(0);

  const [page, setPage] =
    useState(0);

  const pageSize = 50;


  useEffect(() => {

    const controller = new AbortController();

    setLoading(true);
    setError("");
    setData(null);

    api<RiskResponse>(
      `/risks/opportunities?skip=${
        page * pageSize
      }&limit=${pageSize}`,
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
              : "Unable to load opportunity risks"
          );

        }

      })
      .finally(() => {

        if (!controller.signal.aborted) {
          setLoading(false);
        }

      });

    return () => controller.abort();

  }, [token, refresh, page]);


  return (

    <section className="risk-workspace">

      <div className="risk-heading">

        <div>
          <h2>Opportunity Risk Intelligence</h2>
          <p>Explainable business risk monitoring</p>
        </div>

        <button
          disabled={loading}
          onClick={() => {
            setPage(0);
            setRefresh(value => value + 1);
          }}
        >
          Refresh Risks
        </button>

      </div>

      {loading && <p>Analyzing opportunities...</p>}

      {error && (
        <p className="risk-error">{error}</p>
      )}

      {data && (

        <>

          <div className="risk-grid">

            {["critical", "high", "medium", "low"]
              .map(level => (

                <article
                  key={level}
                  className={`risk-metric ${level}`}
                >

                  <small>{level} risk</small>

                  <h2>
                    {data.summary[level] ?? 0}
                  </h2>

                </article>

              ))}

          </div>

          <p>
            {data.attention_required} opportunities
            require high-priority attention.
          </p>

          {data.total_opportunities === 0 && (
            <p>No active opportunities available.</p>
          )}

          {data.opportunities.map(item => (

            <article
              className="risk-card"
              key={item.opportunity_id}
            >

              <div className="risk-heading">

                <div>
                  <h3>{item.company_name}</h3>
                  <p>{item.title}</p>
                </div>

                <strong
                  className={`risk-text ${item.risk_level}`}
                >
                  {item.risk_score}/100
                </strong>

              </div>

              <div className="risk-track">

                <div
                  className={`risk-fill ${item.risk_level}`}
                  style={{
                    width: `${item.risk_score}%`
                  }}
                />

              </div>

              <p>
                Risk level: {item.risk_level}
                {" | "}
                Stage: {item.stage}
              </p>

              <p>
                Expected value:{" "}
                {Number(item.expected_value)
                  .toLocaleString("en-IN", {
                    style: "currency",
                    currency: item.currency
                  })}
              </p>

              <p>
                Overdue tasks: {item.overdue_tasks}
              </p>

              {!item.contact_allowed && (

                <p className="risk-error">
                  Customer contact restricted.
                  Review documented consent.
                </p>

              )}

              <details>

                <summary>Risk explanation</summary>

                {item.risk_factors.length === 0 && (
                  <p>No configured risk factors detected.</p>
                )}

                <ul>

                  {item.risk_factors.map(factor => (

                    <li key={factor.code}>
                      {factor.description}
                      {" — +"}{factor.points} points
                    </li>

                  ))}

                </ul>

                <h4>Recommended next actions</h4>

                <ul>

                  {item.recommendations.map(action => (

                    <li key={action}>
                      {action}
                    </li>

                  ))}

                </ul>

              </details>

            </article>

          ))}

          <div className="risk-heading">

            <button
              disabled={page === 0 || loading}
              onClick={() =>
                setPage(value => value - 1)
              }
            >
              Previous
            </button>

            <span>Page {page + 1}</span>

            <button
              disabled={
                loading ||
                (page + 1) * pageSize >=
                  data.total_opportunities
              }
              onClick={() =>
                setPage(value => value + 1)
              }
            >
              Next
            </button>

          </div>

          <small>
            Rule-based risk assessment.
            Not an ML conversion probability.
          </small>

        </>

      )}

    </section>
  );
}
