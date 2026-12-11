# Karobar OS

A self-assembling WhatsApp back office for Pakistani small and medium businesses.

An owner signs up, attaches a WhatsApp number, picks one of four business templates, and the
application provisions an AI agent with business tools, dashboard modules and demo data. The
agent answers customers in Urdu, Roman Urdu or English, takes orders, checks and updates stock,
issues receipts, reads inventory photos with vision OCR, and queues risky actions for human
approval. The dashboard is rendered from the tenant's module configuration, so choosing a
different template changes the shape of the site.

## The three-step demo

1. Attach and template. Sign up, attach the WhatsApp number, pick the kiriana template. The
   backend creates the inventory, orders, receipts and supplier reorder modules, writes demo
   records, and writes the agent configuration.
2. Work a real message. A customer sends a Roman Urdu or English order. On a connected number
   the message arrives on WhatsApp, in the live demo it is injected through the built-in
   simulator. The agent calls `list_records` to check stock, calls `create_order` to decrement
   inventory and write the order and the receipt, and replies in the language the customer used.
   Every tool call appears in the dashboard activity feed.
3. Change the shape. Open a second account, pick the clinic template, and the dashboard shows
   appointments, staff and reminders instead of inventory. Same application, different modules,
   different agent tools, no code change.

Full script with timings and fallbacks: [docs/demo-script.md](docs/demo-script.md).

## Architecture at a glance

- Frontend: React 18, Vite, TypeScript, Tailwind CSS. Built assets are served by FastAPI from
  `backend/app/static`.
- Backend: Python 3.12, FastAPI, SQLModel, Pydantic v2. API prefix `/api/v1`.
- Database: PostgreSQL 16 on the deployment host at `127.0.0.1:5432`, SQLite for local
  development and tests. The same models; `DATABASE_URL` selects.
- Model: MiniMax `MiniMax-M4` over the Anthropic-compatible endpoint
  `https://api.minimax.io/anthropic`, with AWS Bedrock as the fallback provider and a scripted
  provider for tests.
- Media: Amazon S3 in `eu-north-1` in production, local directory in development.
- Auth: httpOnly cookie `karobar_session` holding a JWT. Every dashboard endpoint resolves the
  current user and business and scopes all queries by business id.

Detailed flow, tenant boundary, module configuration model, event cursor, approval path and
deployment layout: [docs/architecture.md](docs/architecture.md).

## Live demo

The application is running at <https://paoffice.duckdns.org/karobar>. Sign up, pick the kiriana
template and the demo sandbox number, then use the simulator panel to drive a conversation.

Every record, customer, supplier, price and message in the demo is made up. The demo number is
a sandbox number, so nothing on it reaches a real phone.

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

The backend reads its settings from `backend/.env`, so the file belongs in the `backend`
directory and not in the repository root. For local work set `APP_ENV=local` and
`DATABASE_URL=sqlite:///./karobar.db` in that file, and fill in `SECRET_KEY` and
`MINIMAX_API_KEY`.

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

The table below lists every variable from `.env.example`. Copy that file to `backend/.env`
and fill in the values.

| Variable | Purpose |
| --- | --- |
| `APP_ENV` | `local` or `production`. Controls local-only behaviour. |
| `SECRET_KEY` | Signing key for the session JWT and for encrypted channel tokens. |
| `DATABASE_URL` | SQLAlchemy URL. `sqlite:///./karobar.db` for local work, `postgresql+psycopg://karobar:<password>@127.0.0.1:5432/karobar` on the host. |
| `LLM_PROVIDER` | `minimax`, `bedrock` or `scripted`. |
| `MINIMAX_API_KEY` | API key for the MiniMax Anthropic-compatible endpoint. |
| `MINIMAX_BASE_URL` | Base URL for that endpoint. |
| `MINIMAX_MODEL` | Model name sent in requests. |
| `BEDROCK_MODEL_ID` | Bedrock model id used when `LLM_PROVIDER=bedrock`. |
| `AWS_REGION` | Region of the media bucket. `eu-north-1` in the deployment. |
| `AWS_ACCESS_KEY_ID` | Access key the backend uses to reach the bucket. |
| `AWS_SECRET_ACCESS_KEY` | Secret key that belongs to the access key. |
| `S3_BUCKET` | Bucket for inbound media. Empty means local storage. |
| `MEDIA_DIR` | Local directory used when no bucket is configured. |
| `PUBLIC_BASE_URL` | Public base URL of the deployment, used to build the webhook URL. |
| `WHATSAPP_API_VERSION` | Graph API version used by the WhatsApp client. |
| `WHATSAPP_VERIFY_TOKEN` | Token Meta echoes during webhook verification. |
| `WHATSAPP_APP_SECRET` | App secret used to verify webhook signatures. |
| `DEMO_WHATSAPP_PHONE_NUMBER` | Display number shown during onboarding. |
| `DEMO_WHATSAPP_PHONE_NUMBER_ID` | Phone number id used to look up the channel. |
| `DEMO_WHATSAPP_ACCESS_TOKEN` | Token used for Cloud API calls on the demo number. |
| `DEMO_SIMULATOR_ENABLED` | Enables the in-app message simulator. |
| `APPROVAL_STOCK_THRESHOLD` | Stock delta above which a write becomes an approval. |

## Deployment

The application runs on an Oracle Cloud VPS with Ubuntu 24.04, 2 vCPU and about 1 GB of RAM. It
is served at https://paoffice.duckdns.org/karobar. The deployment is a set of small pieces that
run side by side on that one host.

| Piece | Where it runs | Detail |
| --- | --- | --- |
| Caddy 2.11 | the public entry point | terminates TLS and proxies `/karobar` to the backend |
| FastAPI backend | `127.0.0.1:8001` | one uvicorn worker, started by systemd as the user `karobar` |
| Frontend bundle | `backend/app/static` on the host | built on a workstation, served by FastAPI |
| PostgreSQL 16 | `127.0.0.1:5432` | the database and the role are both named `karobar` |
| Media files | Amazon S3, `eu-north-1` | private bucket, read and written by the backend |

Caddy holds a `handle_path /karobar/*` block that strips the prefix and proxies what is left
to the backend on `127.0.0.1:8001`. The domain root keeps serving a separate, unrelated
application on `127.0.0.1:8000`, and this deployment does not touch it.

The backend is the systemd unit `karobar-backend`. It runs one uvicorn worker on
`127.0.0.1:8001` as the unprivileged `karobar` user and reads its environment from
`/etc/karobar/karobar.env`, which is owned by `root:karobar` with mode 640.

The host has no Node, so the frontend bundle is built on a workstation:

```bash
cd frontend
VITE_BASE_PATH=/karobar VITE_API_BASE_URL=/karobar/api/v1 npm run build
```

The bundle is copied into `backend/app/static`, which is ignored by git, and FastAPI serves
it. The deploy script, the systemd unit, the Caddy snippet and the step by step guide are in
[infra/vps/README.md](infra/vps/README.md).

`infra/Dockerfile` builds the backend image for local use only. The host does not run Docker.

### AWS

Exactly one AWS service is used for a real purpose. Amazon S3 in region `eu-north-1` stores
the inbound media, the photos of invoices and shelves. The bucket is private, every kind of
public access is blocked and server side encryption is on.

The backend reads the object with its own AWS credentials and streams it to the dashboard
through the authenticated `GET /api/v1/media/{id}` route. There is no public bucket, no
presigned URL and no CORS rule to maintain.

Setting `S3_BUCKET` turns on S3 storage. With no bucket set, media goes to the local directory
in `MEDIA_DIR`.

AWS Bedrock is implemented as the fallback model provider and is selected with
`LLM_PROVIDER=bedrock`. It is not used by the deployed demo.

`infra/aws/` holds the bucket creation script, the teardown script, the shared library they
use and a README: [infra/aws/README.md](infra/aws/README.md).

## The four templates

| Key | Name | Track | Modules | Agent tools |
| --- | --- | --- | --- | --- |
| `kiriana` | Kiriana & Grocery | Orders & Operations | inventory, orders, receipts, supplier_reorders | records, create_order, adjust_stock, request_approval, send_whatsapp, handover |
| `clinic` | Clinic & Salon | Customers, People & Teams | appointments, staff, reminders | records, request_approval, send_whatsapp, handover |
| `boutique` | Online Boutique | Customers | orders, tickets, returns | records, request_approval, send_whatsapp, handover |
| `services` | Services Lead Desk | Growth | leads, followups, reviews | records, request_approval, send_whatsapp, handover |

Each template ships module definitions with fields, enabled tools, a system prompt, and demo
records that are explicitly labelled as made-up.

## Tools the agent can call

- `list_records(module, status?, search?, limit?)` reads the records of one module. `module` is
  required and `limit` is capped at 50.
- `get_record(module, record_id)` reads one record by its identifier.
- `create_record(module, title, data, status?)` adds a record to a module.
- `update_record(module, record_id, status?, data?)` changes the status or the fields of one
  record.
- `create_order(customer_name, items, notes?, payment_method?)` checks the stock of every line,
  reduces the inventory, writes the order and the receipt, and returns the receipt text.
- `adjust_stock(sku, delta, reason)` changes the stock of one item.
- `request_approval(kind, title, summary, payload)` queues a risky action for the owner.
- `send_whatsapp(to_phone, text)` queues a message to a number other than the current chat.
- `handover_to_human(reason)` marks the conversation for a person to take over.

The agent replies in the language the customer used and does not invent prices or stock.

## Reading a photo

An inbound image is stored first, then sent to the vision model with a strict JSON instruction,
and the answer is validated into lines of item, quantity, unit and rate. The media row keeps the
extracted text and the structured JSON, and the conversation view shows the photo beside the
result. The agent then applies the lines with `adjust_stock`, or queues an approval when the
batch is large.

## Human approval

The agent may act on its own inside the current conversation: reading records, taking an order,
writing a receipt.

Three things are never done on the agent's own:

- spending money,
- messaging a number that is not the current chat,
- writing stock above `APPROVAL_STOCK_THRESHOLD`.

Anything in that list is queued as an approval instead of being executed. The threshold is
enforced in `create_order`, where a line above it queues one approval and writes nothing, in
`adjust_stock`, and in `create_record` and `update_record` when the module has a `qty` field.
`send_whatsapp` never sends anything, it always queues.

An approval carries a kind. `outbound_message` is a message to another number,
`stock_adjustment` is a change to stock, `record_change` is a record to create or update, and
`custom` records the owner's decision without performing an action.

An approval also carries a status: `pending`, `executing`, `approved`, `rejected` or
`failed`. The decision claims the row with a conditional update, so a queued action executes
at most once. A failed execution is recorded with its error and can be approved again. A
rejected approval does nothing.

The owner opens the queue in the dashboard and sees the full summary, the kind, the payload and
the result. Approving runs the queued action and stores what it changed. Rejecting writes the
decision to the activity feed and changes nothing. The stock executor matches an inventory item
by exact sku or exact title and never creates a record, so an approval can only change stock that
already exists.

## The demo setup

Two parts of the demo are deliberately limited, and both are called out here so no judge is
misled by them.

- **WhatsApp attachment.** The live demo attaches a made-up sandbox number during onboarding.
  There is no Meta OAuth flow in the build, no Business Manager onboarding and no token
  exchange. The webhook itself is fully implemented for a real number: it answers the
  verification challenge, checks the `X-Hub-Signature-256` header, drops duplicate messages and
  downloads the media. Pointing a real phone number id at a deployed instance is configuration,
  not code.
- **Demo data.** Every record, message, customer, supplier and price in the demo is made up.
  Template seed records are flagged `demo_data: true` and use obviously fictional names such as
  "Al-Noor Traders (demo customer)". No real personal data, phone number, customer or
  transaction is in this repository.

A channel with status `demo` never calls the Cloud API. The agent's reply is recorded and shown
in the simulated conversation. A channel with status `connected` goes through the Cloud API as
normal.

The in-app message simulator posts through the same inbound path as the webhook, so the agent,
the tools, the approvals and the activity feed behave identically. It accepts JPEG, PNG and WebP
files of at most 8 MB and checks the file signature, and the inbound path applies the same type
and size limits. The media route serves the image inline with `X-Content-Type-Options: nosniff`.

## Repository layout

```
backend/            FastAPI application, models, repositories, services, tests
frontend/           React + Vite dashboard
infra/              VPS deployment kit, AWS S3 kit and a Dockerfile for local use
docs/               Research, architecture, demo script, submission text
```

## License

MIT. See [LICENSE](LICENSE).
