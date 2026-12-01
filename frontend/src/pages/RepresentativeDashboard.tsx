import {
  MapPin,
  BriefcaseBusiness,
  Users,
  UserCheck,
  UserRound
} from "lucide-react";

export interface RepresentativeProfile {
  id: number;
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
  profile: RepresentativeProfile;
}

export default function RepresentativeDashboard({
  profile
}: Props) {

  const stats = [
    {
      title: "Territory",
      value: profile.territory,
      icon: MapPin,
      color: "purple"
    },
    {
      title: "Specialization",
      value: profile.specialization,
      icon: BriefcaseBusiness,
      color: "blue"
    },
    {
      title: "Maximum Lead Capacity",
      value: profile.max_workload,
      icon: Users,
      color: "teal"
    },
    {
      title: "Availability",
      value: profile.is_available
        ? "Available"
        : "Unavailable",
      icon: UserCheck,
      color: profile.is_available
        ? "green"
        : "orange"
    }
  ];

  return (

    <div className="admin-overview">

      <div className="admin-banner">
        <UserRound size={36} />

        <div>
          <h2>My Sales Workspace</h2>

          <p>
            Manage your customers, follow-ups
            and business opportunities.
          </p>
        </div>
      </div>

      <div className="stats-grid">

        {stats.map(stat => {

          const Icon = stat.icon;

          return (

            <div className="stat-card" key={stat.title}>

              <div className={`stat-icon ${stat.color}`}>
                <Icon size={23} />
              </div>

              <p>{stat.title}</p>

              <h2 className="rep-stat-value">
                {stat.value}
              </h2>

            </div>
          );
        })}

      </div>

      <section className="admin-section">

        <h2>Professional Profile</h2>

        <div className="form-grid">

          <div>
            <p className="profile-label">Full Name</p>
            <strong>{profile.full_name}</strong>
          </div>

          <div>
            <p className="profile-label">Email</p>
            <strong>{profile.email}</strong>
          </div>

          <div>
            <p className="profile-label">Experience</p>
            <strong>
              {profile.experience_years} years
            </strong>
          </div>

          <div>
            <p className="profile-label">Territory</p>
            <strong>{profile.territory}</strong>
          </div>

        </div>

        <h3>Product Expertise</h3>

        <div className="expertise-tags">

          {profile.product_expertise.map((item, i) => (
            <span className="expertise-tag" key={i}>
              {item}
            </span>
          ))}

          {profile.product_expertise.length === 0 && (
            <p>No product expertise recorded.</p>
          )}

        </div>

        <h3>Customer Segments</h3>

        <div className="expertise-tags">

          {profile.customer_segments.map((item, i) => (
            <span className="expertise-tag" key={i}>
              {item}
            </span>
          ))}

          {profile.customer_segments.length === 0 && (
            <p>No customer segments recorded.</p>
          )}

        </div>

      </section>

      <section className="admin-section">

        <h2>My Assigned Leads</h2>

        <p className="muted">
          Lead management and intelligent assignment
          will be available in upcoming modules.
        </p>

      </section>

    </div>
  );
}