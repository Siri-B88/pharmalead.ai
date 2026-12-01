import { useEffect, useState } from "react";
import type { FormEvent } from "react";

import {
  Users,
  UserCheck,
  UserMinus,
  MapPin,
  Plus
} from "lucide-react";

import { api, ApiError } from "../services/api";
import type { Session } from "../services/api";

interface Representative {
  id: number;
  user_id: number;
  full_name: string;
  email: string;
  territory: string;
  specialization: string;
  product_expertise: string[];
  customer_segments: string[];
  experience_years: number;
  max_workload: number;
  is_available: boolean;
}

interface Props {
  session: Session;
  onLogout: () => void;
}

const initialForm = {
  full_name: "",
  email: "",
  password: "",
  territory: "",
  specialization: "",
  product_expertise: "",
  customer_segments: "",
  experience_years: 0,
  max_workload: 25
};

export default function ManagerDashboard({
  session,
  onLogout
}: Props) {

  const [reps, setReps] = useState<Representative[]>([]);
  const [showForm, setShowForm] = useState(false);
  const [form, setForm] = useState(initialForm);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);

  const token = session.token;

  useEffect(() => {

    const controller = new AbortController();

    api<Representative[]>(
      "/representatives/",
      "GET",
      undefined,
      token,
      controller.signal
    )
      .then(setReps)
      .catch(err => {
        if (controller.signal.aborted) return;

        if (err instanceof ApiError && err.status === 401) {
          onLogout();
        } else {
          setError("Unable to load representatives.");
        }
      })
      .finally(() => {
        if (!controller.signal.aborted) setLoading(false);
      });

    return () => controller.abort();

  }, [token, onLogout]);


  async function addRepresentative(e: FormEvent) {

    e.preventDefault();
    setError("");
    setSuccess("");
    setSaving(true);

    try {

      const rep = await api<Representative>(
        "/representatives/",
        "POST",
        {
          ...form,
          product_expertise: form.product_expertise
            .split(",")
            .map(v => v.trim())
            .filter(Boolean),

          customer_segments: form.customer_segments
            .split(",")
            .map(v => v.trim())
            .filter(Boolean)
        },
        token
      );

      setReps(old => [...old, rep]);
      setForm(initialForm);
      setShowForm(false);
      setSuccess("Representative created successfully.");

    } catch (err) {

      if (err instanceof ApiError && err.status === 401) {
        onLogout();
      } else {
        setError(
          err instanceof Error
            ? err.message
            : "Creation failed"
        );
      }

    } finally {
      setSaving(false);
    }
  }


  async function toggleAvailability(rep: Representative) {

    setSaving(true);
    setError("");
    setSuccess("");

    try {

      const updated = await api<Representative>(
        `/representatives/${rep.id}/availability`,
        "PATCH",
        {
          is_available: !rep.is_available
        },
        token
      );

      setReps(old =>
        old.map(item =>
          item.id === updated.id ? updated : item
        )
      );

      setSuccess("Availability updated.");

    } catch (err) {

      if (err instanceof ApiError && err.status === 401) {
        onLogout();
      } else {
        setError("Unable to update availability.");
      }

    } finally {
      setSaving(false);
    }
  }


  const available = reps.filter(
    rep => rep.is_available
  ).length;

  const territories = new Set(
    reps.map(rep => rep.territory.trim().toLowerCase())
  ).size;

  const stats = [
    {
      title: "Total Representatives",
      value: reps.length,
      icon: Users,
      color: "blue"
    },
    {
      title: "Available",
      value: available,
      icon: UserCheck,
      color: "green"
    },
    {
      title: "Unavailable",
      value: reps.length - available,
      icon: UserMinus,
      color: "orange"
    },
    {
      title: "Territories",
      value: territories,
      icon: MapPin,
      color: "purple"
    }
  ];

  if (loading) {
    return <p>Loading sales team...</p>;
  }

  return (

    <div className="admin-overview">

      <div className="admin-banner">
        <Users size={32} />

        <div>
          <h2>Sales Team Management</h2>
          <p>
            Manage representatives, territories
            and product expertise.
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

      <div className="stats-grid">

        {stats.map(stat => {

          const Icon = stat.icon;

          return (
            <div className="stat-card" key={stat.title}>

              <div className={`stat-icon ${stat.color}`}>
                <Icon size={23} />
              </div>

              <p>{stat.title}</p>
              <h2>{stat.value}</h2>

            </div>
          );
        })}

      </div>

      <section className="admin-section">

        <div className="section-header">

          <div>
            <h2>Sales Representatives</h2>
            <p className="muted">
              Manage your organization's sales team
            </p>
          </div>

          <button
            className="primary-button"
            onClick={() => {
              setShowForm(!showForm);
              setForm(initialForm);
            }}
            disabled={saving}
          >
            <Plus size={18} />
            {showForm ? "Cancel" : "Add Representative"}
          </button>

        </div>

        {showForm && (

          <form
            className="representative-form"
            onSubmit={addRepresentative}
          >

            <h3>Create Representative Account</h3>

            <div className="form-grid">

              {([
                ["full_name", "Full Name", "text"],
                ["email", "Email Address", "email"],
                ["password", "Initial Password", "password"],
                ["territory", "Territory", "text"],
                ["specialization", "Specialization", "text"],
                ["product_expertise", "Product Expertise", "text"],
                ["customer_segments", "Customer Segments", "text"]
              ] as const).map(([key, label, type]) => (

                <div className="field" key={key}>

                  <label htmlFor={key}>{label}</label>

                  <input
                    id={key}
                    type={type}
                    value={form[key]}
                    minLength={key === "password" ? 12 : undefined}
                    maxLength={key === "password" ? 128 : undefined}
                    autoComplete={key === "password" ? "new-password" : undefined}
                    onChange={e =>
                      setForm(old => ({
                        ...old,
                        [key]: e.target.value
                      }))
                    }
                    required
                  />

                </div>

              ))}

              <div className="field">
                <label htmlFor="experience">Experience (years)</label>

                <input
                  id="experience"
                  type="number"
                  min={0}
                  max={60}
                  value={form.experience_years}
                  onChange={e =>
                    setForm(old => ({
                      ...old,
                      experience_years: Number(e.target.value)
                    }))
                  }
                  required
                />
              </div>

              <div className="field">
                <label htmlFor="workload">Maximum Workload</label>

                <input
                  id="workload"
                  type="number"
                  min={1}
                  max={500}
                  value={form.max_workload}
                  onChange={e =>
                    setForm(old => ({
                      ...old,
                      max_workload: Number(e.target.value)
                    }))
                  }
                  required
                />
              </div>

            </div>

            <p className="muted">
              Separate multiple products and
              customer segments using commas.
            </p>

            <button
              className="primary-button"
              type="submit"
              disabled={saving}
            >
              {saving ? "Creating..." : "Create Representative"}
            </button>

          </form>

        )}

        <div className="table-wrapper">

          <table className="data-table">

            <thead>
              <tr>
                <th>Name</th>
                <th>Territory</th>
                <th>Specialization</th>
                <th>Capacity</th>
                <th>Availability</th>
                <th>Action</th>
              </tr>
            </thead>

            <tbody>

              {reps.map(rep => (

                <tr key={rep.id}>

                  <td>
                    <strong>{rep.full_name}</strong>
                    <br />
                    <small>{rep.email}</small>
                  </td>

                  <td>{rep.territory}</td>

                  <td>{rep.specialization}</td>

                  <td>{rep.max_workload} leads</td>

                  <td>
                    <span className={
                      rep.is_available
                        ? "status-active"
                        : "status-inactive"
                    }>
                      {rep.is_available
                        ? "Available"
                        : "Unavailable"}
                    </span>
                  </td>

                  <td>
                    <button
                      className="secondary-button"
                      onClick={() => toggleAvailability(rep)}
                      disabled={saving}
                    >
                      {rep.is_available
                        ? "Set Unavailable"
                        : "Set Available"}
                    </button>
                  </td>

                </tr>

              ))}

              {reps.length === 0 && (
                <tr>
                  <td colSpan={6}>
                    No representatives loaded.
                    Add your first representative to get started.
                  </td>
                </tr>
              )}

            </tbody>

          </table>

        </div>

      </section>

    </div>
  );
}