# Submission text

## Short description

**Who it is for.** Owners of small and medium businesses in Pakistan who already run their
business on WhatsApp: kiriana and grocery stores, clinics and salons, online sellers handling
orders and returns, and small service businesses taking leads. The user is the owner, on a phone,
often alone in the shop.

**The problem.** The orders arrive on WhatsApp and the shop's records live somewhere else: a
notebook, a spreadsheet, a memory. A study of Pakistani small business operations describes it
directly: orders arrive by phone call or WhatsApp, sales are written in notebooks, inventory is
kept from memory, invoices are made by hand
([source](https://gulfam.net/writing/the-opportunity-in-digitising-pakistans-small-businesses)).
The formal SME sector is roughly 3.2 million establishments and over 90% of registered
businesses, with a broader MSME estimate near 7.14 million
([SBP](https://www.sbp.org.pk/assets/document/publications/PolicyPromotionSME-Finance.pdf),
[PID](https://pid.gov.pk/site/press_detail/33102)). WhatsApp is where that commerce already
happens: an account enumeration study counted 98.3 million active WhatsApp accounts with
Pakrainian numbers
([WHAMetrics](https://www.whametrics.com/research/whatsapp-statistics)). Existing POS products
are cheap but counter-first, so the WhatsApp order still has to be typed in by hand
([Apna Munshi](https://apnamunshi.com/pricing),
[PaakiShop](https://paakishop.com/blog/kiryana-store-management-software-pakistan)). Customers
write in Roman Urdu more often than in Urdu script or English
([Gallup Pakistan via GRF](https://pmc.ncbi.nlm.nih.gov/articles/PMC11294929/)), which most
retail software does not handle.

**What the project does.** The owner signs up, attaches the WhatsApp number the shop already
uses, and picks one of four business templates. The application then provisions an AI agent with
the tools that business needs, dashboard modules built from the tenant's own configuration, and
clearly labelled demo data. From then on the agent works the chat: it answers customers in
Urdu, Roman Urdu or English, takes orders, checks and updates stock, issues receipts, reads a
photo of a supplier invoice with vision OCR and writes the lines into inventory.

The OCR path is concrete. An inbound image is stored first, then sent to the vision model with a
strict JSON instruction, and the answer is validated into lines of item, quantity, unit and
rate. The media row keeps the extracted text and the structured JSON, so the conversation view
shows the photo beside the result and the owner can check it. The agent then applies the lines
with `adjust_stock`, or queues an approval when the batch is large.

The owner sees the work in an activity feed rather than a black box. Anything that spends money,
messages a number that is not the current chat, or writes stock above
`APPROVAL_STOCK_THRESHOLD` is queued for the owner to approve before it happens. `send_whatsapp`
never sends, it always queues. The decision claims the row with a conditional update, so a
queued action executes at most once, and a failed execution is recorded with its error and can be
approved again. The dashboard is rendered from the tenant's module configuration, so a kiriana
store and a clinic get different systems from the same application, with no per-template code
path.

The live demo attaches a made-up sandbox number and drives the conversation with the built-in
simulator, which posts through the same inbound path as the WhatsApp webhook. A channel with
status `demo` never calls the Cloud API, so the agent's reply is recorded and shown in the
simulated conversation, while the agent, the tools, the approvals and the activity feed behave
the same way they would on a connected number. The webhook itself is fully implemented for a real
number, with the verification handshake, the signature check, message dedupe and media download,
so pointing a real phone number id at a deployed instance is configuration rather than code.

Amazon S3 is the one AWS service the project uses. It holds the inbound media in a private bucket
in region `eu-north-1`, with public access blocked and server side encryption on. The backend
reads the object with its own credentials and streams it to the dashboard through the
authenticated media route, so the bucket is never public and needs no presigned URL and no CORS
rule.

## Tracks targeted

The four templates map onto the four tracks, so the project demonstrates all of them rather than
one.

- **Orders & Operations.** The kiriana template: inventory, orders, receipts and supplier
  reorders. This is the fullest template and the one used in the live demo, because order
  taking and stock keeping are the most common daily job in the target business.
- **Customers.** The boutique template covers online seller support and returns, with orders,
  tickets and returns, which are the customer-facing job for sellers on marketplaces and social
  media.
- **People & Teams.** The clinic template covers appointments, staff and reminders, which is
  where a service business touches both its customers and its people.
- **Growth.** The services template covers leads, follow-ups and reviews for tutors, agencies
  and workshops, which is the part of the business that is about the next customer rather than
  today's order.

We targeted all four deliberately: a single template would have demonstrated one workflow, while
four show that the provisioning model, not the workflow, is the product.

## Reuse disclosure

The architecture follows an earlier personal project of the same author. The code in this
repository was written fresh during the hackathon: the backend, the frontend, the agent runtime,
the OCR pipeline, the approval flow, the templates, the tests and the infrastructure are all new
work produced for this submission. No code was copied from the earlier project, and no data
from it is included here.

All data in this repository is made-up demo data. The demo WhatsApp number is a made-up sandbox
number that is attached during onboarding, the conversations are driven by the built-in
simulator, and no real customer, order, phone number or personal record appears anywhere in the
code or the seed data.

## Evidence

The full research write-up, with a URL against every factual claim and a list of the claims we
could not verify, is in [research.md](research.md).
