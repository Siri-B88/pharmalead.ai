from models import Notification, Representative, User


def notify_assignment(db, lead, representative_id):

    recipient = db.query(User).join(
        Representative,
        Representative.user_id == User.id
    ).filter(
        Representative.id == representative_id,
        User.organization_id == lead.organization_id,
        User.role == "representative",
        User.is_active.is_(True)
    ).first()

    if recipient is None:
        raise ValueError(
            "Valid notification recipient not found"
        )

    notification = Notification(

        organization_id=lead.organization_id,

        recipient_user_id=recipient.id,

        lead_id=lead.id,

        notification_type="lead_assigned",

        title="New lead assigned",

        message=(
            f"{lead.company_name} has been assigned to you. "
            f"Priority: {lead.priority or 'pending'}. "
            f"Qualification score: {lead.qualification_score}/100."
        )

    )

    db.add(notification)

    return notification