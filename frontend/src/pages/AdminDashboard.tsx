import {
  Building2,
  Users,
  BriefcaseBusiness,
  UserRound,
  ShieldCheck,
  CheckCircle2
} from "lucide-react";

interface Organization {
  id: number;
  name: string;
  is_active: boolean;
}

export interface AdminOverview {
  total_organizations: number;
  active_organizations: number;
  total_users: number;
  total_managers: number;
  total_representatives: number;
  recent_organizations: Organization[];
}

interface Props {
  overview: AdminOverview;
}

export default function AdminDashboard({
  overview
}: Props) {

  const stats = [
    {
      title: "Total Organizations",
      value: overview.total_organizations,
      icon: Building2,
      color: "teal"
    },
    {
      title: "Active Organizations",
      value: overview.active_organizations,
      icon: CheckCircle2,
      color: "green"
    },
    {
      title: "Total Users",
      value: overview.total_users,
      icon: Users,
      color: "blue"
    },
    {
      title: "Sales Managers",
      value: overview.total_managers,
      icon: BriefcaseBusiness,
      color: "purple"
    },
    {
      title: "Sales Representatives",
      value: overview.total_representatives,
      icon: UserRound,
      color: "orange"
    }
  ];

  return (

    <div className="admin-overview">

      <div className="admin-banner">
        <ShieldCheck size={32} />

        <div>
          <h2>Platform Administration</h2>
          <p>
            Manage and monitor your PharmaLead AI
            platform from one workspace.
          </p>
        </div>
      </div>

      <div className="stats-grid">

        {stats.map(stat => {

          const Icon = stat.icon;

          return (

            <div
              className="stat-card"
              key={stat.title}
            >

              <div
                className={`stat-icon ${stat.color}`}
              >
                <Icon size={23} />
              </div>

              <p>{stat.title}</p>

              <h2>{stat.value}</h2>

            </div>
          );
        })}

      </div>

      <section className="admin-section">

        <h2>Recent Organizations</h2>

        <p className="muted">
          Latest registered pharmaceutical companies
        </p>

        <div className="table-wrapper">

          <table className="data-table">

            <thead>
              <tr>
                <th>ID</th>
                <th>Organization</th>
                <th>Status</th>
              </tr>
            </thead>

            <tbody>

              {overview.recent_organizations.map(org => (

                <tr key={org.id}>

                  <td>#{org.id}</td>

                  <td>{org.name}</td>

                  <td>
                    <span
                      className={
                        org.is_active
                          ? "status-active"
                          : "status-inactive"
                      }
                    >
                      {org.is_active
                        ? "Active"
                        : "Inactive"}
                    </span>
                  </td>

                </tr>

              ))}

              {overview.recent_organizations.length === 0 && (
                <tr>
                  <td colSpan={3}>
                    No organizations registered yet.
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