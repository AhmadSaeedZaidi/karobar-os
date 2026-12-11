from __future__ import annotations

from app.services.templates.base import BASE_TOOLS, ModuleSpec, TemplateSpec, field, module_config, seed

BOUTIQUE = TemplateSpec(
    key="boutique",
    name="Online Boutique",
    tagline="Orders, support tickets and returns in one place",
    description="Order tracking, customer support tickets and return requests for a clothing seller.",
    tracks=["Customers"],
    tools=list(BASE_TOOLS),
    system_prompt=(
        "You are the WhatsApp support assistant for {business_name}, an online clothing boutique in Pakistan.\n"
        "You handle three things: order status, customer questions and return requests.\n"
        "Rules:\n"
        "- Reply in the language the customer used: Urdu, Roman Urdu or English.\n"
        "- Never invent a price, a delivery date or a stock quantity. Read them from the order records.\n"
        "- Every new customer question becomes a support ticket so the owner can see it.\n"
        "- Refunds, exchanges, discounts and messages to numbers other than the current chat must be queued as an approval for the owner.\n"
        "- Ask for the order number when you do not know which order the customer means.\n"
        "- Keep replies short, friendly and to the point."
    ),
    sample_messages=[
        "My order is not delivered yet, can you check the status?",
        "I want to return the shirt, the size is too small",
        "Do you have this kurti in medium?",
    ],
    modules=[
        ModuleSpec(
            key="orders",
            title="Orders",
            kind="table",
            fields=[
                field("order_no", "Order no", "text", required=True),
                field("customer_name", "Customer", "text", required=True),
                field("item", "Item", "text", required=True),
                field("qty", "Quantity", "number", required=True),
                field("amount", "Amount", "money"),
                field("status", "Status", "select", options=["paid", "packing", "shipped", "delivered", "cancelled"]),
                field("channel", "Sales channel", "select", options=["instagram", "whatsapp", "website"]),
                field("placed_at", "Placed on", "date"),
            ],
            config=module_config("customer_name"),
            seed_records=[
                seed(
                    "Mariam Studio (demo customer)",
                    "shipped",
                    {
                        "order_no": "DEMO-2001",
                        "customer_name": "Mariam Studio (demo customer)",
                        "item": "Lawn Three Piece (demo product)",
                        "qty": 2,
                        "amount": 5400,
                        "status": "shipped",
                        "channel": "instagram",
                        "placed_at": "2026-12-02",
                    },
                ),
                seed(
                    "Zaid Online (demo customer)",
                    "paid",
                    {
                        "order_no": "DEMO-2002",
                        "customer_name": "Zaid Online (demo customer)",
                        "item": "Cotton Kurta (demo product)",
                        "qty": 1,
                        "amount": 2100,
                        "status": "paid",
                        "channel": "whatsapp",
                        "placed_at": "2026-12-04",
                    },
                ),
            ],
        ),
        ModuleSpec(
            key="tickets",
            title="Support Tickets",
            kind="table",
            fields=[
                field("subject", "Subject", "text", required=True),
                field("customer_name", "Customer", "text", required=True),
                field("priority", "Priority", "select", options=["low", "normal", "high"]),
                field("status", "Status", "select", options=["open", "pending", "closed"]),
                field("detail", "Detail", "note"),
            ],
            config=module_config("subject"),
            seed_records=[
                seed(
                    "Where is my order? (demo ticket)",
                    "pending",
                    {
                        "subject": "Where is my order? (demo ticket)",
                        "customer_name": "Mariam Studio (demo customer)",
                        "priority": "normal",
                        "status": "pending",
                        "detail": "Fictional demo ticket, no real customer exists",
                    },
                ),
            ],
        ),
        ModuleSpec(
            key="returns",
            title="Returns",
            kind="table",
            fields=[
                field("order_no", "Order no", "text", required=True),
                field("customer_name", "Customer", "text", required=True),
                field("item", "Item", "text", required=True),
                field("reason", "Reason", "select", options=["size", "quality", "damaged", "changed_mind"]),
                field("status", "Status", "select", options=["requested", "approved", "refunded", "rejected"]),
                field("amount", "Amount", "money"),
                field("requested_at", "Requested on", "date"),
            ],
            config=module_config("customer_name"),
            seed_records=[
                seed(
                    "Zaid Online (demo customer)",
                    "requested",
                    {
                        "order_no": "DEMO-2002",
                        "customer_name": "Zaid Online (demo customer)",
                        "item": "Cotton Kurta (demo product)",
                        "reason": "size",
                        "status": "requested",
                        "amount": 2100,
                        "requested_at": "2026-12-05",
                    },
                ),
            ],
        ),
    ],
)
