import { useEffect, useState } from "react";
import type { FormEvent } from "react";

import { Plus, Search, Pencil, Eye } from "lucide-react";

import { api, ApiError } from "../services/api";
import type { Session } from "../services/api";

interface Lead {
  id: number;
  company_name: string;
  contact_name: string | null;
  email: string | null;
  phone: string | null;
  customer_type: string;
  city: string | null;
  state: string | null;
  specialty: string | null;
  product_interest: string[];
  estimated_value: string | number | null;
  currency: string;
  purchase_intent: string;
  engagement_level: string;
  source: string;
  consent_status: string;
  notes: string | null;
  status: string;
}

interface Props {
  session: Session;
  onLogout: () => void;
}

const customerTypes = [
  "Hospital",
  "Clinic",
  "Laboratory",
  "Pharmacy",
  "Distributor",
  "HCP",
  "Research Institution",
  "Other"
];

const sources = [
  "manual",
  "website",
  "conference",
  "campaign",
  "field_sales",
  "distributor",
  "webinar",
  "crm",
  "csv",
  "business_card",
  "document"
];

const initialForm = {
  company_name: "",
  contact_name: "",
  email: "",
  phone: "",
  customer_type: "Hospital",
  city: "",
  state: "",
  specialty: "",
  product_interest: "",
  estimated_value: "",
  purchase_intent: "unknown",
  engagement_level: "unknown",
  source: "manual",
  notes: ""
};

const PAGE_SIZE = 50;

function money(value: string | number | null) {
  if (value === null) return "Unknown";

  return new Intl.NumberFormat("en-IN", {
    style: "currency",
    currency: "INR",
    maximumFractionDigits: 2
  }).format(Number(value));
}

export default function LeadsPage({
  session,
  onLogout
}: Props) {

  const [leads, setLeads] = useState<Lead[]>([]);
  const [form, setForm] = useState(initialForm);
  const [showForm, setShowForm] = useState(false);
  const [editing, setEditing] = useState<number | null>(null);
  const [selected, setSelected] = useState<Lead | null>(null);

  const [search, setSearch] = useState("");
  const [customerType, setCustomerType] = useState("");
  const [status, setStatus] = useState("");

  const [page, setPage] = useState(0);
  const [revision, setRevision] = useState(0);

  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  const token = session.token;

  // Load organization leads from FastAPI
  useEffect(() => {

    const controller = new AbortController();

    const params = new URLSearchParams({
      skip: String(page * PAGE_SIZE),
      limit: String(PAGE_SIZE)
    });

    if (search) params.set("search", search);
    if (customerType) params.set("customer_type", customerType);
    if (status) params.set("status", status);

    api<Lead[]>(
      `/leads/?${params.toString()}`,
      "GET",
      undefined,
      token,
      controller.signal
    )
      .then(setLeads)
      .catch(err => {

        if (controller.signal.aborted) return;

        if (err instanceof ApiError && err.status === 401) {
          onLogout();
        } else {
          setLeads([]);
          setError("Unable to load leads.");
        }
      })
      .finally(() => {
        if (!controller.signal.aborted) {
          setLoading(false);
        }
      });

    return () => controller.abort();

  }, [token, search, customerType, status, page, revision, onLogout]);


  function changeField(key: keyof typeof initialForm, value: string) {
    setForm(old => ({
      ...old,
      [key]: value
    }));
  }


  function openCreateForm() {
    setEditing(null);
    setSelected(null);
    setForm(initialForm);
    setError("");
    setSuccess("");
    setShowForm(true);
  }


  function openEditForm(lead: Lead) {

    setEditing(lead.id);
    setSelected(null);
    setError("");
    setSuccess("");

    setForm({
      company_name: lead.company_name,
      contact_name: lead.contact_name ?? "",
      email: lead.email ?? "",
      phone: lead.phone ?? "",
      customer_type: lead.customer_type,
      city: lead.city ?? "",
      state: lead.state ?? "",
      specialty: lead.specialty ?? "",
      product_interest: lead.product_interest.join(", "),
      estimated_value:
        lead.estimated_value === null
          ? ""
          : String(lead.estimated_value),
      purchase_intent: lead.purchase_intent,
      engagement_level: lead.engagement_level,
      source: lead.source,
      notes: lead.notes ?? ""
    });

    setShowForm(true);
  }


  // Create or update a lead
  async function saveLead(e: FormEvent) {

    e.preventDefault();

    setSaving(true);
    setError("");
    setSuccess("");

    const payload = {
      ...form,

      company_name: form.company_name.trim(),
      contact_name: form.contact_name.trim() || null,
      email: form.email.trim() || null,
      phone: form.phone.trim() || null,
      city: form.city.trim() || null,
      state: form.state.trim() || null,
      specialty: form.specialty.trim() || null,

      product_interest: form.product_interest
        .split(",")
        .map(v => v.trim())
        .filter(Boolean),

      estimated_value:
        form.estimated_value === ""
          ? null
          : form.estimated_value,

      currency: "INR",
      notes: form.notes.trim() || null
    };

    try {

      await api<Lead>(
        editing === null
          ? "/leads/"
          : `/leads/${editing}`,

        editing === null ? "POST" : "PUT",

        payload,
        token
      );

      setSuccess(
        editing === null
          ? "Lead created successfully."
          : "Lead updated successfully."
      );

      setShowForm(false);
      setForm(initialForm);
      setEditing(null);
      setSelected(null);

      setLoading(true);
      setPage(0);
      setRevision(old => old + 1);

    } catch (err) {

      if (err instanceof ApiError && err.status === 401) {
        onLogout();
      } else {
        setError(
          err instanceof Error
            ? err.message
            : "Unable to save lead."
        );
      }

    } finally {
      setSaving(false);
    }
  }


  return (

    <div className="admin-overview">

      <div className="admin-banner">
        <div>
          <h2>Lead Management</h2>
          <p>
            Capture and manage pharmaceutical
            business opportunities.
          </p>
        </div>
      </div>

      {error && (
        <div className="error-message" role="alert">
          {error}
        </div>
      )}

      {success && (
        <div className="success-message" role="status">
          {success}
        </div>
      )}

      <section className="admin-section">

        <div className="section-header">

          <h2>Customer Leads</h2>

          <button
            className="primary-button"
            onClick={openCreateForm}
            disabled={saving}
          >
            <Plus size={18} />
            Add Lead
          </button>

        </div>

        {showForm && (

          <form
            className="representative-form"
            onSubmit={saveLead}
          >

            <h3>
              {editing === null ? "Create Lead" : "Edit Lead"}
            </h3>

            <div className="form-grid">

              {([
                ["company_name", "Company Name", "text", 200],
                ["contact_name", "Contact Name", "text", 150],
                ["email", "Business Email", "email", 255],
                ["phone", "Business Phone", "tel", 25],
                ["city", "City", "text", 100],
                ["state", "State", "text", 100],
                ["specialty", "Therapeutic Specialty", "text", 150],
                ["product_interest", "Product Interest", "text", 1000]
              ] as const).map(([key, label, type, max]) => (

                <div className="field" key={key}>
                  <label htmlFor={`lead-${key}`}>
                    {label}
                  </label>

                  <input
                    id={`lead-${key}`}
                    type={type}
                    value={form[key]}
                    maxLength={max}
                    required={key === "company_name"}
                    minLength={
                      key === "company_name" ? 2 : undefined
                    }
                    onChange={e =>
                      changeField(key, e.target.value)
                    }
                  />
                </div>

              ))}

              <div className="field">
                <label>Customer Type</label>

                <select
                  value={form.customer_type}
                  onChange={e =>
                    changeField("customer_type", e.target.value)
                  }
                >
                  {customerTypes.map(type => (
                    <option key={type}>{type}</option>
                  ))}
                </select>
              </div>

              <div className="field">
                <label>Estimated Business Value (₹)</label>

                <input
                  type="number"
                  min="0"
                  step="0.01"
                  max="9999999999999.99"
                  value={form.estimated_value}
                  onChange={e =>
                    changeField("estimated_value", e.target.value)
                  }
                />
              </div>

              {([
                [
                  "purchase_intent",
                  "Purchase Intent",
                  [
                    "unknown",
                    "inquiry",
                    "demo_request",
                    "quotation_request",
                    "ready_to_purchase"
                  ]
                ],
                [
                  "engagement_level",
                  "Engagement Level",
                  ["unknown", "low", "medium", "high"]
                ],
                ["source", "Lead Source", sources]
              ] as const).map(([key, label, options]) => (

                <div className="field" key={key}>

                  <label htmlFor={`lead-${key}`}>
                    {label}
                  </label>

                  <select
                    id={`lead-${key}`}
                    value={form[key]}
                    onChange={e =>
                      changeField(key, e.target.value)
                    }
                  >
                    {options.map(option => (
                      <option key={option} value={option}>
                        {option.replaceAll("_", " ")}
                      </option>
                    ))}
                  </select>

                </div>

              ))}

            </div>

            <div className="field lead-notes">
              <label htmlFor="lead-notes">Business Notes</label>

              <textarea
                id="lead-notes"
                rows={4}
                maxLength={2000}
                value={form.notes}
                onChange={e =>
                  changeField("notes", e.target.value)
                }
              />
            </div>

            <p className="muted">
              Separate multiple products using commas.
              Do not enter private patient information.
            </p>

            <div className="lead-actions">

              <button
                type="submit"
                className="primary-button"
                disabled={saving}
              >
                {saving ? "Saving..." : "Save Lead"}
              </button>

              <button
                type="button"
                className="secondary-button"
                disabled={saving}
                onClick={() => setShowForm(false)}
              >
                Cancel
              </button>

            </div>

          </form>

        )}

        <div className="lead-filters">

          <div className="search-box">
            <Search size={18} />

            <input
              placeholder="Search leads..."
              aria-label="Search leads"
              value={search}
              onChange={e => {
                setLoading(true);
                setError("");
                setPage(0);
                setSearch(e.target.value);
              }}
            />
          </div>

          <select
            aria-label="Filter customer type"
            value={customerType}
            onChange={e => {
              setLoading(true);
              setError("");
              setPage(0);
              setCustomerType(e.target.value);
            }}
          >
            <option value="">All Customer Types</option>

            {customerTypes.map(type => (
              <option key={type}>{type}</option>
            ))}
          </select>

          <select
            aria-label="Filter lead status"
            value={status}
            onChange={e => {
              setLoading(true);
              setError("");
              setPage(0);
              setStatus(e.target.value);
            }}
          >
            <option value="">All Statuses</option>

            {[
              "new", "enriched", "qualified", "unqualified",
              "assigned", "contacted", "opportunity",
              "converted", "lost"
            ].map(item => (
              <option key={item}>{item}</option>
            ))}
          </select>

        </div>

        {loading ? (

          <p>Loading leads...</p>

        ) : (

          <div className="table-wrapper">

            <table className="data-table">

              <thead>
                <tr>
                  <th>Company</th>
                  <th>Type</th>
                  <th>Location</th>
                  <th>Estimated Value</th>
                  <th>Status</th>
                  <th>Action</th>
                </tr>
              </thead>

              <tbody>

                {leads.map(lead => (

                  <tr key={lead.id}>

                    <td>
                      <strong>{lead.company_name}</strong>
                      <br />
                      <small>{lead.contact_name}</small>
                    </td>

                    <td>{lead.customer_type}</td>
                    <td>{lead.city ?? "Unknown"}</td>
                    <td>{money(lead.estimated_value)}</td>

                    <td>
                      <span className="lead-status">
                        {lead.status}
                      </span>
                    </td>

                    <td>
                      <div className="lead-actions">

                        <button
                          className="secondary-button"
                          onClick={() => setSelected(lead)}
                        >
                          <Eye size={16} /> View
                        </button>

                        <button
                          className="secondary-button"
                          disabled={saving || lead.status !== "new"}
                          onClick={() => openEditForm(lead)}
                        >
                          <Pencil size={16} /> Edit
                        </button>

                      </div>
                    </td>

                  </tr>

                ))}

                {leads.length === 0 && (
                  <tr>
                    <td colSpan={6}>
                      No matching leads found.
                    </td>
                  </tr>
                )}

              </tbody>

            </table>

          </div>

        )}

        <div className="lead-pagination">
          <button
            className="secondary-button"
            disabled={loading || page === 0}
            onClick={() => {
              setLoading(true);
              setPage(p => p - 1);
            }}
          >
            Previous
          </button>

          <span>Page {page + 1}</span>

          <button
            className="secondary-button"
            disabled={loading || leads.length < PAGE_SIZE}
            onClick={() => {
              setLoading(true);
              setPage(p => p + 1);
            }}
          >
            Next
          </button>
        </div>

      </section>

      {selected && (

        <section className="admin-section">

          <div className="section-header">
            <h2>{selected.company_name}</h2>

            <button
              className="secondary-button"
              onClick={() => setSelected(null)}
            >
              Close
            </button>
          </div>

          <p>Contact: {selected.contact_name ?? "Unknown"}</p>
          <p>Email: {selected.email ?? "Unknown"}</p>
          <p>Phone: {selected.phone ?? "Unknown"}</p>
          <p>Specialty: {selected.specialty ?? "Unknown"}</p>
          <p>Products: {selected.product_interest.join(", ") || "Unknown"}</p>
          <p>Value: {money(selected.estimated_value)}</p>
          <p>Purchase intent: {selected.purchase_intent}</p>
          <p>Engagement: {selected.engagement_level}</p>
          <p>Source: {selected.source}</p>
          <p>Consent: {selected.consent_status}</p>
          <p>Notes: {selected.notes ?? "None"}</p>

        </section>

      )}

    </div>
  );
}