from fastapi import HTTPException


SALES_TASKS = {

    "summary": (
        "Summarize the customer, qualification, "
        "product interests and current sales status. "
        "Identify any missing information."
    ),

    "email_draft": (
        "Draft a short professional business email "
        "based on the customer's recorded product interests. "
        "Include a subject and email body. "
        "Do not invent names, prices, product claims "
        "or previous conversations. "
        "Use placeholders for missing information."
    ),

    "meeting_brief": (
        "Prepare a meeting brief containing customer background, "
        "meeting objectives, three discussion points "
        "and two questions to clarify requirements."
    ),

    "next_best_action": (
        "Recommend the most appropriate next business action "
        "based on qualification, opportunity stage, "
        "consent and pending follow-ups. Explain why."
    ),

    "followup_review": (
        "Review pending and overdue follow-ups. "
        "Recommend two appropriate actions. "
        "Do not claim that any task has been scheduled."
    ),

    "internal_review": (
        "Identify missing information and business concerns. "
        "Recommend internal review activities only."
    )

}


CONTACT_TASKS = {
    "email_draft",
    "meeting_brief"
}


def build_sales_prompt(action, context):

    if action not in SALES_TASKS:

        raise HTTPException(
            status_code=422,
            detail="Unsupported Sales Copilot action"
        )

    lead = context["lead"]

    contact_allowed = lead["contact_allowed"]

    # Enforce consent before invoking the LLM.

    if action in CONTACT_TASKS and not contact_allowed:

        raise HTTPException(
            status_code=409,
            detail=(
                "Customer contact is restricted. "
                "Review documented consent and lead status."
            )
        )

    prompt = SALES_TASKS[action]

    if not contact_allowed:

        prompt += (
            " Customer contact is restricted. "
            "Recommend internal review actions only. "
            "Do not recommend calls, emails or meetings."
        )

    prompt += (
        " Use only the supplied business context. "
        "Identify unknown information. "
        "Do not make medical or pharmaceutical efficacy claims. "
        "Maximum 120 words. "
        "Human review is required."
    )

    return prompt