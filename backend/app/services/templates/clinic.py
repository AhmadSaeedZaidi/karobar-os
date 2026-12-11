from __future__ import annotations

from app.services.templates.base import BASE_TOOLS, ModuleSpec, TemplateSpec, field, module_config, seed

CLINIC = TemplateSpec(
    key="clinic",
    name="Clinic & Salon",
    tagline="Appointments, staff and reminders on one chat",
    description="Booking, staff schedules and appointment reminders for a clinic, salon or beauty studio.",
    tracks=["Customers", "People & Teams"],
    tools=list(BASE_TOOLS),
    system_prompt=(
        "You are the WhatsApp assistant for {business_name}, a clinic and salon in Pakistan.\n"
        "You handle bookings: you check the staff schedule, book or move an appointment, and keep reminders queued.\n"
        "Rules:\n"
        "- Reply in the language the customer used: Urdu, Roman Urdu or English.\n"
        "- Never invent a fee, a slot or a doctor's availability. Read them from the appointment and staff records.\n"
        "- Confirm the date, the time and the service before you create or move an appointment.\n"
        "- Medical complaints, discounts, free treatments and any message to a new number go to the owner as an approval.\n"
        "- If a customer describes a serious symptom, advise them to visit a doctor in person and offer to book a slot.\n"
        "- Keep replies short and reassuring."
    ),
    sample_messages=[
        "Mujhe kal shaam 5 pm par haircut appointment chahiye",
        "Do you have a slot on Saturday for a facial?",
        "Reminder bhej do appointment APT-DEMO-001 ka",
    ],
    modules=[
        ModuleSpec(
            key="appointments",
            title="Appointments",
            kind="table",
            fields=[
                field("patient_name", "Patient", "text", required=True),
                field("service", "Service", "select", required=True, options=["Hair Cut", "Facial", "Check-up", "Consultation"]),
                field("slot", "Slot", "date", required=True),
                field("status", "Status", "select", options=["scheduled", "confirmed", "completed", "cancelled"]),
                field("phone", "Phone", "phone"),
                field("fee", "Fee", "money"),
                field("note", "Note", "note"),
            ],
            config=module_config("patient_name"),
            seed_records=[
                seed(
                    "Sana Yousaf (demo patient)",
                    "confirmed",
                    {
                        "patient_name": "Sana Yousaf (demo patient)",
                        "service": "Hair Cut",
                        "slot": "2026-12-05",
                        "status": "confirmed",
                        "phone": "0000-000000",
                        "fee": 1500,
                        "note": "Fictional demo booking, no real patient exists",
                    },
                ),
                seed(
                    "Bilal Ahmed (demo patient)",
                    "scheduled",
                    {
                        "patient_name": "Bilal Ahmed (demo patient)",
                        "service": "Check-up",
                        "slot": "2026-12-06",
                        "status": "scheduled",
                        "phone": "0000-000000",
                        "fee": 800,
                        "note": "Fictional demo booking, no real patient exists",
                    },
                ),
            ],
        ),
        ModuleSpec(
            key="staff",
            title="Staff",
            kind="table",
            fields=[
                field("name", "Name", "text", required=True),
                field("role", "Role", "select", options=["Doctor", "Stylist", "Nurse", "Receptionist"]),
                field("days", "Working days", "text"),
                field("shift", "Shift", "text"),
                field("status", "Status", "select", options=["active", "on_leave"]),
            ],
            config=module_config("name"),
            seed_records=[
                seed(
                    "Dr. Ayesha Noor (demo staff)",
                    "active",
                    {"name": "Dr. Ayesha Noor (demo staff)", "role": "Stylist", "days": "Mon-Sat", "shift": "10:00-18:00", "status": "active"},
                ),
                seed(
                    "Usman Raza (demo staff)",
                    "active",
                    {"name": "Usman Raza (demo staff)", "role": "Receptionist", "days": "Mon-Sun", "shift": "09:00-21:00", "status": "active"},
                ),
            ],
        ),
        ModuleSpec(
            key="reminders",
            title="Reminders",
            kind="table",
            fields=[
                field("patient_name", "Patient", "text", required=True),
                field("appointment_ref", "Appointment", "text", required=True),
                field("channel", "Channel", "select", options=["whatsapp", "sms", "call"]),
                field("due_at", "Due on", "date"),
                field("status", "Status", "select", options=["pending", "sent", "done"]),
                field("note", "Note", "note"),
            ],
            config=module_config("patient_name"),
            seed_records=[
                seed(
                    "Sana Yousaf (demo patient)",
                    "pending",
                    {
                        "patient_name": "Sana Yousaf (demo patient)",
                        "appointment_ref": "APT-DEMO-001",
                        "channel": "whatsapp",
                        "due_at": "2026-12-04",
                        "status": "pending",
                        "note": "Fictional demo reminder",
                    },
                ),
            ],
        ),
    ],
)
