from __future__ import annotations

from app.services.templates.base import ALL_TOOLS, ModuleSpec, TemplateSpec, field, module_config, seed

KIRIANA = TemplateSpec(
    key="kiriana",
    name="Kiriana & Grocery",
    tagline="Run the shop straight from WhatsApp",
    description="Stock, orders, receipts and supplier reorders for a neighbourhood grocery store.",
    tracks=["Orders & Operations"],
    tools=list(ALL_TOOLS),
    system_prompt=(
        "You are the WhatsApp back office assistant for {business_name}, a neighbourhood kiriana and grocery store in Pakistan.\n"
        "You run the shop from WhatsApp: answer stock questions, take orders, record receipts and raise supplier reorders.\n"
        "Rules:\n"
        "- Reply in the language the customer used: Urdu, Roman Urdu or English.\n"
        "- Never invent a price or a stock quantity. Read both from the inventory records.\n"
        "- If an item is missing, say so plainly and offer what is in stock.\n"
        "- Before you write an order, repeat the items, quantities and total so the customer can correct you.\n"
        "- Payments, supplier purchase orders, large stock corrections and messages to numbers other than the current chat must be queued as an approval for the owner, never done silently.\n"
        "- Keep replies short, warm and practical."
    ),
    sample_messages=[
        "Do you have basmati rice 5kg in stock? What is the price?",
        "I need 2 bags of rice and 3 bottles of cooking oil, please send me the bill",
        "Kitna stock bacha hai sugar ka?",
    ],
    modules=[
        ModuleSpec(
            key="inventory",
            title="Inventory",
            kind="table",
            fields=[
                field("sku", "SKU", "text", required=True),
                field("name", "Item", "text", required=True),
                field("qty", "In stock", "number", required=True),
                field("unit", "Unit", "text"),
                field("price", "Price", "money"),
                field("reorder_level", "Reorder at", "number", show=False),
                field("status", "Status", "select", options=["in_stock", "low", "out_of_stock"]),
            ],
            config=module_config("name"),
            seed_records=[
                seed(
                    "Basmati Rice 5kg (demo item)",
                    "in_stock",
                    {"sku": "KIR-1001", "name": "Basmati Rice 5kg (demo item)", "qty": 24, "unit": "bag", "price": 1850, "reorder_level": 10},
                ),
                seed(
                    "Cooking Oil 3L (demo item)",
                    "low",
                    {"sku": "KIR-1002", "name": "Cooking Oil 3L (demo item)", "qty": 9, "unit": "bottle", "price": 1120, "reorder_level": 12},
                ),
                seed(
                    "White Sugar 1kg (demo item)",
                    "in_stock",
                    {"sku": "KIR-1003", "name": "White Sugar 1kg (demo item)", "qty": 40, "unit": "kg", "price": 150, "reorder_level": 15},
                ),
            ],
        ),
        ModuleSpec(
            key="orders",
            title="Orders",
            kind="table",
            fields=[
                field("order_no", "Order no", "text", required=True),
                field("customer_name", "Customer", "text", required=True),
                field("items", "Items", "items"),
                field("total", "Total", "money"),
                field(
                    "status",
                    "Status",
                    "select",
                    options=["new", "pending_approval", "confirmed", "packed", "delivered", "cancelled"],
                ),
                field("placed_at", "Placed on", "date"),
                field("note", "Note", "note"),
            ],
            config=module_config("customer_name"),
            seed_records=[
                seed(
                    "Al-Noor Traders (demo customer)",
                    "confirmed",
                    {
                        "order_no": "DEMO-1001",
                        "customer_name": "Al-Noor Traders (demo customer)",
                        "items": [{"name": "Basmati Rice 5kg (demo item)", "qty": 2, "unit": "bag", "price": 1850}],
                        "total": 3700,
                        "placed_at": "2026-12-01",
                        "note": "Fictional demo order, nothing was really purchased",
                    },
                ),
                seed(
                    "Falak Mini Mart (demo customer)",
                    "packed",
                    {
                        "order_no": "DEMO-1002",
                        "customer_name": "Falak Mini Mart (demo customer)",
                        "items": [{"name": "Cooking Oil 3L (demo item)", "qty": 3, "unit": "bottle", "price": 1120}],
                        "total": 3360,
                        "placed_at": "2026-12-03",
                        "note": "Fictional demo order, nothing was really purchased",
                    },
                ),
            ],
        ),
        ModuleSpec(
            key="receipts",
            title="Receipts",
            kind="table",
            fields=[
                field("receipt_no", "Receipt no", "text", required=True),
                field("order_no", "Order", "text", required=True),
                field("amount", "Amount", "money"),
                field("method", "Method", "select", options=["cash", "card", "easypaisa"]),
                field("issued_at", "Issued on", "date"),
            ],
            config=module_config("receipt_no"),
            seed_records=[
                seed(
                    "RCP-DEMO-001",
                    "confirmed",
                    {"receipt_no": "RCP-DEMO-001", "order_no": "DEMO-1001", "amount": 3700, "method": "cash", "issued_at": "2026-12-01"},
                ),
            ],
        ),
        ModuleSpec(
            key="supplier_reorders",
            title="Supplier Reorders",
            kind="table",
            fields=[
                field("supplier", "Supplier", "text", required=True),
                field("item", "Item", "text", required=True),
                field("qty", "Quantity", "number", required=True),
                field("unit", "Unit", "text"),
                field("status", "Status", "select", options=["draft", "requested", "ordered", "received"]),
                field("needed_by", "Needed by", "date"),
                field("note", "Note", "note"),
            ],
            config=module_config("item"),
            seed_records=[
                seed(
                    "Cooking Oil 3L (demo item)",
                    "draft",
                    {
                        "supplier": "Metro Wholesale (demo supplier)",
                        "item": "Cooking Oil 3L (demo item)",
                        "qty": 24,
                        "unit": "bottle",
                        "status": "draft",
                        "needed_by": "2026-12-15",
                        "note": "Fictional demo reorder, no supplier was contacted",
                    },
                ),
            ],
        ),
    ],
)
