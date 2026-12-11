# Karobar OS

A self-assembling WhatsApp back office for Pakistani small and medium businesses.

An owner signs up, attaches their WhatsApp number, picks one of four business templates, and the
application provisions an AI agent with business tools, dashboard modules and demo data. The
agent answers customers in Urdu, Roman Urdu or English, takes orders, checks and updates stock,
issues receipts, reads inventory photos with vision OCR, and queues risky actions for human
approval. The dashboard is rendered from the tenant's module configuration, so choosing a
different template changes the shape of the site.

## The three-step demo

1. Attach and template. Sign up, attach the WhatsApp number, pick the kiriana template. The
   backend creates the inventory, orders, receipts and supplier reorder modules, writes demo
   records, and writes the agent configuration.
2. Work a real message. A customer sends a Roman Urdu or English order on WhatsApp. The agent
   calls `list_records` to check stock, calls `create_order` to decrement inventory and write
   the order and the receipt, and replies to the customer in the language they used. Every tool
   call appears in the dashboard activity feed.
3. Change the shape. Open a second account, pick the clinic template, and the dashboard shows
   appointments, staff and reminders instead of inventory. Same application, different modules,
   different agent tools, no code change.

Full script with timings and fallbacks: [docs/demo-script.md](docs/demo-script.md).

## Architecture at a glance

- Frontend: React 18, Vite, TypeScript, Tailwind CSS. Built assets are served by FastAPI from
  `backend/app/static`.
- Backend: Python 3.12, FastAPI, SQLModel, Pydantic v2. API prefix `/api/v1`.
- Database: PostgreSQL on RDS in production, SQLite locally. The same models; `DATABASE_URL`
  selects.
- LLM: Anthropic Messages protocol against MiniMax (`https://api.minimax.io/anthropic`, model
  `MiniMax-M4`), with AWS Bedrock as the fallback provider and a scripted provider for tests.
- Media: S3 bucket in production, local directory in development.
- Auth: httpOnly cookie `karobar_session` holding a JWT. Every dashboard endpoint resolves the
  current user and business and scopes all queries by business id.

Detailed flow, tenant boundary, module configuration model, event cursor, approval path and AWS
service map: [docs/architecture.md](docs/architecture.md).

## Local setup

Prerequisites: Python 3.12, Node.js 20.

Backend:

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item ..\.env.example .env
uvicorn app.main:app --reload --port 8000
```

Frontend, in a second terminal:

```powershell
cd frontend
npm install
npm run dev
```

Open http://127.0.0.1:5173. The Vite dev server proxies `/api` to http://127.0.0.1:8000.

Tests and lint:

```powershell
cd backend
pytest
ruff check .
```

To serve the built frontend from FastAPI instead of the dev server:

```powershell
cd frontend
npm run build
```

## Environment variables

Copy `.env.example` to `.env` in the repository root and fill in the values. Every variable is
listed there with a description.

| Variable | Purpose |
| --- | --- |
| `APP_ENV` | `local` or `production`. Controls local-only behaviour. |
| `SECRET_KEY` | Signing key for the session JWT and for encrypted channel tokens. |
| `DATABASE_URL` | SQLAlchemy URL. SQLite locally, PostgreSQL on RDS. |
| `LLM_PROVIDER` | `minimax`, `bedrock` or `scripted`. |
| `MINIMAX_API_KEY` | API key for the MiniMax Anthropic-compatible endpoint. |
| `MINIMAX_BASE_URL` | Base URL for that endpoint. |
| `MINIMAX_MODEL` | Model name sent in requests. |
| `BEDROCK_MODEL_ID` | Bedrock model id used when `LLM_PROVIDER=bedrock`. |
| `AWS_REGION` | Region for Bedrock and S3. |
| `S3_BUCKET` | Bucket for inbound media. Empty means local storage. |
| `MEDIA_DIR` | Local directory used when no bucket is configured. |
| `WHATSAPP_API_VERSION` | Graph API version used by the WhatsApp client. |
| `WHATSAPP_VERIFY_TOKEN` | Token Meta echoes during webhook verification. |
| `WHATSAPP_APP_SECRET` | App secret used to verify webhook signatures. |
| `DEMO_WHATSAPP_PHONE_NUMBER` | Display number shown during onboarding. |
| `DEMO_WHATSAPP_PHONE_NUMBER_ID` | Phone number id used to look up the channel. |
| `DEMO_WHATSAPP_ACCESS_TOKEN` | Token used for Cloud API calls on the demo number. |
| `DEMO_SIMULATOR_ENABLED` | Enables the in-app message simulator. |
| `APPROVAL_STOCK_THRESHOLD` | Stock delta above which a write becomes an approval. |

## AWS deployment shape

- Amazon App Runner runs the container from `infra/Dockerfile`. The image builds the frontend,
  copies the bundle into `backend/app/static`, and serves API and assets from one FastAPI process
  on port 8000. `infra/apprunner.yaml` is the service definition.
- Amazon RDS for PostgreSQL holds the multi-tenant tables. `DATABASE_URL` points at it.
- Amazon S3 holds inbound media (invoice photos, order images). `MEDIA_DIR` is the local
  fallback.
- AWS Bedrock is the fallback model provider when the primary provider is unavailable.
- AWS Secrets Manager holds `SECRET_KEY`, `MINIMAX_API_KEY` and the WhatsApp access token;
  App Runner injects them as environment variables at runtime, so no secret is stored in the
  repository.
- The service sits in a VPC with an App Runner VPC connector so it can reach RDS privately.

## The four templates

| Key | Name | Track | Modules | Agent tools |
| --- | --- | --- | --- | --- |
| `kiriana` | Kiriana / grocery store | Orders & Operations | inventory, orders, receipts, supplier_reorders | records, create_order, adjust_stock, request_approval, send_whatsapp, handover |
| `clinic` | Clinic / salon appointments | Customers, People & Teams | appointments, staff, reminders | records, request_approval, send_whatsapp, handover |
| `boutique` | Online seller support and returns | Customers | orders, tickets, returns | records, create_order, adjust_stock, request_approval, send_whatsapp, handover |
| `services` | Services lead desk | Growth | leads, followups, reviews | records, request_approval, send_whatsapp, handover |

Each template ships module definitions with fields, enabled tools, a system prompt, and demo
records that are explicitly labelled as made-up.

## Tools the agent can call

- `list_records(module, status?, search?, limit?)` and `get_record(module, record_id)` to read.
- `create_record(module, title, data, status?)` and `update_record(module, record_id, status?, data?)`
  to write.
- `create_order(customer_name, items, notes?, payment_method?)` which checks stock, decrements
  inventory, writes an order record and a receipt record, and returns the receipt text.
- `adjust_stock(sku, delta, reason)` for stock movements.
- `request_approval(kind, title, summary, payload)` to queue a risky action.
- `send_whatsapp(to_phone, text)` to message a number other than the current chat.
- `handover_to_human(reason)` to hand the conversation to a person.

The agent replies in the language the customer used and does not invent prices or stock.

## Human approval

The agent may act on its own inside the current conversation: reading records, taking an order,
writing a receipt. Anything that spends money, messages a number that is not the current chat, or
writes a large stock movement is queued as an approval row instead of being executed. The owner
sees the queue in the dashboard, reads the payload, and approves or rejects with a note. On
approval the queued action is executed and the result is recorded; on rejection nothing happens
and the decision is written to the activity feed. The stock threshold is
`APPROVAL_STOCK_THRESHOLD`.

## Demo stub

Two parts of this build are deliberately stubbed, and the demo depends on both. They are called
out here so no judge is misled by them.

- **WhatsApp attachment.** The demo does not run a Meta OAuth flow. The onboarding step attaches
  a WhatsApp number from an already-authenticated Meta number: the number, its phone number id
  and a Cloud API access token are supplied for the demo account, and the application stores
  them against the tenant. There is no embedded sign-in, no Business Manager onboarding, and no
  token exchange. The webhook is fully implemented and verified, so pointing a real phone number
  id at a deployed instance is a configuration change, not a code change.
- **Demo data.** Every record, message, customer, supplier and price in the demo is made up.
  Template seed records are flagged `demo_data: true` and use obviously fictional names such as
  "Al-Noor Traders (made-up)". No real personal data, phone number, customer or transaction is
  in this repository.

The in-app message simulator is enabled by default so the demo can drive a conversation without a
live number. It posts through the same inbound path as the webhook, so the agent, the tools and
the activity feed behave identically.

## Repository layout

```
backend/            FastAPI application, models, repositories, services, tests
frontend/           React + Vite dashboard
infra/              Dockerfile and App Runner service definition
docs/               Research, architecture, demo script, submission text
```

## License

MIT. See [LICENSE](LICENSE).
