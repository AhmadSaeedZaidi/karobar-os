# Research: the problem Karobar OS addresses

Every factual claim in this document carries the URL of the page it came from. Claims we could
not verify are listed in the last section and are marked as unverified there rather than stated
as fact. The final section separates what the sources say from what we assume as a product team.

## 1. The businesses

Pakistan's small and medium enterprises are the formal economy's backbone.

- The State Bank of Pakistan states that SMEs "constitute over 90 percent of estimated 3.2 million
  business enterprises in the country" and "contribute 30 percent to GDP of the country and 25
  percent in export earnings" ([SBP, Policy for Promotion of SME Finance](https://www.sbp.org.pk/assets/document/publications/PolicyPromotionSME-Finance.pdf)).
- A June 2026 government press release puts the MSME universe higher: "approximately 7.14 million
  MSMEs", contributing "nearly 40 percent of GDP, 30 percent of exports" and employing "more than
  80 percent of the non-agricultural workforce"
  ([PID, World MSME Day 2026](https://pid.gov.pk/site/press_detail/33102)).

The two figures are not the same measurement and should not be presented as a contradiction. The
SBP figure counts registered business establishments in the formal economy; the government figure
is a broader MSME estimate that includes the informal sector. The gap between them is itself the
finding: most of the country's commerce is not a registered firm with a system.

The World Bank's Enterprise Survey for Pakistan interviewed 1,300 business owners and top managers
between May and December 2022. Among the indicators relevant here:

- 44.6% of firms compete against unregistered or informal firms.
- Only 58.4% of firms were formally registered when they started operating in the country.
- 50.7% of firms experienced electrical outages, with small firms (5-19 workers) reporting a
  median of 22 outages in a typical month.
- 2.1% of firms have a bank loan or line of credit, against 92.4% with a checking or savings
  account.

([World Bank Enterprise Surveys, Pakistan 2022 Country Profile](https://www.enterprisesurveys.org/content/dam/enterprisesurveys/documents/country/Pakistan-2022.pdf))
Note the survey's own scope limit: firms with fewer than five employees are ineligible, so these
are formal-sector firms. The very smallest shops, which are the ones we are targeting, are outside
this sample.

## 2. Where the orders actually arrive

WhatsApp is the order channel, not an optional extra channel.

- An account enumeration study from the University of Vienna counted 98,277,665 active WhatsApp
  accounts with Pakistani phone numbers in 2024-2025, the seventh largest country total
  ([WHAMetrics, WhatsApp Statistics](https://www.whametrics.com/research/whatsapp-statistics)).
  The same source is careful about what that means: an account is a registered phone number, one
  person can hold several, and it is not a count of people.
- A survey of 250 students and 250 professionals in Karachi found 96.8% of students and 91.6% of
  professionals use WhatsApp
  ([Journal of Mass Communication, comparative study of WhatsApp and SMS in Karachi](https://distantreader.org/stacks/journals-ojs/jmcd/jmcd-44.pdf)).
- Globally, more than 3 billion people use WhatsApp each month, and the researchers' enumeration
  found 9.0% of active accounts were business accounts
  ([WHAMetrics](https://www.whametrics.com/research/whatsapp-statistics)).

Published Pakistani WhatsApp user counts range widely, from roughly 50 million to roughly 100
million, depending on the measure and the source. We use the account count above because it is
traceable to a named study, and we do not quote a single "users" number as if it were a
person count.

Practitioners describe the resulting operating pattern directly. An account of digitising
Pakistani small businesses states: "Orders arrive through phone calls or WhatsApp. Sales are
recorded in notebooks. Inventory is managed from memory or spreadsheets. Payments are collected in
cash. Customer information exists in personal contact lists. Invoices are created manually"
([Gulfam Mustafa, The Opportunity in Digitising Pakistan's Small Businesses](https://gulfam.net/writing/the-opportunity-in-digitising-pakistans-small-businesses)).
A Pakistani POS vendor describes the same drift from the shop's side: "Your system - or your
notebook - says you have 20 pieces of a product. A customer wants 12. You take the order, then go
to the shelf and find 7" ([Revebe, Business Pain Points in Pakistan](https://revebe.com/blog/business-pain-points-pakistan-2026)).
These are vendor and practitioner accounts, not a representative survey, and we treat them as
illustrative rather than as prevalence estimates.

## 3. Language reality

The customer does not write in English, and does not write in Urdu script either.

- A Gilani Research Foundation survey conducted by Gallup Pakistan found that 37% of people used
  Roman Urdu to text anyone from cellphones, while 15% used Urdu in Arabic script and 17% often
  sent messages in English
  ([PMC, Depression detection with machine learning of structural and non-structural dual languages](https://pmc.ncbi.nlm.nih.gov/articles/PMC11294929/)).
- Urdu is the national language and lingua franca, but the 2023 census recorded Urdu as the mother
  tongue of 9.25% of the population, behind Punjabi at 37.0%, Pashto at 18.1%, Sindhi at 14.3% and
  Saraiki at 12.0%
  ([Languages of Pakistan, citing the 2023 census](https://en.wikipedia.org/wiki/Languages_of_Pakistan)).

The practical consequence is that an agent that only accepts English, or only accepts Urdu in
Arabic script, fails on the majority of messages. Roman Urdu, Urdu script and English all have to
work, and the reply has to come back in the language the customer used.

## 4. Why the existing tools do not get adopted

Two separate barriers: the tools are not shaped for this business, and the messaging layer itself
now costs money.

Local POS and accounting products do exist and are not expensive in absolute terms:

| Product | Stated entry price | Source |
| --- | --- | --- |
| Apna Munshi, kiryana pack | Rs 399/month or Rs 3,999/year | [apnamunshi.com/pricing](https://apnamunshi.com/pricing) |
| Nafaa, kiryana | paid plans from Rs 1,500/month | [nafaa.pk/industries/kiryana](https://nafaa.pk/industries/kiryana) |
| theDukanPOS | from PKR 2,500/month | [thedukanpos.com](https://thedukanpos.com/) |
| BillingApp | PKR 1,850/month Basic, PKR 3,900/month Standard | [billingapp.pk](https://billingapp.pk/) |
| PaakiShop | PKR 6,000/month | [paakishop.com](https://paakishop.com/blog/kiryana-store-management-software-pakistan) |
| TilvoTrade | free Starter plan, paid plans above it | [tilvotrade.com](https://tilvotrade.com/) |

The barrier is therefore not the licence fee. It is that these are counter-first products: a
barcode, a billing screen, a khata ledger. A shop that also takes orders by phone or WhatsApp
still has to copy the order into the POS by hand. PaakiShop's own comparison table puts the
alternatives as "Excel / Paper - PKR 0 (but losses huge)" and "Old Desktop Software - PKR
10,000-50,000 one-time", and describes the shops as running on a register, a khata notebook, a
calculator and a WhatsApp group with suppliers. TheDukanPOS describes the same starting point:
"Most shop owners in Pakistan still juggle a register, a khata notebook, a calculator and a
WhatsApp group with suppliers."

The international tools are priced and shaped for a different market: Shopify POS starts at $39
per month with POS Pro at $89 per month per location, plus 2.6% + 10c on in-person card payments
([Shopify POS pricing](https://www.shopify.com/pos/pricing)).

The messaging layer has its own price tag. Meta moved from conversation-based to per-message
billing on 1 July 2025, charges only for messages sent from a business to a user, does not charge
for inbound messages, and makes service conversations free from 1 November 2024
([Meta for Developers, Pricing on the WhatsApp Business Platform](https://developers.facebook.com/documentation/business-messaging/whatsapp/pricing/)).
Pakistan appears in the published rate card. A business that wants proactive outreach, or any
message after the 24-hour customer service window closes, pays per message. That makes
"just send an agent to every customer" an expensive design, and it makes the human-approval step
for risky outbound actions a practical requirement rather than a nice-to-have.

## 5. Connectivity and devices

The deployment target is a mid-range Android phone on a mobile connection, often with power
interruptions.

- Pakistan had 190 million cellular connections (75.2% of the population) and 116 million
  internet users (45.7% penetration) in early 2025, with 74.0% of mobile connections broadband
  capable ([DataReportal, Digital 2025: Pakistan](https://datareportal.com/reports/digital-2025-pakistan)).
- The Pakistan Telecommunication Authority's 2025-26 report records 210.6 million telecom
  connections, 164.2 million broadband subscriptions, cellular coverage reaching 94% of the
  population and 3G/4G reaching 90%, with 96% of households reporting that they own a mobile
  phone ([Techjuice, reporting the PTA Annual Report 2025-26](https://www.techjuice.pk/pakistans-telecom-sector-revenue-rises-11-to-rs1-289-trillion-in-fy2025-26/)).
- Average mobile spend per user is Rs 349 per month and average mobile data use is 8.9 GB per
  month, from a summary of the same PTA annual report
  ([Pakera, PTA Annual Report 2025-26](https://pakera.pk/pta-annual-report-2025-26-key-numbers-5g-coverage-pakistan/)).
- The Pakistan Economic Survey 2024-25 records 199.9 million total telecom subscribers and
  broadband penetration of 59.8% as of March 2025
  ([Pakistan Economic Survey, chapter 25](https://www.finance.gov.pk/survey/chapter_25/15_Information_Technology.pdf)).
- Half of surveyed firms reported electrical outages, with a median of 22 per month for small
  firms ([World Bank Enterprise Surveys, Pakistan 2022](https://www.enterprisesurveys.org/content/dam/enterprisesurveys/documents/country/Pakistan-2022.pdf)).

Two design consequences follow: the agent and the dashboard must work on a phone over mobile data,
and the system must tolerate the connection dropping, which is also why the product's first job is
to work inside WhatsApp, where the customer and the owner already are.

## 6. What we heard, and what we are assuming

Sourced facts, restated as claims we build on:

1. The formal SME sector is roughly 3.2 million establishments and over 90% of registered
   businesses, with a broader MSME estimate near 7.14 million.
2. WhatsApp is where orders are taken, with around 98.3 million registered WhatsApp accounts in
   Pakistan.
3. Roman Urdu is the most common way to text, ahead of Urdu script and English.
4. Existing local POS products are cheap but are counter-first, so the WhatsApp order still has to
   be typed in twice.
5. Outbound business messaging now costs money per message, so uncontrolled agent outreach is not
   an option.
6. Coverage is broad but not universal, outages are common, and the device is usually a phone.

Our own product assumptions, which the sources do not establish:

- That a shop owner will attach their own WhatsApp number to a third-party tool. We assume it
  because the alternatives are worse, but we have no survey of Pakistani shop owners on this
  point.
- That an owner will approve a queued action faster than they would have done the task themselves.
  Untested.
- That the four templates (kiriana, clinic, boutique, services) cover the shops that would adopt
  this in the first wave. We picked them because they span the four judging tracks, not because of
  a market survey.
- That the agent's tool calls are legible to an owner as "work being done". This is a design
  bet, tested only by our own demo.

## 7. Claims we could not verify

- No reliable figure for the number of Pakistani SMBs that currently use a formal ERP or accounting
  package. Numbers circulating on social media ("only 12% have ERP") have no traceable source, so
  we do not use them.
- No verified survey of Pakistani small-shop owners on how many hours they spend taking orders by
  phone or WhatsApp. The World Bank survey covers firms with five or more employees and does not
  ask this.
- No verified per-message WhatsApp rate for Pakistan from Meta's published rate card. The rate
  card is downloadable and varies by category and volume tier; we did not open the Pakistan
  tariff, so we do not quote a number.
- No verified count of how many WhatsApp accounts in Pakistan are business accounts specifically.
  The 21.7% figure circulating in Pakistani press traces to the same enumeration study as the
  98.3 million count, but we could not confirm it in the study's own published figures, so we
  quote only the global 9.0% figure.
