import { useEffect, useState } from "react";
import { api } from "../services/api";
import "./SalesAnalytics.css";

type Metrics = {
  total: number;
  qualified: number;
  unqualified: number;
  needs_review: number;
  not_scored: number;
  assigned: number;
  pending_assignment: number;
  converted: number;
  lost: number;
  qualification_rate: number;
  lead_conversion_rate: number;
};

type Representative = {
  representative_id: number;
  name: string;
  territory: string;
  is_active: boolean;
  is_available: boolean;
  total_assigned: number;
  active_workload: number;
  max_workload: number;
  available_capacity: number;
  workload_percentage: number;
  converted: number;
  lost: number;
  conversion_rate: number;
};

type Analytics = {
  lead_summary: Metrics;

  priority_distribution: Record<string, number>;

  opportunity_summary: {
    total_opportunities: number;
    active_opportunities: number;
    won: number;
    lost: number;
    conversion_rate: number;
    pipeline: Record<string, number>;
  };

  revenue: {
    currency: string;
    pipeline_value: string;
    won_revenue: string;
  }[];

  source_performance: (Metrics & {
    source: string;
  })[];

  territory_performance: (Metrics & {
    city: string;
    state: string;
  })[];

  representative_performance: Representative[];

  timing: {
    average_assignment_hours: number | null;
    assignment_samples: number;
    average_conversion_days: number | null;
    conversion_samples: number;
  };
};

function formatMoney(
  value: string,
  currency: string
) {
  return Number(value).toLocaleString("en-IN", {
    style: "currency",
    currency
  });
}

function MetricCard({
  title,
  value
}: {
  title: string;
  value: string | number;
}) {

  return (
    <article className="sales-metric">
      <small>{title}</small>
      <h2>{value}</h2>
    </article>
  );
}

function DataTable({
  headers,
  rows
}: {
  headers: string[];
  rows: (string | number)[][];
}) {

  return (

    <div className="sales-table-wrapper">

      <table className="sales-table">

        <thead>
          <tr>
            {headers.map(header => (
              <th key={header}>{header}</th>
            ))}
          </tr>
        </thead>

        <tbody>

          {rows.length === 0 && (
            <tr>
              <td colSpan={headers.length}>
                No records available.
              </td>
            </tr>
          )}

          {rows.map((row, index) => (

            <tr key={index}>

              {row.map((cell, column) => (
                <td key={column}>{cell}</td>
              ))}

            </tr>

          ))}

        </tbody>

      </table>

    </div>
  );
}

function Distribution({
  values
}: {
  values: Record<string, number>;
}) {

  const maximum = Math.max(
    1,
    ...Object.values(values)
  );

  return (

    <div className="sales-distribution">

      {Object.entries(values).map(([name, count]) => (

        <div className="sales-bar-row" key={name}>

          <span>{name}</span>

          <div className="sales-bar-track">

            <div
              className={`sales-bar ${name}`}
              style={{
                width: `${count / maximum * 100}%`
              }}
            />

          </div>

          <strong>{count}</strong>

        </div>

      ))}

    </div>
  );
}


export default function SalesAnalytics({
  token
}: {
  token: string;
}) {

  const [data, setData] =
    useState<Analytics | null>(null);

  const [loading, setLoading] =
    useState(true);

  const [error, setError] =
    useState("");

  const [refresh, setRefresh] =
    useState(0);


  useEffect(() => {

    const controller = new AbortController();

    setLoading(true);
    setError("");
    setData(null);

    api<Analytics>(
      "/analytics/manager",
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
              : "Unable to load analytics"
          );
        }

      })
      .finally(() => {

        if (!controller.signal.aborted) {
          setLoading(false);
        }

      });

    return () => controller.abort();

  }, [token, refresh]);


  return (

    <section className="sales-analytics">

      <div className="sales-heading">

        <div>
          <h2>Sales Performance Analytics</h2>
          <p>Organization-wide business intelligence</p>
        </div>

        <button
          disabled={loading}
          onClick={() =>
            setRefresh(value => value + 1)
          }
        >
          Refresh Analytics
        </button>

      </div>

      {loading && <p>Loading analytics...</p>}

      {error && (
        <p className="sales-error">{error}</p>
      )}

      {data && (

        <>

          {/* LEAD METRICS */}

          <div className="sales-grid">

            <MetricCard
              title="Total Leads"
              value={data.lead_summary.total}
            />

            <MetricCard
              title="Qualified Leads"
              value={data.lead_summary.qualified}
            />

            <MetricCard
              title="Unqualified Leads"
              value={data.lead_summary.unqualified}
            />

            <MetricCard
              title="Needs Review"
              value={data.lead_summary.needs_review}
            />

            <MetricCard
              title="Not Yet Scored"
              value={data.lead_summary.not_scored}
            />

            <MetricCard
              title="Pending Assignment"
              value={
                data.lead_summary.pending_assignment
              }
            />

            <MetricCard
              title="Active Opportunities"
              value={
                data.opportunity_summary
                  .active_opportunities
              }
            />

            <MetricCard
              title="Lead Conversion Rate"
              value={
                `${data.lead_summary.lead_conversion_rate}%`
              }
            />

            <MetricCard
              title="Closed Opportunity Win Rate"
              value={
                data.opportunity_summary.won +
                data.opportunity_summary.lost === 0
                  ? "N/A"
                  : `${data.opportunity_summary.conversion_rate}%`
              }
            />

            <MetricCard
              title="Average Initial Assignment Time"
              value={
                data.timing.average_assignment_hours === null
                  ? "N/A"
                  : `${data.timing.average_assignment_hours} hrs`
              }
            />

            <MetricCard
              title="Average Opportunity Conversion Time"
              value={
                data.timing.average_conversion_days === null
                  ? "N/A"
                  : `${data.timing.average_conversion_days} days`
              }
            />

          </div>

          <p className="sales-caption">
            Assignment timing samples:
            {" "}{data.timing.assignment_samples}.
            Conversion timing samples:
            {" "}{data.timing.conversion_samples}.
          </p>


          {/* REVENUE */}

          <h3>Revenue Performance</h3>

          {data.revenue.length === 0 && (
            <p>No opportunity revenue recorded yet.</p>
          )}

          <div className="sales-grid">

            {data.revenue.map(item => (

              <article
                className="sales-metric"
                key={item.currency}
              >

                <small>
                  Open pipeline ({item.currency})
                </small>

                <h2>
                  {formatMoney(
                    item.pipeline_value,
                    item.currency
                  )}
                </h2>

                <small>Won revenue</small>

                <h2>
                  {formatMoney(
                    item.won_revenue,
                    item.currency
                  )}
                </h2>

              </article>

            ))}

          </div>


          {/* CHARTS */}

          <div className="sales-chart-grid">

            <article className="sales-panel">

              <h3>Opportunity Pipeline</h3>

              <Distribution
                values={
                  data.opportunity_summary.pipeline
                }
              />

            </article>

            <article className="sales-panel">

              <h3>Lead Priority Distribution</h3>

              <Distribution
                values={data.priority_distribution}
              />

            </article>

          </div>


          {/* REPRESENTATIVES */}

          <article className="sales-panel">

            <h3>Representative Performance</h3>

            <DataTable

              headers={[
                "Representative",
                "Territory",
                "Assigned",
                "Active workload",
                "Available capacity",
                "Utilization",
                "Converted",
                "Win rate",
                "Availability"
              ]}

              rows={
                data.representative_performance.map(rep => [

                  rep.name,

                  rep.territory,

                  rep.total_assigned,

                  `${rep.active_workload}/${rep.max_workload}`,

                  rep.available_capacity,

                  `${rep.workload_percentage}%`,

                  rep.converted,

                  rep.converted + rep.lost === 0
                    ? "N/A"
                    : `${rep.conversion_rate}%`,

                  !rep.is_active
                    ? "Inactive"
                    : rep.is_available
                      ? "Available"
                      : "Unavailable"

                ])
              }

            />

          </article>


          {/* SOURCE EFFECTIVENESS */}

          <article className="sales-panel">

            <h3>Lead Source Effectiveness</h3>

            <DataTable

              headers={[
                "Source",
                "Total Leads",
                "Qualified",
                "Qualification Rate",
                "Converted",
                "Conversion Rate"
              ]}

              rows={
                data.source_performance.map(source => [

                  source.source,

                  source.total,

                  source.qualified,

                  `${source.qualification_rate}%`,

                  source.converted,

                  `${source.lead_conversion_rate}%`

                ])
              }

            />

          </article>


          {/* GEOGRAPHY */}

          <article className="sales-panel">

            <h3>Geographical Performance</h3>

            <DataTable

              headers={[
                "City",
                "State",
                "Total Leads",
                "Qualified",
                "Pending Assignment",
                "Converted",
                "Conversion Rate"
              ]}

              rows={
                data.territory_performance.map(item => [

                  item.city,

                  item.state,

                  item.total,

                  item.qualified,

                  item.pending_assignment,

                  item.converted,

                  `${item.lead_conversion_rate}%`

                ])
              }

            />

          </article>

        </>

      )}

    </section>
  );
}