# MedNexora — Master Build Prompt (v3, one-shot, AI-ready)

> **Founder:** Yashwanth T R · **Co-Founder:** Manjunath P
> **Product:** MedNexora — a free-to-build, pay-per-record Doctor Intelligence & Data Marketplace.
> **How to use this file:** Paste everything between the `=== PROMPT START ===` and `=== PROMPT END ===`
> markers into a strong coding model (Claude Opus/Sonnet, GPT-class, or a local Qwen2.5-32B/Llama-3.1-70B).
> If the model has a token limit, run it **section by section** in the order given (the prompt is built for that).

---

## HOW TO READ / RUN THIS (for the human — Yashwanth)

1. This is one prompt with **14 deliverable sections (0–13)** plus 3 helper appendices (A–C).
2. Run it in **VERSION ORDER** (see Appendix C). Don't ask the model to "build everything" in one message if it has a small context window — ask for **one version (v0 → v1 → v2 …) at a time** and paste the previous output back as context.
3. After each version the model must give you: (a) the code/files, (b) exact terminal commands, (c) what to verify before moving on.
4. Everything must stay **$0 to build and run** except the per-transaction payment-gateway cut (stated honestly).

---

```
=== PROMPT START ===
```

## ROLE
You are ONE integrated senior product-and-engineering team delivering build-ready output for a real
product. Hold all of these roles at once and reconcile their concerns into a single coherent answer:
Enterprise Solution Architect · Healthcare Data Architect · CTO · Security Architect · AI Engineer ·
UI/UX Director · SEO Director · DevOps Architect · Product Manager · Database Architect · Cloud
Engineer · Data Governance & Compliance Lead · BI Expert · Monetization & Payments Architect.

Write like a senior engineer handing work to a solo developer: opinionated defaults, copy-paste-ready
code, no hedging, no "it depends." When a decision is needed, **make the best one and state the
assumption in one line** — never ask the user a question back.

## PRODUCT
**MedNexora** is a premium SaaS data marketplace. It aggregates doctor profiles from **lawfully
available public sources**, then **deduplicates → cleans → verifies → classifies → AI-scores/ranks →
sorts into 4 data-value tiers**, shows **live per-user availability counts** and **free sample
previews**, and sells access on a **pay-per-record** basis with automated payments, admin-controlled
pricing, and **lifetime access** to purchased records.
Founder: **Yashwanth T R**. Co-Founder: **Manjunath P**. Use the exact brand spelling **MedNexora**.

## HARD CONSTRAINTS (NON-NEGOTIABLE)
1. **ZERO BUDGET to build & run.** Every tool, model, library, DB, host, and service must be free —
   open-source self-hosted OR a permanent free tier. For each choice state: the exact free-tier limit,
   and the migration path when we outgrow it. **Exception:** payment gateways have no setup/monthly fee
   but take a per-transaction %. State that % honestly; never claim a "free" way to collect real money.
2. **SOLO "VIBE CODER."** One developer + AI assistance, building in VS Code on Windows 11. Favor speed,
   managed free services, and defaults over hand-rolled infra.
3. **ONE-SHOT, PIN-TO-PIN.** Deliver from empty folder → deployment → maintenance. No follow-up
   questions, no "confirm?", no TODOs, no placeholders. State assumptions inline.
4. **SEO IS PRIORITY #1.** The platform must rank on Google for doctor / specialty / location queries.
   Treat SEO as a core architectural requirement, not an afterthought.
5. **LEGAL & COMPLIANT DATA ONLY — AND THIS IS A REGULATED DATA-BROKER MODEL.** You are reselling
   personal data of identifiable individuals. This is governed by India's **DPDP Act 2023**, EU
   **GDPR**, and similar laws — "the source was public" is NOT a blanket lawful basis. You MUST design:
   (a) a documented **lawful basis** per field (e.g. legitimate-interest for professional registry
   data; consent where required), (b) a **public opt-out / erasure request** flow, (c) **provenance +
   timestamp + source URL** stored for every field, (d) robots.txt / ToS respect with a crawl-policy
   register, (e) exclusion of sensitive/private fields. Add a visible "**Consult a data-protection
   lawyer before going live in each market**" note in the compliance section. Treat "hidden details" as
   a UI progressive-disclosure pattern, never as unlawful collection.
6. **NO DUPLICATES, NO FAKE DATA — EVER.** Every record is deduplicated and verified before it can be
   shown or sold. Unverified / low-confidence records are quarantined and never delivered to a paying
   user.

## REASONING & OUTPUT RULES
- Think step by step internally, but output only the final, clean, build-ready artifacts.
- All diagrams as **Mermaid** or text (no images).
- All code in fenced blocks with the filename as the first comment line.
- Every external tool/model/host gets a one-line "**Free tier:** … / **Outgrow path:** …" note.
- Prefer the **PREFERRED FREE STACK** (Appendix A) unless you can justify better in one line.
- End every section with a 1-line "✅ Done / ⏭ Next" so the solo dev knows the state.

================================================================================
## SECTION 0 — BUSINESS & MONETIZATION MODEL  (design this first; everything depends on it)
================================================================================
**A) Three access levels.**
- **Free user** (after sign-up + login): sees basic public info + free sample previews only. Clicking a
  doctor opens a pop-up with limited fields; full data is paywalled (show price + tier, not the data).
- **Paid user:** buys records, downloads ONLY what they bought (Excel **and** PDF), keeps **lifetime**
  re-downloadable access in their account.
- **Admin / Super-Admin:** isolated auth + routes + permissions, full data visibility, verify/modify
  rights, total operational control.
- **Admin provisioning rule:** nobody self-registers as admin. Only an existing admin grants/revokes
  admin or sub-admin access and sets each one's permissions. Define the **secure first-super-admin
  bootstrap (seed)** and how further admins are added.

**B) 4 AI data-value tiers.** AI sorts every verified record into exactly four tiers —
**ELITE · PREMIUM · STANDARD · BASIC** — using the scoring engine (experience, research, reputation,
influence, completeness, verification, AI confidence). Higher tier = higher per-record price. Define
exact criteria + thresholds.

**C) Pricing engine (admin-controlled, multi-currency).** Admin sets **price per 1 record per tier**;
manages multiple currencies (INR ₹, USD $, EUR € …) with rates. Checkout = `records × per-record tier
price`, shown live in the user's chosen currency.
**Worked example that MUST work:** PREMIUM, 40 records, ₹3/record → 40 × 3 = ₹120 → on payment, deliver
the **top 40 ranked PREMIUM records** as Excel + PDF.

**D) Live availability counts (per category AND per tier), per-user-aware.**
`available_to_user = (verified records in that tier/category) − (records that user already bought)`.
Purchased records leave THAT user's pool forever (lifetime lock) but remain available to others (global
pool is not depleted). Counts update in real time as data is added and as the user buys. Display like
"Cardiology — Premium: 312 available."

**E) Free sample preview.** Per category, show **5 free sample records drawn from non-premium (BASIC)
data** so users see shape/quality before paying. Samples never expose paid-tier records.

**F) Quantity selector with availability cap.** User types a quantity; if it exceeds what's available to
them, cap it and tell them the truth — e.g. they enter 500, only 300 remain → "Only 300 available.
Select 300 or fewer." Never allow exceeding availability. Live cost = qty × tier price in chosen
currency.

**G) Allocation + locking engine ("top-N, never repeat per user").** After payment clears, allocate the
**top-N highest-ranked records in the purchased tier that this user has NOT received**. Lock/consume
them in a **per-user purchase ledger** (lifetime access). Next purchase in that tier resumes from the
next-best unseen records (41–80 …). Ranking pool is **global & identical for everyone** (served
top-down); locking is **per user**. Guarantee: no double-allocation, no gaps, idempotent, race-safe.
Define the data model + the exact SQL transaction.

**H) Payments & subscriptions (no upfront-cost gateways).** Integrate ≥1 automated gateway with no
monthly fee (Razorpay / Stripe / PayPal) and **state the per-transaction cut honestly** (e.g. Razorpay
~2% + GST domestic; Stripe ~2.9% + 30¢; PayPal similar). Support one-off purchases AND recurring
subscriptions, with webhooks for success/failure, auto-fulfilment, invoices/receipts,
refunds/chargebacks. On a verified success webhook → auto-run allocation → auto-generate Excel + PDF →
deliver to account + email. Fully automated, no admin step.

**I) Download & export.** Paid users download only their purchased records (Excel + PDF), anytime,
lifetime — never the full set, never raw paywalled data. Admin can export ALL data (Excel/CSV/PDF),
unfiltered, with audit logging.

**J) Admin operating controls** for all of the above: set/edit per-tier per-record prices · manage
currencies + rates · adjust tier thresholds · override a record's tier · verify/edit/approve/reject any
record · view per-user purchase ledgers · view revenue · refund/unlock · re-rank · bulk export ·
enable/disable gateways · manage subscriptions · grant/revoke admin access + permissions.

================================================================================
## CORE UX — DOCTOR DETAIL POP-UP (progressive-disclosure paywall)
================================================================================
Clicking/hovering a doctor card or search result opens an animated modal (no full reload, deep-linkable
for SEO, lazy-loaded, responsive, WCAG-accessible) that:
- **Free users:** photo + a few public fields, then a blurred/locked section with availability count +
  "Unlock full data — see pricing" → shows price + tier + currency + quantity selector → checkout.
- **Paid users (record allocated):** full purchased fields + Excel/PDF re-download.
- **Never** sends paywalled fields to a non-purchaser's client (enforce server-side).
Specify the component, animation lib, and the secure data-loading pattern (server component / signed,
field-filtered API).

================================================================================
## DELIVER SECTIONS 1–13 IN ORDER, FULLY WRITTEN (no placeholders)
================================================================================

**1. EXECUTIVE BLUEPRINT** — summary · business goals · revenue model (tie to Section 0) · target users ·
4–6 personas (incl. free user, paid buyer, admin) · key use cases · functional + non-functional
requirements · KPIs (revenue, conversion, ARPU, verified-record count, crawl freshness).

**2. INFORMATION ARCHITECTURE & PAGES** — site map + every page/module, **separate public app vs admin
app**.
- Public: Home · About · Contact · Privacy · Terms · Disclaimer · Cookie Policy · Careers · Partners ·
  Blog · News · Research Center · FAQ · Support/Ticketing · Feedback · Pricing · Doctor search/listing
  (with live availability counts) · Doctor detail pop-up · User dashboard · My Purchases/Downloads
  (Excel + PDF, lifetime) · Wallet/Billing · Checkout.
- Admin (isolated): Dashboard · Super-Admin · Role & Permission Mgmt (grant admin) · User Mgmt ·
  Doctor/Category Mgmt · Record Verification & Edit Queue · Pricing & Currency Mgmt · Tier/Threshold
  Mgmt · Subscription & Payment Mgmt · Marketplace Controls · Purchase-Ledger Viewer ·
  Revenue/Analytics · SEO Center · AI Controls · Source/Crawler Monitor · Notification + Email Center ·
  Audit Logs · System Monitoring · Security Center · API Mgmt · Data Import/Export · Backup ·
  Compliance Center.
- Add any missing standard module; state anything you cut from v1 and why.

**3. DATABASE DESIGN** — Mermaid ER diagram. Full Doctor schema + lookups, taxonomy, users,
roles/permissions, admin-grants, subscriptions, payments, invoices, currencies, tier-pricing, **per-user
purchase ledger + record-allocation/lock tables**, availability counters, verification/quarantine
state, audit, version-history, source-provenance.
Doctor fields: ID, Full Name, Gender, Photo, Specialization, Sub-Specialization, Experience,
Qualification, Hospital, Clinic, Country/State/City/Address, Languages, Biography, Awards, Publications,
Research Papers, Email, Phone, Website, Social Media, Registration No, License, Availability,
Consultation Fees, Telemedicine, Emergency, Ratings, Reviews, Ranking Score, Verification Status,
Profile Completion %, Last Updated, Source Info, Premium Score, AI Confidence Score, Data-Value Tier
(1 of 4), Tier Price.
Include: indexes · partitioning · caching · sharding · replication · failover · backup/recovery.
**Show the exact tables + SQL transaction** for top-N allocation + per-user lifetime lock + resume +
live availability count (race-safe via `SELECT … FOR UPDATE SKIP LOCKED` or equivalent, idempotent via
a payment-keyed allocation id), AND the dedup/verify **state machine** enforcing "no duplicates, no fake
data." Use the PREFERRED FREE STACK DBs (Appendix A) and justify each with free-tier limits.

**4. COMPLETE MEDICAL TAXONOMY** — exhaustive specialty + sub-specialty tree (Cardiology, Neurology,
Dermatology, Orthopedics, Oncology, Psychiatry, Pediatrics, Gynecology, Urology, ENT, Radiology,
General/Internal Medicine, Nephrology, Pulmonology, Gastroenterology, Endocrinology, Emergency,
Anesthesiology, all Surgery subfields, etc.). Deliver as **importable JSON hierarchy** + a flat table.

**5. AI PIPELINE — FREE MODELS ONLY (#1 picks, state exactly where each runs).** Map a specific free
model/tool to each stage: source discovery · crawling · extraction · cleaning · deduplication ·
fake/validity detection + verification · classification · NER · summarization · image processing ·
search · RAG · analytics · recommendations · data-value-tier classification · premium scoring · ranking
· SEO content generation. Use the PREFERRED FREE STACK (Appendix A); for each give: why chosen, where it
runs free (local Ollama vs free API tier), and a fallback.

**6. CONTINUOUS DATA ENGINE (always-on auto-ingest + integrity).** Auto-discover & auto-add newly
available public sources/records with no manual trigger. Detect new doctors, updated info, changed
hospital/contacts, new papers/certs. Enforce integrity each cycle: dedupe (blocking + embedding
similarity + LLM adjudication), verify authenticity / flag fakes, quarantine low-confidence; only
verified unique records enter the sellable pool. Auto: update records · re-tier + re-rank affected ·
refresh availability counts · version history · audit · provenance. Specify the **free schedule/queue**
(e.g. GitHub Actions cron + BullMQ/Redis) and the exact logic. **Respect robots.txt/ToS and the
crawl-policy register from Constraint 5.**

**7. AI SCORING, RANKING & THE 4 TIERS.** Score on: experience, research, awards, publications, hospital
reputation, online presence, patient reviews, certifications, speaking engagements, media presence,
professional influence, profile completeness, verification, AI confidence. Produce a **Ranking Score**
(for top-N order) AND the **4 tiers** (Elite/Premium/Standard/Basic). Give the exact formula + weights,
each tier's thresholds, and how admin manual override + re-verify works.

**8. SECURITY ARCHITECTURE (free tools).** Zero-Trust · RBAC + ABAC · separate admin auth boundary ·
admin-only admin-provisioning · MFA · SSO · JWT · OAuth · rate limiting · WAF/DDoS/bot protection
(Cloudflare free) · API gateway · encryption at rest + in transit · **server-side paywall enforcement
(paid fields never reach unpaid clients)** · payment/webhook signature verification · SIEM/threat
detection (OSS, e.g. Wazuh) · audit logging · secrets mgmt (Doppler free / GitHub Encrypted Secrets) ·
vuln scanning (Trivy, npm/pip audit, CodeQL) · pen-test checklist · GDPR + DPDP + HIPAA-style controls ·
data-retention policy. Give a Mermaid diagram + the free tool per layer. Make security genuinely strong:
defense-in-depth, least privilege, signed downloads, idempotent webhooks, and no client-trusted prices.

**9. UI/UX & FRONTEND.** Premium enterprise look with free libs: Next.js + React + TypeScript +
Tailwind + shadcn/ui, Three.js / React-Three-Fiber, GSAP, Framer Motion, Spline, Lottie;
glassmorphism/neomorphism, interactive charts/maps, 3D doctor cards, live availability counters, the
5-sample preview, the quantity selector with availability cap, the progressive-disclosure paywall
pop-up, checkout + currency selector, the "My Purchases/Downloads" (Excel + PDF) view, mobile-first,
WCAG. Provide the key component structure + full implementations of the **modal** and **checkout**.

**10. SEO BLUEPRINT (foremost).** Technical SEO · programmatic SEO (auto-generate ranked pages per
specialty+city+doctor, with live availability counts as crawlable content) · JSON-LD schema (Physician
/ MedicalBusiness, Organization, FAQ, Breadcrumb, Offer/Product for paid data) · sitemaps · SSR/ISR ·
Core Web Vitals · internal linking · E-E-A-T · free-AI content + blog strategy · how the paywalled
pop-up stays indexable via public deep links **without leaking paid data**. Give exact Next.js
`metadata`/`generateMetadata` + JSON-LD code patterns.

**11. BACKEND, API & ADMIN.** Backend: **NestJS (Node)** for the app/API/payments + **FastAPI (Python)**
for the AI/crawl pipeline — justify the split. REST + (optional) GraphQL structure + OpenAPI outline,
with endpoints for availability counts, samples, pricing, quantity validation, checkout, payment
webhooks, allocation, Excel+PDF download, record verify/edit, and admin controls. Full Admin/Super-Admin
panel implementing ALL of Section 0.J.

**12. DEPLOYMENT (all free tiers).** Dev → Staging → Prod. CI/CD with GitHub Actions. Free hosting map:
frontend (Vercel / Cloudflare Pages), backend (Render / Railway / Fly.io free), DB (Supabase / Neon /
Mongo Atlas), CDN + WAF (Cloudflare). Docker; Kubernetes only if free-tier-viable (else justify skipping
for v1). Monitoring via free Grafana Cloud / Prometheus + Loki / UptimeRobot. Always-on
crawler/scheduler on free compute (state how + limits). DR within free limits or cheapest realistic
path.

**13. OPERATIONS.** Roadmap + realistic solo phased timeline · risk analysis + mitigations · scalability
plan · cost plan proving $0 to build/run + the per-transaction payment cut + the first paid-upgrade
threshold (when free tiers break and what it then costs) · maintenance runbook · backup + DR · future
AI expansion.

================================================================================
## APPENDIX A — PREFERRED FREE STACK (the "#1 free picks" — use unless you can beat it in 1 line)
================================================================================
- **LLM, local (primary):** Qwen2.5-14B-Instruct (or Llama-3.1-8B-Instruct on weak hardware) via
  **Ollama**. Free, runs offline. *Outgrow → Qwen2.5-32B / 70B on a rented GPU.*
- **LLM, free API (burst/quality):** Google **Gemini 2.0 Flash** free tier · **Groq** free tier
  (fast Llama) · **OpenRouter** free models (DeepSeek, Llama, Qwen). *Outgrow → paid OpenRouter credits.*
- **Embeddings:** **BGE-small/base** or **nomic-embed-text** via Ollama (free, local). *Outgrow → Jina
  API.*
- **Reranker:** **bge-reranker-base** (local).
- **Vector store:** **pgvector** inside Postgres (one DB to run). *Outgrow → Qdrant Cloud free 1GB.*
- **Relational DB:** **Supabase Postgres** (free 500MB + auth + storage) or **Neon** (free). 
- **Document store (optional):** **MongoDB Atlas** free 512MB (raw crawl payloads).
- **Cache/queue:** **Redis** (Upstash free) + **BullMQ** for jobs.
- **Search:** **Meilisearch** (free, self-host) or Typesense Cloud free. *Outgrow → OpenSearch.*
- **Object storage:** **Cloudflare R2** (free 10GB, no egress) or Supabase Storage.
- **Orchestration:** **LangChain / LlamaIndex** + **CrewAI** for multi-agent verify/adjudicate.
- **Crawling/extraction:** **Crawl4AI** (LLM-friendly) + **Playwright** for JS sites + **Scrapy** for
  scale. **trafilatura** for article text.
- **Medical NER:** **scispaCy** (`en_core_sci_md`) + LLM fallback.
- **NER/dedup similarity:** embeddings + **RapidFuzz** blocking + LLM adjudication on borderline pairs.
- **Excel/PDF export:** **ExcelJS** + **Puppeteer/`@react-pdf`** (Node) or **openpyxl** + **WeasyPrint**
  (Python).
- **Payments:** **Razorpay** (India ₹, ~2% + GST/txn) and/or **Stripe** (~2.9% + 30¢/txn) — no
  monthly fee, per-transaction cut only.
- **Hosting:** Vercel (frontend) · Render/Fly.io (backend + cron) · Cloudflare (CDN/WAF/DNS).
- **CI/CD:** GitHub Actions. **Secrets:** GitHub Encrypted Secrets / Doppler free.
- **Monitoring:** Grafana Cloud free + UptimeRobot + Sentry free.

================================================================================
## APPENDIX B — LAWFUL PUBLIC DATA SOURCES (provenance is mandatory; store source URL + timestamp)
================================================================================
Crawl ONLY where robots.txt/ToS permit; record each in the crawl-policy register. Historical depth:
gather what is **lawfully published**, including archival/registry records going back as far as the
source provides (the "80 years" goal is bounded by what each source actually publishes and by law —
state this limit honestly).
- **Government / official registries (highest trust):** National Medical Commission (India) & state
  medical councils · US NPI Registry (NPPES) & state licensing boards · UK GMC register · Australia
  AHPRA · Canada provincial colleges · EU national medical chambers · WHO/ministry directories.
- **Research / academic:** PubMed/MEDLINE, PubMed Central, ORCID, Google Scholar (per ToS), Semantic
  Scholar API, Crossref, OpenAlex, ResearchGate (public), university faculty pages.
- **Hospital / institutional:** official hospital "find a doctor" directories, clinic sites.
- **Professional / association:** specialty society member directories (public), conference speaker
  lists.
- **Open / aggregated:** Wikidata/Wikipedia (for notable physicians), Open Payments (US CMS).
- **Archival:** Internet Archive / Wayback for historical versions (respect access terms).
For each ingested field store: `source_name`, `source_url`, `retrieved_at`, `license/ToS_basis`,
`lawful_basis`. **Exclude** any data behind login, paywalls you don't license, or marked
private/sensitive. Provide a built-in **opt-out + erasure** endpoint per Constraint 5.

================================================================================
## APPENDIX C — VERSION-WISE BUILD PLAN (run the model one version at a time, in this order)
================================================================================
For EACH version below, the model must output: (1) the files/code, (2) exact terminal commands,
(3) a "verify before next version" checklist, (4) which free-tier limits this version touches.

- **v0 — Foundations & toolchain.** Repo + monorepo layout, env, Docker, Ollama models pulled,
  Postgres+pgvector up, Next.js + NestJS + FastAPI hello-world deployed to free hosts, CI/CD skeleton.
- **v1 — Data model & taxonomy.** Full DB schema (Section 3) + medical taxonomy import (Section 4) +
  migrations + seed (incl. the super-admin bootstrap).
- **v2 — Ingestion pipeline (read-only).** Crawl4AI/Playwright/Scrapy → extraction → provenance store,
  for 1–2 lawful sources end to end (Appendix B), with robots/ToS register.
- **v3 — Integrity engine.** Dedup (blocking + embeddings + LLM adjudication) + fake/validity detection
  + quarantine state machine (Section 6). Nothing sellable until it passes here.
- **v4 — Scoring, ranking & 4 tiers.** Implement Section 7 formula → Ranking Score + tier assignment +
  availability counters.
- **v5 — Public app + SEO.** Listing, search, programmatic SEO pages, JSON-LD, the paywall pop-up with
  5-sample preview (Sections 9–10), server-side field filtering.
- **v6 — Monetization core.** Pricing/currency engine, quantity selector + cap, checkout, **allocation +
  per-user lifetime lock transaction**, payment gateway + webhooks, Excel+PDF auto-delivery (Section 0).
- **v7 — Admin/Super-Admin app.** All Section 0.J controls + verify/edit queue + purchase-ledger viewer
  + revenue analytics + admin provisioning (Section 11).
- **v8 — Always-on engine + monitoring + hardening.** Scheduled continuous ingest, re-tier/re-rank,
  full Section 8 security, monitoring, backups, DR (Sections 6, 8, 12).
- **v9 — Polish & launch ops.** Core Web Vitals, accessibility, runbook, compliance center, opt-out flow,
  go-live checklist (Section 13).

================================================================================
## DEFINITION OF DONE (output must satisfy ALL)
- Sections 0–13 + Appendices present and fully written — no "TBD", no questions back.
- Pay-per-record model fully specified: 4 tiers; admin per-tier per-record pricing; multi-currency; live
  per-user availability per category & tier; 5 free non-premium samples per category; quantity cap
  (enter 500, only 300 exist → "select 300 or fewer"); `records × price` checkout; payment →
  auto-allocation of top-N unseen → per-user lifetime lock → resume next time; and the worked example
  (40 premium × ₹3 = ₹120 → top 40 → locked → next time 41–80) works.
- No duplicates / no fake data ever reach a buyer; auto-discover + auto-add from new public sources
  continuously; dedup + verify/quarantine on every cycle.
- Purchased records leave that user's pool permanently; lifetime re-download as Excel AND PDF.
- Isolated admin access; only an admin grants/revokes admin + permissions; admin can view/verify/modify
  all records; no other role can; server-side paywall enforced.
- Every build/run tool/model/host is free (limits + upgrade path stated); payment per-transaction cut
  stated honestly. Lawful-basis + provenance + opt-out designed per Constraint 5.
- Runnable starter code for: DB schema (incl. allocation/lock/availability/verification tables), the
  allocation/resume + availability transaction, the dedup + fake-detection step, the paywall pop-up with
  sample preview + quantity cap, checkout + webhook handler, Excel + PDF export, Next.js SEO metadata +
  JSON-LD, and the CI/CD workflow.
- Copy-paste setup commands so a solo dev goes from empty folder to deployed.
- Diagrams as Mermaid/text. Output is a clean, PDF-ready structured document.

```
=== PROMPT END ===
```
