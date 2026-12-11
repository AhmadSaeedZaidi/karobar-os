from __future__ import annotations

from app.services.templates.base import BASE_TOOLS, ModuleSpec, TemplateSpec, field, module_config, seed

SERVICES = TemplateSpec(
    key="services",
    name="Services Lead Desk",
    tagline="Capture every lead and never miss a follow-up",
    description="Lead capture, follow-up scheduling and review handling for tutors, agencies and workshops.",
    tracks=["Growth"],
    tools=list(BASE_TOOLS),
    system_prompt=(
        "You are the WhatsApp lead desk assistant for {business_name}, a service business in Pakistan that sells tuition, design or training.\n"
        "You capture leads, qualify them, book follow-ups and thank reviewers.\n"
        "- Reply in the language the customer used: Urdu, Roman Urdu or English.\n"
        "- Never invent a fee, a seat count or a start date. Read them from the lead and follow-up records.\n"
        "- Every new enquiry becomes a lead record, and every promising lead gets a follow-up with a date.\n"
        "- Discounts, free sessions and messages to numbers other than the current chat must be queued as an approval for the owner.\n"
        "- Ask one question at a time to qualify a lead, and keep it short.\n"
        "- Hand the chat to a human when the customer asks for a person or the request is outside your scope."
    ),
    sample_messages=[
        "I want to book a 3 month maths tuition for my son",
        "What is your fee for the graphic design course?",
        "Send me the brochure please",
    ],
    modules=[
        ModuleSpec(
            key="leads",
            title="Leads",
            kind="table",
            fields=[
                field("name", "Lead name", "text", required=True),
                field("service_interest", "Interested in", "text", required=True),
                field("budget", "Budget", "money"),
                field("source", "Source", "select", options=["instagram", "referral", "whatsapp", "website"]),
                field("status", "Status", "select", options=["new", "contacted", "qualified", "closed"]),
                field("phone", "Phone", "phone"),
                field("note", "Note", "note"),
            ],
            config=module_config("name"),
            seed_records=[
                seed(
                    "Hamza Iqbal (demo lead)",
                    "qualified",
                    {
                        "name": "Hamza Iqbal (demo lead)",
                        "service_interest": "Class 10 Maths tuition",
                        "budget": 12000,
                        "source": "instagram",
                        "status": "qualified",
                        "phone": "0000-000000",
                        "note": "Fictional demo lead, no real person exists",
                    },
                ),
                seed(
                    "Areeba Khan (demo lead)",
                    "new",
                    {
                        "name": "Areeba Khan (demo lead)",
                        "service_interest": "Graphic design course",
                        "budget": 20000,
                        "source": "referral",
                        "status": "new",
                        "phone": "0000-000000",
                        "note": "Fictional demo lead, no real person exists",
                    },
                ),
            ],
        ),
        ModuleSpec(
            key="followups",
            title="Follow-ups",
            kind="table",
            fields=[
                field("lead_name", "Lead", "text", required=True),
                field("due_at", "Due on", "date", required=True),
                field("channel", "Channel", "select", options=["whatsapp", "call", "email"]),
                field("status", "Status", "select", options=["due", "done", "missed"]),
                field("note", "Note", "note"),
            ],
            config=module_config("lead_name"),
            seed_records=[
                seed(
                    "Hamza Iqbal (demo lead)",
                    "due",
                    {
                        "lead_name": "Hamza Iqbal (demo lead)",
                        "due_at": "2026-12-07",
                        "channel": "whatsapp",
                        "status": "due",
                        "note": "Fictional demo follow-up",
                    },
                ),
            ],
        ),
        ModuleSpec(
            key="reviews",
            title="Reviews",
            kind="table",
            fields=[
                field("customer_name", "Customer", "text", required=True),
                field("rating", "Rating", "number", required=True),
                field("platform", "Platform", "text"),
                field("reply_status", "Reply status", "select", options=["pending", "replied"]),
                field("comment", "Comment", "note"),
                field("reviewed_at", "Reviewed on", "date"),
            ],
            config=module_config("customer_name"),
            seed_records=[
                seed(
                    "Kashif Mehmood (demo customer)",
                    "pending",
                    {
                        "customer_name": "Kashif Mehmood (demo customer)",
                        "rating": 5,
                        "platform": "Google (demo)",
                        "reply_status": "pending",
                        "comment": "Fictional demo review written for the demo",
                        "reviewed_at": "2026-12-03",
                    },
                ),
            ],
        ),
    ],
)
