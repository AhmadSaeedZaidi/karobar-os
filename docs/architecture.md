# Architecture

## Request flow: from a WhatsApp message to a dashboard update

1. Meta delivers the message. `GET /api/v1/whatsapp/webhook` answers the verification challenge by
   echoing `WHATSAPP_VERIFY_TOKEN`. `POST /api/v1/whatsapp/webhook` validates the
   `X-Hub-Signature-256` header against `WHATSAPP_APP_SECRET`, identifies the sending business by
   the phone number id on the message, stores the inbound message and returns 200 immediately.
   Processing continues in a background task so Meta never waits on the model.
2. The inbound pipeline resolves the tenant. `channel_repo.get_by_phone_number_id` maps the
   phone number id to a `WhatsappChannel`, and the channel gives the `Business`. From here every
   write is scoped to that business id.
3. The contact and conversation are resolved. `contact_repo.get_or_create` finds or creates the
   contact by `(business_id, wa_id)`; `conversation_repo.get_or_create` finds or creates the open
   conversation for that contact.
4. The dispatch seam runs the agent. `app/services/dispatch.py::run_agent` is the only place the
   inbound pipeline reaches the agent runtime. It calls
   `app/services.agent.runtime.handle_inbound_message` with the session, business, channel,
   conversation, contact and message.
5. The agent runtime builds the context: the last 12 messages of the conversation, the tenant's
   `AgentConfig` (system prompt, enabled tools, model), and a compact business summary built from
   the modules and recent records.
6. The provider loop runs. The provider is called with the tool definitions the template enables.
   On a `tool_use` block every tool call is executed against the session, the results are
   appended as `tool_result` blocks and the provider is called again. The loop stops on
   `end_turn` and is capped at 5 rounds. Assistant turns are replayed with every content block
   intact, including `thinking` blocks and their signatures.
7. The reply goes back. The final assistant text is stored as an outbound message and delivered
   to the customer through the WhatsApp Cloud API. A channel with status `connected` takes that
   path. A channel with status `demo` never calls the Cloud API, so the reply is recorded and
   shown in the simulated conversation instead. The agent replies in the language the customer
   used and does not invent prices or stock.
8. The dashboard updates. Every tool call, every tool result and every state change is appended as
   an `Event`. The dashboard polls `GET /api/v1/dashboard/state?since=<cursor>` and receives only
   the events it has not seen.

The same path serves the in-app simulator. `POST /api/v1/simulator/message` and
`POST /api/v1/simulator/media` create the inbound message and then run the same pipeline, so the
demo exercises the real agent, the real tools, the real approvals and the real event stream. The
simulator accepts JPEG, PNG and WebP files of at most 8 MB and checks the file signature before
it accepts one. The inbound path applies the same type and size limits to media that arrives
from Meta.

For an inbound image the media is downloaded from Meta, stored in S3 (or the local media
directory), and sent to the vision model with a strict JSON instruction. The response is parsed
into `[{item, qty, unit, rate}]`, the agent applies the lines with `adjust_stock`, and the media
row keeps the extracted text and the structured JSON so the dashboard can show the photo beside
the result. A batch that is large enough to cross `APPROVAL_STOCK_THRESHOLD` is queued as an
approval instead of written.

## The tenant boundary

Every table that holds tenant data carries `business_id`, and it is indexed on the columns that
are filtered by tenant: `Record` is indexed on `(business_id, module_key)` and `Event` on
`(business_id, id)`.

- Authentication resolves the user and the business through `deps.get_current_business`, which
  reads the `karobar_session` httpOnly cookie, verifies the JWT and loads the business owned by
  that user.
- The repository layer is the only place that touches the session for writes. Every repository
  function takes the business id explicitly, for example
  `record_repo.list(session, business_id, module_key, ...)` and
  `approval_repo.list_pending(session, business_id)`.
- The agent tools receive a context containing the session, business, channel, conversation and
  contact, so a tool call cannot be issued against another tenant's records.
- `Contact` is unique on `(business_id, wa_id)`, so the same customer phone number can exist
  independently under two businesses without collision.
- `WhatsappChannel.phone_number_id` is unique and indexed, which is what makes webhook delivery
  attributable to exactly one tenant.

The isolation rule the tests enforce: a user authenticated against business A can never read or
write a record, event, approval or conversation belonging to business B.

## The module configuration model

A `Module` row describes one dashboard surface and one agent-writable collection. It holds
`key`, `title`, `kind` (`table` or `board`), `fields_json`, `config_json` and `position`.
Each field carries a `key`, a `label`, a `type`, `required`, `show` and, for `select`,
`options`. Field types are `text`, `number`, `money`, `date`, `select`, `phone`, `items`
and `note`. `config_json` names the `primary_field` and `status_field` and flags
`demo_data: true` on seeded content.

Records are stored generically. A `Record` row carries `business_id`, `module_key`, `title`,
`status`, `data_json` and timestamps. The module's field definitions give the shape of
`data_json`; the application code never hardcodes a per-template schema.

Consequences:

- The dashboard renders whatever modules the tenant has, in `position` order. It reads the field
  list and renders columns, filters and forms from it. `show` decides which fields appear as
  table columns.
- The agent tools are also generic. `list_records(module, ...)`, `create_record(module, title,
  data, status?)` and `update_record(module, record_id, ...)` work against any module the tenant
  has, so adding a module needs no new tool code.
- Choosing a template replaces the tenant's modules and records and writes a new
  `AgentConfig` with that template's system prompt and enabled tools. The kiriana template, for
  example, produces modules `inventory`, `orders`, `receipts` and `supplier_reorders`; the
  clinic template produces `appointments`, `staff` and `reminders`.

## The event cursor

`Event` rows are the tenant's activity log: `kind`, `actor` (`agent`, `customer`, `owner` or
`system`), `title`, `detail`, `payload_json` and `created_at`, indexed on
`(business_id, id)`.

`GET /api/v1/dashboard/state?since=<int>` returns the tenant's modules, records summary, stats,
conversations, pending approvals and the events with an id greater than `since`. The response
carries a `cursor` field set to the highest event id returned. The client stores that value and
sends it as `since` on the next poll.

The cursor is a monotonic per-tenant id, so polling never needs a timestamp comparison and never
misses an event written between two polls. A fresh client sends `since=0` and receives the
tenant's recent history. The same event stream carries the tool calls the owner sees in the
activity feed, so what the agent did is inspectable rather than invisible.

## The approval path

The agent acts on its own inside the current conversation. It may read records, take an order and
write a receipt. Three categories are never executed silently:

- spending money,
- messaging a number that is not the current chat (`send_whatsapp`),
- writing stock above `APPROVAL_STOCK_THRESHOLD`.

The threshold is enforced in `create_order`, where a line above it queues one approval and writes
nothing, in `adjust_stock`, and in `create_record` and `update_record` when the module has a
`qty` field. `send_whatsapp` never sends anything. It always queues.

In those cases the agent calls `request_approval(kind, title, summary, payload)`. The approval
is stored as an `Approval` row with status `pending`, the payload, and an event is appended so
the dashboard shows it immediately.

An approval has a kind, and the kind decides the executor:

| Kind | Meaning |
| --- | --- |
| `outbound_message` | a WhatsApp message to a number other than the current chat |
| `stock_adjustment` | a change to the stock of one or more items |
| `record_change` | a record to create or update |
| `custom` | the owner's decision is recorded and no action is performed |

An approval also has a status: `pending`, `executing`, `approved`, `rejected` or `failed`.

The owner opens the approvals queue and calls `POST /api/v1/approvals/{id}/decide` with
`{"decision": "approve" | "reject", "note?": ...}`. The decision claims the row with a
conditional update, so a queued action executes at most once. A rejected approval does nothing
and the decision is written to the event stream. An approved approval runs the executor for its
kind and the outcome is stored in `result_json`; a failed execution is recorded with its error,
leaves the row in status `failed` and can be approved again.

The stock executor matches an inventory item by exact sku or exact title and never creates a
record, so an approval can only change stock that already exists. The outbound message executor
sends the queued text through the Cloud API. The record change executor creates or updates the
named record. The custom executor records the owner's decision and nothing else.

The owner sees the full summary, the kind, the payload and the result in the dashboard.

`app/services/dispatch.py::run_approval` is the seam between the API and the approval executor,
mirroring `run_agent`.

## Deployment

The application runs on an Oracle Cloud VPS with Ubuntu 24.04, 2 vCPU and about 1 GB of RAM, and
it is served at https://paoffice.duckdns.org/karobar. The pieces below all run on that one host,
apart from the media bucket.

| Component | Where it runs | What it does |
| --- | --- | --- |
| Caddy 2.11 | the public entry point | terminates TLS for the domain, answers `/karobar` and leaves the domain root to another application |
| `karobar-backend` (systemd) | `127.0.0.1:8001` | runs one uvicorn worker as the unprivileged `karobar` user and reads `/etc/karobar/karobar.env` |
| FastAPI and the React bundle | the same process | serves the API under `/api/v1` and the built assets from `backend/app/static` |
| PostgreSQL 16 | `127.0.0.1:5432` | holds the multi-tenant tables; the database and the role are both named `karobar` |
| Amazon S3 | `eu-north-1` | holds the inbound media in a private bucket |

Caddy holds a `handle_path /karobar/*` block. It strips the prefix before the request reaches
the application, so FastAPI sees the API under `/api/v1` and the bundle under `/`, exactly as
it does in local development. The domain root keeps proxying a separate, unrelated application
on `127.0.0.1:8000`, and this deployment does not touch it.

The backend runs as a systemd unit with one worker, because the host has about 1 GB of RAM. The
unit reads its environment from `/etc/karobar/karobar.env`, which is owned by `root:karobar`
with mode 640. The host has no Node, so the frontend is built on a workstation with
`VITE_BASE_PATH=/karobar` and `VITE_API_BASE_URL=/karobar/api/v1`, and the bundle is copied into
`backend/app/static`, a directory that is ignored by git.

The database is PostgreSQL 16 on the same host. The same SQLModel definitions run on SQLite for
local development and tests, and `DATABASE_URL` selects which one is used.

Amazon S3 is the one AWS service in the deployment. The bucket is private, public access is
blocked and server side encryption is on. The backend reads the object with its own AWS
credentials and streams it to the dashboard through the authenticated `GET /api/v1/media/{id}`
route, so the bucket needs no public URL, no presigned URL and no CORS rule. Setting `S3_BUCKET`
turns the bucket on, and with no bucket set the media goes to the local directory in `MEDIA_DIR`.

AWS Bedrock is the fallback model provider, selected with `LLM_PROVIDER=bedrock`. It is not used
by the deployed demo. The provider order is deliberate. The primary provider is reached over
HTTPS, Bedrock speaks the same Anthropic Messages protocol, so switching is a configuration
change rather than a code change. Tests use a scripted provider with fixed responses, so the
suite runs with no network access and no API key.
