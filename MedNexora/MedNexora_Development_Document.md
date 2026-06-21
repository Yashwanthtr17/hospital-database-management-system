# MedNexora — Detailed Development Document

<div class="cover-meta" markdown="1">

**Doctor Intelligence & Pay-Per-Record Data Marketplace**

| | |
|---|---|
| **Document** | Development & Architecture Specification |
| **Version** | 1.0 |
| **Date** | 13 June 2026 |
| **Founder** | Yashwanth T R |
| **Co-Founder** | Manjunath P |
| **Status** | Build-ready (v0 → v9 phased) |
| **Budget posture** | $0 to build & run (free tiers / OSS); payment gateway per-transaction cut only |

</div>

> This document is the executed blueprint of the MedNexora Master Build Prompt. It is organised so a
> single developer (AI-assisted, building in VS Code on Windows 11) can go from an empty folder to a
> deployed, SEO-first, compliant data marketplace. Diagrams are Mermaid; all code is copy-paste ready.

<div class="pagebreak"></div>

## Table of Contents

1. [Section 0 — Business & Monetization Model](#sec-0)
2. [Section 1 — Executive Blueprint](#sec-1)
3. [Section 2 — Information Architecture & Pages](#sec-2)
4. [Section 3 — Database Design](#sec-3)
5. [Section 4 — Complete Medical Taxonomy](#sec-4)
6. [Section 5 — AI Pipeline (Free Models)](#sec-5)
7. [Section 6 — Continuous Data Engine](#sec-6)
8. [Section 7 — AI Scoring, Ranking & 4 Tiers](#sec-7)
9. [Section 8 — Security Architecture](#sec-8)
10. [Section 9 — UI/UX & Frontend](#sec-9)
11. [Section 10 — SEO Blueprint](#sec-10)
12. [Section 11 — Backend, API & Admin](#sec-11)
13. [Section 12 — Deployment](#sec-12)
14. [Section 13 — Operations](#sec-13)
15. [Appendix A — Preferred Free Stack](#appendix-a)
16. [Appendix B — Lawful Data Sources](#appendix-b)
17. [Appendix C — Version-Wise Build Plan](#appendix-c)
18. [Compliance & Legal Notice](#compliance-notice)

<div class="pagebreak"></div>

<a id="sec-0"></a>
## Section 0 — Business & Monetization Model

MedNexora monetises **verified, de-duplicated doctor records** sold individually (pay-per-record). The
data is acquired only from lawfully available public sources, cleaned and verified by free AI, ranked,
and sorted into four data-value tiers. Everything else in the platform exists to serve this model.

### 0.1 High-level value flow

<pre class="mermaid">
flowchart LR
  A[Public sources<br/>govt registries, PubMed, ORCID] --> B[Crawl + Extract]
  B --> C[Dedup + Verify<br/>quarantine if low-confidence]
  C --> D[Score + Rank + Tier<br/>Elite/Premium/Standard/Basic]
  D --> E[Sellable pool<br/>global ranked, per-user lock]
  E --> F[Free user: samples + price only]
  E --> G[Paid user: top-N unseen records<br/>Excel + PDF, lifetime]
  E --> H[Admin: full visibility + controls]
</pre>

### 0.2 Three access levels

| Role | Sees | Can do | Auth boundary |
|---|---|---|---|
| **Free user** | Basic public fields + 5 free BASIC samples/category; price + tier + availability | Browse, preview, buy | Public app, standard JWT |
| **Paid user** | Everything a free user sees **plus** the specific records they purchased | Re-download owned records (Excel + PDF) forever | Public app, same JWT + purchase ledger |
| **Admin / Super-Admin** | All records, all fields, all ledgers, revenue | Verify/edit/approve/reject, set prices, grant admin, export all | **Isolated** admin app (separate subdomain, route, auth, RBAC+ABAC) |

**Admin provisioning rule.** No self-registration as admin. The **first super-admin** is created by a
one-time seed script gated by an environment secret (`SUPERADMIN_BOOTSTRAP_TOKEN`) that is rotated/
removed immediately after first run. Every subsequent admin/sub-admin is created **only** by an existing
admin through Role & Permission Management, with per-permission grants recorded in an immutable
`admin_grant` audit table.

### 0.3 The four data-value tiers

| Tier | Meaning | Typical signals | Relative price |
|---|---|---|---|
| **ELITE** | Top global authorities | High research output, awards, media, verified license, 95%+ completeness, AI confidence ≥0.9 | Highest |
| **PREMIUM** | Strong, well-documented professionals | Good experience + publications + verified registry + 80%+ completeness | High |
| **STANDARD** | Verified, useful, average documentation | Verified license + 60%+ completeness | Mid |
| **BASIC** | Verified but thin profiles | Minimal verified fields, used for free samples | Lowest / sample pool |

Tier is computed from the **Premium Score** (Section 7) against admin-tunable thresholds. Admin can
override any single record's tier (logged).

### 0.4 Pricing engine (admin-controlled, multi-currency)

- Admin sets a **price per single record, separately for each tier**, in a base currency.
- Admin manages a `currency` table with conversion rates; the UI shows live cost in the user's chosen
  currency.
- **Checkout total** = `quantity × per_record_price(tier)` converted to the chosen currency.
- The price is **never trusted from the client** — the server recomputes it at checkout and at webhook
  time.

**Worked example (must pass):** PREMIUM tier, 40 records, admin price ₹3/record →
`40 × 3 = ₹120`. On a verified payment of ₹120 the system allocates the **top-40 ranked PREMIUM records
this user has not yet received**, generates Excel + PDF, and delivers them to the account + email. The
next PREMIUM purchase resumes at rank 41–80.

### 0.5 Live, per-user availability counts

```
available_to_user(tier, category) =
    verified_records(tier, category)            -- global sellable pool
  - records_already_owned_by_user(tier, category)
```

- Shown per category and per tier, e.g. `Cardiology — Premium: 312 available`.
- The **global pool is never depleted** by one user's purchase; only that user's personal availability
  decreases (lifetime lock). Two users may receive overlapping top records; a single user never receives
  a duplicate of their own past purchase.
- Counts are materialised in a counter table and refreshed by triggers/jobs (Section 3) for O(1) reads.

### 0.6 Free sample preview

Each category exposes exactly **5 free sample records drawn only from the BASIC tier**. Samples are
served from a dedicated `sample_pool` view so paid-tier records can never leak. After viewing samples,
the user picks a tier + quantity.

### 0.7 Quantity selector with availability cap

The server validates every quantity request against `available_to_user`. If a user asks for 500 but only
300 remain, the API returns `{ requested: 500, available: 300, capped: 300 }` and the UI shows
**"Only 300 available. Select 300 or fewer."** The order can never exceed availability.

### 0.8 Allocation + locking engine ("top-N, never repeat per user")

After a payment webhook is verified, a single race-safe, idempotent transaction:

1. Computes the **top-N** highest-ranked records in the purchased tier/category that this `user_id` has
   **not** already in their ledger.
2. Inserts them into `purchase_item` (the per-user lifetime ledger), keyed by the payment id so a
   replayed webhook cannot double-allocate.
3. Returns the allocated record ids for export.

The ranking pool is **global and identical for everyone**; locking is **per user**. Implementation in
[Section 3.5](#sec-3).

### 0.9 Payments & subscriptions

- **Gateways (no monthly/setup fee, per-transaction cut only):** Razorpay (India, ~2% + 18% GST on the
  fee) and/or Stripe (~2.9% + ₹/30¢ equivalent per charge). PayPal as an optional third.
- One-off purchases **and** recurring subscriptions (subscription = a monthly record allowance or
  all-access window — admin configurable).
- **Webhooks** verify signature → mark payment captured → run allocation → generate Excel + PDF →
  deliver to account + email. Fully automated; no admin step.
- Invoices/receipts auto-generated; refunds/chargebacks unlock or reverse a ledger entry (logged).

### 0.10 Download & export

- Paid users download **only their purchased records** as Excel **and** PDF, any time, forever.
- Admins can export **all** data (Excel/CSV/PDF), unfiltered, with every export written to the audit log.

### 0.11 Admin operating controls (summary)

Set/edit per-tier per-record prices · manage currencies + rates · adjust tier thresholds · override a
record's tier · verify/edit/approve/reject records · view per-user purchase ledgers · view revenue ·
refund/unlock · re-rank · bulk export · enable/disable gateways · manage subscriptions · grant/revoke
admin access + granular permissions.

> ✅ **Done:** monetization fully specified. ⏭ **Next:** translate into product requirements (Section 1).

<div class="pagebreak"></div>

<a id="sec-1"></a>
## Section 1 — Executive Blueprint

### 1.1 Executive summary
MedNexora is a SEO-first SaaS that turns scattered, lawfully-public physician information into a clean,
verified, ranked, and tiered dataset, sold per record. A free AI pipeline (local Ollama models + free
API tiers) handles discovery, extraction, deduplication, verification, classification, scoring, and
content generation, so the platform runs at **$0 infrastructure cost** until it scales past free tiers.

### 1.2 Business goals
- Become the #1 organic search destination for "{specialty} doctors in {city}" style queries.
- Sell verified records with zero duplicates and zero fake data reaching a buyer.
- Operate at $0 fixed cost; revenue = per-record sales + subscriptions minus gateway %.

### 1.3 Revenue model
Pay-per-record (qty × per-tier price) + optional recurring subscriptions. Tied to [Section 0](#sec-0).

### 1.4 Target users
Recruiters & medical staffing, pharma/medtech sales & market research, journalists/researchers,
hospital partnerships, and B2B data buyers who need verified professional directories.

### 1.5 Personas

| Persona | Goal | Pain | How MedNexora helps |
|---|---|---|---|
| **Riya — Free Browser** | Evaluate data quality before paying | Doesn't trust scraped lists | 5 free samples, live counts, provenance badge |
| **Arjun — Paid Buyer (recruiter)** | Buy 200 verified cardiologists in Bengaluru | Duplicates & dead contacts waste budget | Dedup + verify guarantee, top-N ranked, lifetime re-download |
| **Dr. Mehta — Subject (opt-out)** | Control their listing | Can't get removed from broker sites | Public opt-out/erasure endpoint |
| **Yashwanth — Super-Admin** | Run the business | Manual data ops don't scale | Auto-ingest, verify queue, pricing, revenue dashboards |
| **Manjunath — Admin (data ops)** | Keep data clean | Hard to audit changes | Verify/edit queue, version history, audit log |
| **Sara — Compliance Lead** | Stay lawful | Regulatory risk | Provenance, lawful-basis register, retention policy |

### 1.6 Key use cases
Browse → preview samples → select tier+qty → pay → auto-receive top-N → re-download anytime;
admin verify/edit/approve; admin set prices/currencies/tiers; continuous auto-ingest; opt-out request.

### 1.7 Functional requirements (selected)
Auth (user + isolated admin) · search/listing with live counts · paywall pop-up · sample preview ·
quantity cap · checkout + multi-currency · payment webhooks · allocation + lifetime lock · Excel+PDF
export · verify/quarantine · scoring/tiering · continuous ingest · admin provisioning · audit.

### 1.8 Non-functional requirements
- **SEO:** SSR/ISR, Core Web Vitals "good", JSON-LD, sitemaps.
- **Security:** zero-trust, server-side paywall, signed downloads, idempotent webhooks.
- **Integrity:** no duplicate or fake record reaches a buyer (enforced pre-sale).
- **Performance:** availability counts O(1); search < 200ms p95 on free tier.
- **Availability:** graceful degradation; queue-backed jobs; idempotent everything.
- **Cost:** $0 fixed; documented free-tier ceilings.

### 1.9 KPIs
Verified record count · crawl freshness (median age) · duplicate rate (target 0 delivered) ·
organic impressions/clicks · free→paid conversion % · ARPU · gross margin after gateway cut · refund %.

> ✅ **Done.** ⏭ **Next:** map every page (Section 2).

<div class="pagebreak"></div>

<a id="sec-2"></a>
## Section 2 — Information Architecture & Pages

Two **physically separate** Next.js apps share a component library and an API, but have different
domains, auth, and bundles so admin code never ships to the public.

<pre class="mermaid">
flowchart TB
  subgraph Public["Public App — www.mednexora.com"]
    Home --> Search[Doctor Search/Listing<br/>live availability]
    Search --> Modal[Doctor Detail Pop-up<br/>paywall + samples]
    Modal --> Checkout
    Home --> Pricing
    Home --> Content[Blog / News / Research]
    Account[User Dashboard] --> Purchases[My Purchases & Downloads<br/>Excel + PDF lifetime]
    Account --> Wallet[Wallet / Billing]
  end
  subgraph Admin["Admin App — admin.mednexora.com (isolated)"]
    AdminDash --> Verify[Verification & Edit Queue]
    AdminDash --> PriceMgmt[Pricing & Currency]
    AdminDash --> Tiers[Tier / Threshold]
    AdminDash --> Ledger[Purchase-Ledger Viewer]
    AdminDash --> Roles[Role & Permission / Grant Admin]
    AdminDash --> AICtl[AI & Crawler Controls]
    AdminDash --> Revenue[Revenue / Analytics]
    AdminDash --> SEOctr[SEO Center]
    AdminDash --> Audit[Audit Logs]
    AdminDash --> Compliance[Compliance Center]
  end
  Public -->|REST/GraphQL| API[(API Gateway)]
  Admin -->|REST/GraphQL + admin scope| API
</pre>

**Public pages:** Home · About · Contact · Privacy · Terms · Disclaimer · Cookie Policy · Careers ·
Partners · Blog · News · Research Center · FAQ · Support/Ticketing · Feedback · Pricing · Doctor
Search/Listing (live counts) · Doctor Detail Pop-up · User Dashboard · My Purchases/Downloads ·
Wallet/Billing · Checkout · Opt-out/Erasure.

**Admin (isolated):** Dashboard · Super-Admin · Role & Permission Mgmt · User Mgmt · Doctor/Category
Mgmt · Record Verification & Edit Queue · Pricing & Currency Mgmt · Tier/Threshold Mgmt · Subscription &
Payment Mgmt · Marketplace Controls · Purchase-Ledger Viewer · Revenue/Analytics · SEO Center · AI
Controls · Source/Crawler Monitor · Notification + Email Center · Audit Logs · System Monitoring ·
Security Center · API Mgmt · Data Import/Export · Backup · Compliance Center.

**Cut from v1 (state honestly):** Careers/Partners pages are static stubs; GraphQL is deferred (REST
only in v1); multi-region DR is single-region-with-backups in v1. Reason: solo-dev speed and free-tier
limits.

> ✅ **Done.** ⏭ **Next:** the data model (Section 3).

<div class="pagebreak"></div>

<a id="sec-3"></a>
## Section 3 — Database Design

Primary store: **PostgreSQL** (Supabase free tier) with the **pgvector** extension for embeddings, so we
run a single database for relational data + vector dedup/search. Raw crawl payloads optionally go to
**MongoDB Atlas free**. **Redis (Upstash free)** backs the job queue and counter cache.

### 3.1 ER diagram (core)

<pre class="mermaid">
erDiagram
  doctor ||--o{ doctor_source : "has provenance"
  doctor ||--o{ doctor_version : "history"
  doctor }o--|| specialty : "categorized"
  doctor ||--o| doctor_score : "scored"
  doctor ||--o{ purchase_item : "allocated to users"
  specialty ||--o{ specialty : "parent/child"
  app_user ||--o{ purchase : "places"
  purchase ||--o{ purchase_item : "contains"
  purchase }o--|| payment : "paid by"
  purchase }o--|| tier_price : "priced at"
  app_user ||--o{ admin_grant : "granted by admin"
  tier ||--o{ tier_price : "priced per currency"
  currency ||--o{ tier_price : "in"
  doctor }o--|| tier : "assigned"
  doctor ||--o| availability_counter : "counted"
</pre>

### 3.2 Lookups, taxonomy, users & roles

```sql
-- file: db/01_core.sql
CREATE EXTENSION IF NOT EXISTS vector;
CREATE EXTENSION IF NOT EXISTS pg_trgm;

CREATE TABLE specialty (
  id          BIGSERIAL PRIMARY KEY,
  parent_id   BIGINT REFERENCES specialty(id),
  slug        TEXT UNIQUE NOT NULL,
  name        TEXT NOT NULL,
  level       INT  NOT NULL DEFAULT 0
);

CREATE TABLE currency (
  code        TEXT PRIMARY KEY,            -- 'INR','USD','EUR'
  symbol      TEXT NOT NULL,
  rate_to_base NUMERIC(18,6) NOT NULL,     -- base = INR
  enabled     BOOLEAN NOT NULL DEFAULT true
);

CREATE TABLE tier (
  code        TEXT PRIMARY KEY,            -- 'ELITE','PREMIUM','STANDARD','BASIC'
  rank_order  INT NOT NULL,               -- 1=ELITE ... 4=BASIC
  min_score   NUMERIC(6,3) NOT NULL        -- admin-tunable threshold
);

CREATE TABLE tier_price (
  tier_code      TEXT REFERENCES tier(code),
  currency_code  TEXT REFERENCES currency(code),
  price_per_record NUMERIC(12,2) NOT NULL,
  PRIMARY KEY (tier_code, currency_code)
);

CREATE TABLE app_user (
  id          BIGSERIAL PRIMARY KEY,
  email       CITEXT UNIQUE NOT NULL,
  password_hash TEXT NOT NULL,            -- argon2id
  role        TEXT NOT NULL DEFAULT 'user', -- 'user' | 'admin' | 'superadmin'
  mfa_secret  TEXT,
  created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE permission (
  code TEXT PRIMARY KEY                   -- 'price.edit','record.verify','admin.grant', ...
);

CREATE TABLE admin_grant (               -- only an admin can insert here (RBAC enforced)
  id          BIGSERIAL PRIMARY KEY,
  user_id     BIGINT REFERENCES app_user(id),
  permission  TEXT REFERENCES permission(code),
  granted_by  BIGINT REFERENCES app_user(id),
  granted_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
  revoked_at  TIMESTAMPTZ
);
```

### 3.3 Doctor profile + provenance + verification state

```sql
-- file: db/02_doctor.sql
CREATE TYPE verify_state AS ENUM ('raw','deduped','quarantined','verified','rejected','published');

CREATE TABLE doctor (
  id              BIGSERIAL PRIMARY KEY,
  full_name       TEXT NOT NULL,
  gender          TEXT,
  photo_url       TEXT,
  specialty_id    BIGINT REFERENCES specialty(id),
  sub_specialty_id BIGINT REFERENCES specialty(id),
  experience_years INT,
  qualification   TEXT,
  hospital        TEXT,
  clinic          TEXT,
  country         TEXT, state TEXT, city TEXT, address TEXT,
  languages       TEXT[],
  biography       TEXT,
  awards          JSONB DEFAULT '[]',
  publications    JSONB DEFAULT '[]',
  research_papers JSONB DEFAULT '[]',
  email           TEXT, phone TEXT, website TEXT,
  social_media    JSONB DEFAULT '{}',
  registration_no TEXT, license_no TEXT,
  availability    JSONB DEFAULT '{}',
  consultation_fee NUMERIC(12,2),
  telemedicine    BOOLEAN, emergency BOOLEAN,
  ratings         NUMERIC(3,2), reviews_count INT DEFAULT 0,
  -- AI-managed fields
  ranking_score   NUMERIC(8,4) DEFAULT 0,        -- global ordering
  premium_score   NUMERIC(6,3) DEFAULT 0,        -- drives tier
  ai_confidence   NUMERIC(4,3) DEFAULT 0,
  tier_code       TEXT REFERENCES tier(code),
  profile_completion NUMERIC(5,2) DEFAULT 0,
  verify_status   verify_state NOT NULL DEFAULT 'raw',
  dedup_key       TEXT,                           -- blocking key (name+city+reg)
  embedding       vector(768),                    -- for similarity dedup/search
  last_updated    TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX idx_doctor_block ON doctor (dedup_key);
CREATE INDEX idx_doctor_tier_spec ON doctor (tier_code, specialty_id) WHERE verify_status='published';
CREATE INDEX idx_doctor_rank ON doctor (tier_code, specialty_id, ranking_score DESC) WHERE verify_status='published';
CREATE INDEX idx_doctor_embed ON doctor USING hnsw (embedding vector_cosine_ops);
CREATE INDEX idx_doctor_name_trgm ON doctor USING gin (full_name gin_trgm_ops);

CREATE TABLE doctor_source (        -- provenance: one row per field-source
  id          BIGSERIAL PRIMARY KEY,
  doctor_id   BIGINT REFERENCES doctor(id) ON DELETE CASCADE,
  field       TEXT NOT NULL,
  source_name TEXT NOT NULL,
  source_url  TEXT NOT NULL,
  retrieved_at TIMESTAMPTZ NOT NULL,
  lawful_basis TEXT NOT NULL,        -- 'legitimate_interest' | 'consent' | 'public_registry'
  tos_basis   TEXT
);

CREATE TABLE doctor_version (       -- full version history for audit/rollback
  id          BIGSERIAL PRIMARY KEY,
  doctor_id   BIGINT REFERENCES doctor(id) ON DELETE CASCADE,
  snapshot    JSONB NOT NULL,
  changed_by  BIGINT REFERENCES app_user(id),
  changed_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
  reason      TEXT
);
```

### 3.4 Purchases, payments, ledger, counters

```sql
-- file: db/03_marketplace.sql
CREATE TABLE payment (
  id            BIGSERIAL PRIMARY KEY,
  user_id       BIGINT REFERENCES app_user(id),
  gateway       TEXT NOT NULL,                 -- 'razorpay' | 'stripe'
  gateway_ref   TEXT UNIQUE NOT NULL,          -- gateway payment id (idempotency key)
  amount        NUMERIC(12,2) NOT NULL,
  currency_code TEXT REFERENCES currency(code),
  status        TEXT NOT NULL DEFAULT 'created', -- created|captured|failed|refunded
  created_at    TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE purchase (
  id            BIGSERIAL PRIMARY KEY,
  user_id       BIGINT REFERENCES app_user(id),
  payment_id    BIGINT UNIQUE REFERENCES payment(id),  -- one allocation per payment
  tier_code     TEXT REFERENCES tier(code),
  specialty_id  BIGINT REFERENCES specialty(id),
  quantity      INT NOT NULL,
  unit_price    NUMERIC(12,2) NOT NULL,        -- server-computed, currency_code
  currency_code TEXT REFERENCES currency(code),
  created_at    TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- the per-user LIFETIME ledger: a (user, doctor) pair here = owned forever
CREATE TABLE purchase_item (
  user_id    BIGINT REFERENCES app_user(id),
  doctor_id  BIGINT REFERENCES doctor(id),
  purchase_id BIGINT REFERENCES purchase(id),
  allocated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  PRIMARY KEY (user_id, doctor_id)            -- guarantees no duplicate per user
);

-- O(1) availability: global verified count per tier/specialty
CREATE TABLE availability_counter (
  tier_code    TEXT,
  specialty_id BIGINT,
  total_verified BIGINT NOT NULL DEFAULT 0,
  PRIMARY KEY (tier_code, specialty_id)
);
```

### 3.5 The allocation transaction (race-safe, idempotent, resume)

This is the heart of the marketplace. It runs inside the payment webhook after signature + amount
verification. `gateway_ref` makes it idempotent (a replayed webhook is a no-op).

```sql
-- file: db/04_allocate.sql
-- Allocates top-N unseen records for a user. Call inside one transaction.
CREATE OR REPLACE FUNCTION allocate_records(
  p_user_id BIGINT, p_payment_id BIGINT, p_tier TEXT,
  p_specialty BIGINT, p_qty INT
) RETURNS TABLE(doctor_id BIGINT) AS $$
DECLARE v_purchase_id BIGINT;
BEGIN
  -- idempotency: if this payment already produced a purchase, return its items
  SELECT id INTO v_purchase_id FROM purchase WHERE payment_id = p_payment_id;
  IF FOUND THEN
    RETURN QUERY SELECT pi.doctor_id FROM purchase_item pi WHERE pi.purchase_id = v_purchase_id;
    RETURN;
  END IF;

  INSERT INTO purchase(user_id, payment_id, tier_code, specialty_id, quantity,
                       unit_price, currency_code)
  SELECT p_user_id, p_payment_id, p_tier, p_specialty, p_qty,
         tp.price_per_record, tp.currency_code
  FROM tier_price tp
  JOIN payment pay ON pay.id = p_payment_id AND pay.currency_code = tp.currency_code
  WHERE tp.tier_code = p_tier
  RETURNING id INTO v_purchase_id;

  -- top-N highest-ranked, NOT already owned by this user; lock rows to avoid races
  RETURN QUERY
  WITH picked AS (
    SELECT d.id
    FROM doctor d
    WHERE d.verify_status = 'published'
      AND d.tier_code = p_tier
      AND d.specialty_id = p_specialty
      AND NOT EXISTS (
        SELECT 1 FROM purchase_item pi
        WHERE pi.user_id = p_user_id AND pi.doctor_id = d.id)
    ORDER BY d.ranking_score DESC, d.id
    LIMIT p_qty
    FOR UPDATE OF d SKIP LOCKED
  ), ins AS (
    INSERT INTO purchase_item(user_id, doctor_id, purchase_id)
    SELECT p_user_id, picked.id, v_purchase_id FROM picked
    ON CONFLICT (user_id, doctor_id) DO NOTHING
    RETURNING doctor_id
  )
  SELECT ins.doctor_id FROM ins;
END;
$$ LANGUAGE plpgsql;
```

- **No duplicate per user:** the `purchase_item` PK `(user_id, doctor_id)` + `NOT EXISTS` filter.
- **Resume:** the `NOT EXISTS` filter naturally skips owned rows, so the next purchase gets ranks 41–80.
- **Race-safe:** `FOR UPDATE … SKIP LOCKED` prevents two concurrent buyers from blocking; the global
  pool is not consumed (other users can still buy the same top records).
- **Idempotent:** `payment_id` uniqueness + early return on replay.

**Availability (per-user-aware) query:**
```sql
SELECT ac.total_verified
     - (SELECT count(*) FROM purchase_item pi JOIN doctor d ON d.id=pi.doctor_id
        WHERE pi.user_id = $user AND d.tier_code = ac.tier_code
          AND d.specialty_id = ac.specialty_id) AS available_to_user
FROM availability_counter ac
WHERE ac.tier_code = $tier AND ac.specialty_id = $specialty;
```

### 3.6 Dedup / verify state machine

<pre class="mermaid">
stateDiagram-v2
  [*] --> raw: crawled
  raw --> deduped: blocking + embedding similarity
  deduped --> quarantined: AI confidence < 0.75 or fake-signal
  deduped --> verified: registry/source cross-check passes
  quarantined --> verified: admin verifies
  quarantined --> rejected: admin rejects / confirmed fake
  verified --> published: scored + tiered + counter++
  published --> quarantined: new conflicting data found (re-check)
  rejected --> [*]
</pre>

Counters increment **only** on `published` and decrement on `published→quarantined/rejected`, via
triggers, keeping `availability_counter` exact.

### 3.7 Free-stack DB choices & limits

| Component | Choice | Free tier | Outgrow path |
|---|---|---|---|
| Relational + vector | Supabase Postgres + pgvector | 500MB DB, 1GB storage, 50k MAU auth | Neon/own VPS Postgres |
| Raw payloads | MongoDB Atlas | 512MB | Self-host Mongo / object storage |
| Cache + queue | Upstash Redis | 10k cmd/day | Self-host Redis on Fly.io |
| Search | Meilisearch (self-host on Fly.io free) | container RAM-bound | Typesense Cloud / OpenSearch |
| Object storage | Cloudflare R2 | 10GB, no egress fee | R2 paid (cheap) |

> ✅ **Done.** ⏭ **Next:** the taxonomy that categorises every doctor (Section 4).

<div class="pagebreak"></div>

<a id="sec-4"></a>
## Section 4 — Complete Medical Taxonomy

Stored in the `specialty` table (self-referencing parent/child). Shipped as an importable JSON seed.
Below is the structure + a representative excerpt; the seed file `seed/taxonomy.json` contains the full
tree (40+ primary specialties, 200+ sub-specialties).

```json
{
  "specialties": [
    { "slug": "cardiology", "name": "Cardiology", "children": [
      { "slug": "interventional-cardiology", "name": "Interventional Cardiology" },
      { "slug": "electrophysiology", "name": "Cardiac Electrophysiology" },
      { "slug": "heart-failure", "name": "Heart Failure & Transplant" },
      { "slug": "pediatric-cardiology", "name": "Pediatric Cardiology" }
    ]},
    { "slug": "neurology", "name": "Neurology", "children": [
      { "slug": "stroke", "name": "Vascular Neurology / Stroke" },
      { "slug": "epilepsy", "name": "Epilepsy" },
      { "slug": "movement-disorders", "name": "Movement Disorders" },
      { "slug": "neuro-oncology", "name": "Neuro-Oncology" }
    ]},
    { "slug": "oncology", "name": "Oncology", "children": [
      { "slug": "medical-oncology", "name": "Medical Oncology" },
      { "slug": "radiation-oncology", "name": "Radiation Oncology" },
      { "slug": "surgical-oncology", "name": "Surgical Oncology" },
      { "slug": "hematology-oncology", "name": "Hematology-Oncology" }
    ]},
    { "slug": "surgery", "name": "Surgery", "children": [
      { "slug": "general-surgery", "name": "General Surgery" },
      { "slug": "cardiothoracic-surgery", "name": "Cardiothoracic Surgery" },
      { "slug": "neurosurgery", "name": "Neurosurgery" },
      { "slug": "orthopedic-surgery", "name": "Orthopedic Surgery" },
      { "slug": "plastic-surgery", "name": "Plastic & Reconstructive Surgery" },
      { "slug": "vascular-surgery", "name": "Vascular Surgery" },
      { "slug": "pediatric-surgery", "name": "Pediatric Surgery" },
      { "slug": "transplant-surgery", "name": "Transplant Surgery" }
    ]}
  ]
}
```

**Full primary list (each expands to sub-specialties in the seed):** Cardiology · Neurology ·
Dermatology · Orthopedics · Oncology · Psychiatry · Pediatrics · Gynecology & Obstetrics · Urology · ENT
(Otolaryngology) · Radiology · General/Internal Medicine · Nephrology · Pulmonology · Gastroenterology ·
Endocrinology · Emergency Medicine · Anesthesiology · Surgery (all subfields) · Ophthalmology ·
Rheumatology · Hematology · Infectious Disease · Allergy & Immunology · Pathology · Physical Medicine &
Rehabilitation · Family Medicine · Geriatrics · Sports Medicine · Pain Medicine · Critical Care ·
Neonatology · Nuclear Medicine · Dentistry & Oral Surgery · Plastic Surgery · Sexual & Reproductive
Medicine · Occupational Medicine · Palliative Care · Genetics · Sleep Medicine.

> ✅ **Done.** ⏭ **Next:** which free AI does what (Section 5).

<div class="pagebreak"></div>

<a id="sec-5"></a>
## Section 5 — AI Pipeline (Free Models Only)

Every stage maps to a specific free model/tool, where it runs free, and a fallback.

| Stage | #1 free pick | Runs free where | Fallback |
|---|---|---|---|
| Source discovery | Qwen2.5-14B (Ollama) + SearXNG/Google free | Local | Gemini 2.0 Flash free |
| Crawling | Crawl4AI + Playwright + Scrapy | Local / Fly.io free | requests + trafilatura |
| Extraction (HTML→fields) | Crawl4AI LLM-extract w/ Qwen2.5 | Local Ollama | Gemini Flash free |
| Cleaning/normalisation | Qwen2.5-7B | Local | rule-based + RapidFuzz |
| Deduplication | nomic-embed-text + RapidFuzz blocking + LLM adjudication | Local | pgvector cosine only |
| Fake/validity detection | LLM cross-check vs registry + heuristics | Local | manual admin queue |
| Classification (taxonomy) | Qwen2.5 zero-shot + embeddings | Local | scispaCy + rules |
| NER (medical) | scispaCy `en_core_sci_md` | Local | LLM extraction |
| Summarization (bio) | Qwen2.5-7B | Local | Gemini Flash free |
| Image processing (photo) | sharp/Pillow + face-presence check | Local | skip |
| Search | Meilisearch + pgvector hybrid | Self-host | Typesense free |
| RAG (admin Q&A) | LlamaIndex + pgvector + Qwen2.5 | Local | Gemini Flash |
| Analytics | DuckDB on exports | Local | Metabase free |
| Recommendations | embedding similarity | Local (pgvector) | rules |
| Tier classification | Premium Score thresholds (Section 7) | deterministic | — |
| Premium scoring | weighted formula + LLM signals | Local | — |
| Ranking | composite score sort | DB | — |
| SEO content generation | Qwen2.5 / Gemini Flash | Local / free API | templated |

**Why these:** Qwen2.5 and Llama-3.1 are top open-weight instruct models runnable on consumer hardware
via Ollama (zero API cost, offline, no rate limits). nomic-embed-text gives 768-d embeddings locally for
pgvector. Crawl4AI is purpose-built for LLM extraction. scispaCy is the standard free biomedical NER.
Free API tiers (Gemini Flash, Groq, OpenRouter) absorb bursts when local hardware is busy.

**Orchestration:** LangChain/LlamaIndex for chains + RAG; **CrewAI** runs a small multi-agent
"adjudication crew" (Extractor → Verifier → Skeptic) on borderline dedup/fake cases.

> ✅ **Done.** ⏭ **Next:** keep it always-on (Section 6).

<div class="pagebreak"></div>

<a id="sec-6"></a>
## Section 6 — Continuous Data Engine

```mermaid
flowchart LR
  Cron[GitHub Actions cron + BullMQ] --> Disc[Source discovery]
  Disc --> Crawl[Crawl per robots/ToS register]
  Crawl --> Extract[LLM extract -> raw]
  Extract --> Dedup[Block + embed + LLM adjudicate]
  Dedup -->|unique| Verify[Cross-check registry]
  Dedup -->|dup| Merge[Merge + keep best provenance]
  Verify -->|conf>=0.75| Score[Score + tier + publish + counter++]
  Verify -->|conf<0.75| Quar[Quarantine -> admin queue]
  Score --> Reindex[Re-rank affected + Meilisearch sync]
```

- **Auto-discover & auto-add:** scheduled jobs sweep the registered sources (Appendix B) and discover new
  URLs (sitemaps, registry pagination, ORCID/PubMed deltas). No manual trigger.
- **Change detection:** content hash per source URL; only changed pages re-extract. Detects new doctors,
  updated hospital/contacts, new papers/certs.
- **Integrity each cycle:** blocking (name+city+registration) → embedding cosine ≥0.92 candidate pairs →
  LLM adjudication on borderline → merge or keep. Fake/validity heuristics (impossible dates, fabricated
  registration patterns, source disagreement) push low-confidence to **quarantine**. Only `published`
  records are sellable.
- **Auto maintenance:** re-tier + re-rank affected records, refresh `availability_counter`, write
  `doctor_version`, append provenance, log to audit.
- **Free schedule/queue:** GitHub Actions cron (free minutes) enqueues jobs; **BullMQ on Upstash Redis**
  runs them on a Fly.io free worker; long crawls chunked to respect free compute limits.
- **Compliance:** every fetch checks the **crawl-policy register** (robots.txt + ToS basis). Disallowed
  sources are skipped and logged.

> ✅ **Done.** ⏭ **Next:** how records are scored and tiered (Section 7).

<div class="pagebreak"></div>

<a id="sec-7"></a>
## Section 7 — AI Scoring, Ranking & the 4 Tiers

### 7.1 Signals & weights (Premium Score, 0–100)

| Signal | Weight | Source |
|---|---|---|
| Experience (years, normalised) | 12 | profile |
| Research output (papers/citations) | 14 | PubMed/OpenAlex |
| Awards & honours | 8 | profile/news |
| Publications quality | 8 | Crossref/Scholar |
| Hospital reputation | 8 | hospital ranking lookup |
| Online presence | 6 | website/social |
| Patient reviews (volume×rating) | 8 | review sources |
| Certifications | 7 | registry |
| Speaking engagements | 4 | conference data |
| Media presence | 5 | news |
| Professional influence | 6 | composite |
| Profile completeness | 8 | computed |
| Verification strength | 4 | registry match |
| AI confidence | 2 | pipeline |

```
premium_score = Σ (normalised_signal_i × weight_i)   # 0..100
```

### 7.2 Ranking Score (for top-N ordering)
```
ranking_score = 0.7*premium_score + 0.2*(verification_strength*100) + 0.1*(profile_completion)
```
Records are served top-down by `ranking_score DESC, id` globally (Section 3.5).

### 7.3 Tier thresholds (admin-tunable, defaults)

| Tier | premium_score range | AI confidence gate |
|---|---|---|
| ELITE | ≥ 85 | ≥ 0.90 |
| PREMIUM | 65–84.99 | ≥ 0.85 |
| STANDARD | 45–64.99 | ≥ 0.80 |
| BASIC | < 45 (verified) | ≥ 0.75 |

### 7.4 Admin override & re-verify
Admin can set `tier_code` manually (writes `doctor_version` + audit, sets an `override` flag so re-scoring
won't clobber it until re-verified). "Re-verify" clears the override and re-runs scoring.

> ✅ **Done.** ⏭ **Next:** lock it all down (Section 8).

<div class="pagebreak"></div>

<a id="sec-8"></a>
## Section 8 — Security Architecture

```mermaid
flowchart TB
  Internet --> CF[Cloudflare WAF + DDoS + Bot + Rate limit FREE]
  CF --> Edge[Next.js public app]
  CF --> AdminEdge[Admin app - separate subdomain]
  Edge --> GW[API Gateway - auth, RBAC+ABAC]
  AdminEdge --> GW
  GW --> Svc[NestJS services]
  GW --> AI[FastAPI AI services - internal only]
  Svc --> DB[(Postgres - encrypted at rest)]
  Svc --> Vault[Secrets: GitHub/Doppler]
  Svc --> Pay[Payment webhooks - signature verified]
```

| Layer | Control | Free tool |
|---|---|---|
| Edge | WAF, DDoS, bot, rate limit | Cloudflare free |
| Identity | JWT (short-lived) + refresh, OAuth, MFA (TOTP) | NestJS + otplib |
| Authorization | RBAC + ABAC; **separate admin auth boundary**; admin-only admin provisioning | custom guards |
| Paywall | **Server-side field filtering** — paid fields never serialised for non-owners | API DTO projection |
| Payments | Webhook signature verify + amount recompute + idempotency by gateway_ref | Razorpay/Stripe SDK |
| Downloads | Signed, expiring R2 URLs scoped to owned records | R2 presigned |
| Secrets | Encrypted secrets, no secrets in repo | GitHub Encrypted Secrets / Doppler free |
| Scanning | Dependency + container + code scan | Trivy, npm/pip audit, CodeQL |
| Threat detection / SIEM | Host + log monitoring | Wazuh (OSS) |
| Crypto | TLS everywhere; argon2id passwords; AES at rest | Postgres TDE / provider |
| Audit | Immutable audit log of every admin action + export | append-only table |
| Compliance | GDPR/DPDP/HIPAA-style: consent/lawful-basis register, retention, opt-out | Compliance Center |

**Pen-test checklist (v1):** authn/authz bypass, IDOR on records/downloads, paywall leak via API,
webhook replay/forgery, price tampering, SSRF in crawler, rate-limit abuse, XSS in admin, SQLi (param
queries), secrets exposure. **Data retention:** raw payloads purged after N days; opt-out → erase +
tombstone to prevent re-ingest.

> ✅ **Done.** ⏭ **Next:** the experience (Section 9).

<div class="pagebreak"></div>

<a id="sec-9"></a>
## Section 9 — UI/UX & Frontend

Stack: **Next.js (App Router) + React + TypeScript + Tailwind + shadcn/ui**, Framer Motion + GSAP
(animation), React-Three-Fiber/Spline (3D cards), Lottie (micro-anim), Recharts (charts). Mobile-first,
WCAG 2.1 AA.

### 9.1 Component structure (public app)
```
app/
  (public)/
    page.tsx                  # Home
    doctors/page.tsx          # Search/listing + live counts
    doctors/[slug]/page.tsx   # SSR page that also deep-links the modal
    pricing/page.tsx
  account/
    purchases/page.tsx        # My Purchases (Excel + PDF)
components/
  DoctorCard.tsx
  DoctorModal.tsx             # the paywall pop-up
  SamplePreview.tsx           # 5 free BASIC samples
  QuantitySelector.tsx        # availability-capped
  CheckoutSheet.tsx
  AvailabilityBadge.tsx
lib/api.ts
```

### 9.2 The paywall pop-up (progressive disclosure)

```tsx
// components/DoctorModal.tsx
'use client';
import { motion } from 'framer-motion';
import { useState } from 'react';

export function DoctorModal({ doctor, owned }: { doctor: PublicDoctor; owned: boolean }) {
  // `doctor` is the SERVER-FILTERED payload: paid fields are absent unless `owned`.
  const [qty, setQty] = useState(1);
  return (
    <motion.div initial={{ opacity: 0, y: 20 }} animate={{ opacity: 1, y: 0 }}
      role="dialog" aria-modal="true" className="modal glass">
      <img src={doctor.photoUrl} alt={doctor.fullName} loading="lazy" />
      <h2>{doctor.fullName}</h2>
      <p>{doctor.specialty} · {doctor.city}</p>

      {owned ? (
        <FullRecord doctor={doctor} />        /* paid fields present */
      ) : (
        <section className="locked">
          <div className="blurred">{/* skeleton of locked fields */}</div>
          <AvailabilityBadge tier={doctor.tier} specialty={doctor.specialtySlug} />
          <QuantitySelector tier={doctor.tier} specialty={doctor.specialtySlug}
                            value={qty} onChange={setQty} />
          <a className="btn-primary" href={`/checkout?tier=${doctor.tier}&spec=${doctor.specialtySlug}&qty=${qty}`}>
            Unlock full data — see pricing
          </a>
        </section>
      )}
    </motion.div>
  );
}
```

**Security note:** the API for a non-owner returns only public fields (server-side DTO projection), so
paid data is never in the client bundle or network response.

### 9.3 Quantity selector with cap

```tsx
// components/QuantitySelector.tsx
'use client';
import { useEffect, useState } from 'react';
export function QuantitySelector({ tier, specialty, value, onChange }: Props) {
  const [available, setAvailable] = useState<number | null>(null);
  useEffect(() => {
    fetch(`/api/availability?tier=${tier}&spec=${specialty}`)
      .then(r => r.json()).then(d => setAvailable(d.availableToUser));
  }, [tier, specialty]);
  const cap = available ?? 0;
  function set(n: number) { onChange(Math.max(1, Math.min(n, cap))); }
  return (
    <div>
      <input type="number" min={1} max={cap} value={value}
             onChange={e => set(parseInt(e.target.value || '1'))} />
      {available !== null && value >= cap &&
        <p className="hint">Only {cap} available. Select {cap} or fewer.</p>}
    </div>
  );
}
```

### 9.4 Other key views
- **Sample preview:** server returns 5 BASIC-tier records via `/api/samples?spec=` (never paid tier).
- **Checkout:** currency selector → server-computed `qty × unit_price` → gateway order → redirect.
- **My Purchases:** lists owned records with "Download Excel" / "Download PDF" (signed URLs), lifetime.

> ✅ **Done.** ⏭ **Next:** make Google love it (Section 10).

<div class="pagebreak"></div>

<a id="sec-10"></a>
## Section 10 — SEO Blueprint (Priority #1)

- **Programmatic SEO:** generate a public, indexable page per `specialty × city` and per doctor
  (`/doctors/[slug]`), server-rendered with ISR. Live availability counts are rendered as crawlable text
  (e.g. "312 verified cardiologists available in Bengaluru").
- **Paywall stays indexable without leaking:** the public page renders name, specialty, city, and a
  teaser + Offer schema; paid fields are omitted server-side. Google indexes the deep link; the modal's
  locked content is never in the DOM for non-owners.
- **Core Web Vitals:** SSR/ISR, image lazy-load, font-display swap, route-level code splitting.
- **Internal linking:** specialty hubs → city pages → doctor pages → related doctors. Breadcrumbs.
- **E-E-A-T:** provenance/source badges, verification status, last-updated, author bylines on blog.

### 10.1 Next.js metadata + JSON-LD

```tsx
// app/(public)/doctors/[slug]/page.tsx
import type { Metadata } from 'next';
export const revalidate = 3600; // ISR

export async function generateMetadata({ params }): Promise<Metadata> {
  const d = await getPublicDoctor(params.slug);
  const title = `${d.fullName} — ${d.specialty} in ${d.city} | MedNexora`;
  return {
    title,
    description: `Verified profile of ${d.fullName}, ${d.specialty}, ${d.city}. ${d.availableCount} records available.`,
    alternates: { canonical: `https://www.mednexora.com/doctors/${d.slug}` },
    openGraph: { title, images: [d.photoUrl] },
  };
}

export default async function Page({ params }) {
  const d = await getPublicDoctor(params.slug); // server-filtered: no paid fields
  const jsonLd = {
    '@context': 'https://schema.org', '@type': 'Physician',
    name: d.fullName, medicalSpecialty: d.specialty,
    address: { '@type': 'PostalAddress', addressLocality: d.city, addressCountry: d.country },
    makesOffer: { '@type': 'Offer', priceCurrency: d.currency, price: d.tierPrice,
      itemOffered: { '@type': 'Product', name: `${d.tier} verified doctor record` } },
  };
  return (<>
    <script type="application/ld+json" dangerouslySetInnerHTML={{ __html: JSON.stringify(jsonLd) }} />
    {/* page + deep-linked DoctorModal */}
  </>);
}
```

- **Sitemaps:** `app/sitemap.ts` enumerates published doctors + specialty/city hubs, regenerated by the
  ingest job.
- **Schema types:** Physician/MedicalBusiness, Organization, FAQPage, BreadcrumbList, Offer/Product.

> ✅ **Done.** ⏭ **Next:** the backend that powers it (Section 11).

<div class="pagebreak"></div>

<a id="sec-11"></a>
## Section 11 — Backend, API & Admin

**Split:** **NestJS (Node/TypeScript)** owns the app API, auth, payments, allocation, exports (shares
types with the Next.js frontend, great DX). **FastAPI (Python)** owns the AI/crawl pipeline (best ML
ecosystem: scispaCy, Crawl4AI, embeddings). They talk over an internal queue/HTTP; FastAPI is never
public-facing.

### 11.1 Core REST endpoints (OpenAPI outline)

| Method | Path | Auth | Purpose |
|---|---|---|---|
| GET | `/api/doctors` | public | listing + filters + live counts |
| GET | `/api/doctors/:slug` | public | server-filtered profile |
| GET | `/api/samples?spec=` | public | 5 free BASIC samples |
| GET | `/api/availability?tier=&spec=` | user | per-user availability |
| POST | `/api/checkout` | user | validate qty+price → create gateway order |
| POST | `/api/webhooks/:gateway` | gateway sig | verify → allocate → export → deliver |
| GET | `/api/purchases` | user | owned records |
| GET | `/api/purchases/:id/export?fmt=xlsx|pdf` | owner | signed download |
| POST | `/api/opt-out` | public | erasure request |
| **Admin** | | | |
| POST | `/admin/records/:id/verify` | perm `record.verify` | approve/reject/edit |
| PUT | `/admin/pricing` | perm `price.edit` | per-tier per-currency prices |
| PUT | `/admin/tiers` | perm `tier.edit` | thresholds |
| GET | `/admin/ledger?user=` | perm `ledger.view` | purchase ledgers |
| GET | `/admin/revenue` | perm `revenue.view` | analytics |
| POST | `/admin/grant` | perm `admin.grant` | grant/revoke admin + permissions |
| POST | `/admin/export` | perm `data.export` | full export (audited) |

### 11.2 Checkout + webhook (the money path)

```ts
// nest: payments.controller.ts (essentials)
@Post('checkout')
async checkout(@User() u, @Body() b: CheckoutDto) {
  const avail = await this.market.availableToUser(u.id, b.tier, b.spec);
  const qty = Math.min(b.qty, avail);                 // hard cap server-side
  const unit = await this.pricing.unitPrice(b.tier, b.currency); // never from client
  const amount = qty * unit;
  const order = await this.razorpay.orders.create({ amount: amount*100, currency: b.currency });
  await this.payments.create({ userId: u.id, gatewayRef: order.id, amount, currency: b.currency });
  return { orderId: order.id, amount, qty };
}

@Post('webhooks/razorpay')
async webhook(@Headers('x-razorpay-signature') sig, @RawBody() raw) {
  if (!verifyRazorpaySignature(raw, sig, process.env.RZP_WEBHOOK_SECRET)) throw new ForbiddenException();
  const e = JSON.parse(raw);
  if (e.event !== 'payment.captured') return { ok: true };
  const pay = await this.payments.markCaptured(e.payload.payment.entity.order_id, e.payload.payment.entity.amount/100);
  const items = await this.market.allocate(pay);      // calls allocate_records() SQL fn (idempotent)
  const files = await this.exporter.build(pay.userId, items); // Excel + PDF
  await this.mailer.deliver(pay.userId, files);
  return { ok: true };
}
```

### 11.3 Excel + PDF export

```ts
// exporter.ts
import ExcelJS from 'exceljs';
async function toExcel(rows) {
  const wb = new ExcelJS.Workbook(); const ws = wb.addWorksheet('Doctors');
  ws.columns = COLUMNS;                  // only purchased records, all owned fields
  rows.forEach(r => ws.addRow(r));
  return wb.xlsx.writeBuffer();
}
// PDF via @react-pdf/renderer or Puppeteer-rendered HTML template
```

### 11.4 Admin panel
Implements all Section 0.J controls behind ABAC permission guards, with verify/edit queue,
purchase-ledger viewer, revenue analytics, AI/crawler controls, bulk import/export (Excel/CSV/PDF), and
the admin-grant flow. Admin app is a separate Next.js deployment on `admin.` subdomain.

> ✅ **Done.** ⏭ **Next:** ship it (Section 12).

<div class="pagebreak"></div>

<a id="sec-12"></a>
## Section 12 — Deployment (All Free Tiers)

| Concern | Service | Free tier | Outgrow path |
|---|---|---|---|
| Frontend (public + admin) | Vercel or Cloudflare Pages | hobby: generous bandwidth | Vercel Pro |
| Backend (NestJS) | Render / Railway / Fly.io | 1 free instance (sleeps) | paid dyno |
| AI/crawl worker | Fly.io free VM + local Ollama for dev | shared-cpu | rent GPU |
| DB | Supabase / Neon | 500MB | paid Postgres |
| Cache/queue | Upstash Redis | 10k cmd/day | paid Redis |
| Object storage | Cloudflare R2 | 10GB | R2 paid |
| CDN/WAF/DNS | Cloudflare | free | Pro |
| CI/CD | GitHub Actions | 2,000 min/mo | paid minutes |
| Monitoring | Grafana Cloud free + UptimeRobot + Sentry | free tiers | paid |

**Environments:** Dev (local + Ollama) → Staging (free instances, test gateway keys) → Prod.
**Docker** for parity; **Kubernetes skipped in v1** (free-tier K8s isn't viable solo — revisit at scale).
**Always-on crawler:** GitHub Actions cron enqueues; Fly.io worker drains BullMQ. **DR (v1):** daily
Postgres backup to R2 + point-in-time on Supabase; single region; documented restore.

### 12.1 CI/CD (GitHub Actions)

```yaml
# .github/workflows/ci.yml
name: ci
on: { push: { branches: [main] }, pull_request: {} }
jobs:
  build:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with: { node-version: 20, cache: pnpm }
      - run: corepack enable && pnpm install --frozen-lockfile
      - run: pnpm -r lint && pnpm -r test
      - run: pnpm -r build
      - name: Security scan
        run: npx trivy fs --exit-code 0 .
  deploy:
    needs: build
    if: github.ref == 'refs/heads/main'
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - run: curl -fsSL https://fly.io/install.sh | sh   # backend
      - run: flyctl deploy --remote-only
        env: { FLY_API_TOKEN: '${{ secrets.FLY_API_TOKEN }}' }
      # Frontend auto-deploys via Vercel Git integration
```

> ✅ **Done.** ⏭ **Next:** run the business (Section 13).

<div class="pagebreak"></div>

<a id="sec-13"></a>
## Section 13 — Operations

### 13.1 Solo phased timeline (realistic)

| Phase | Versions | Time (solo, AI-assisted) |
|---|---|---|
| Foundations + data model | v0–v1 | 1–2 weeks |
| Ingest + integrity | v2–v3 | 2–3 weeks |
| Scoring + public app + SEO | v4–v5 | 2–3 weeks |
| Monetization + admin | v6–v7 | 2–3 weeks |
| Always-on + hardening + launch | v8–v9 | 2 weeks |

### 13.2 Risks & mitigations

| Risk | Mitigation |
|---|---|
| **Legal: reselling personal data** | Lawful-basis register, opt-out/erasure, exclude sensitive fields, **lawyer sign-off per market** |
| Source ToS/robots changes | Crawl-policy register; auto-skip + alert |
| Free-tier limits hit | Documented ceilings + paid upgrade path per service |
| Fake/duplicate slips through | Quarantine-by-default; nothing unverified is sellable |
| Local AI hardware bottleneck | Free API fallback (Gemini/Groq) |
| Payment fraud/chargebacks | Signature verify, idempotency, refund→unlock flow |

### 13.3 Cost plan ($0 build/run + honest gateway cut)
- **Build & run:** $0 across compute, DB, storage, AI (free tiers + local Ollama).
- **Only variable cost:** payment gateway per transaction — Razorpay ≈ 2% + 18% GST on the fee; Stripe
  ≈ 2.9% + fixed. On the ₹120 example, fee ≈ ₹2.4 + GST.
- **First paid-upgrade threshold:** when DB > 500MB (Supabase), Actions > 2,000 min/mo, or R2 > 10GB —
  each has a cheap next tier; estimate < $25/mo at first scale step.

### 13.4 Maintenance runbook
Daily: check crawl job health, quarantine queue, error budget. Weekly: re-rank audit, free-tier usage,
dependency scan. Monthly: backup restore drill, security review, taxonomy refresh.

### 13.5 Future AI expansion
Better local models as hardware allows (Qwen2.5-32B/70B), reranker upgrades, semantic doctor matching,
auto-generated specialty landing content, anomaly detection on data drift.

> ✅ **Done.** ⏭ **Next:** appendices + compliance.

<div class="pagebreak"></div>

<a id="appendix-a"></a>
## Appendix A — Preferred Free Stack (the "#1 picks")

- **LLM local:** Qwen2.5-14B-Instruct (or Llama-3.1-8B on weak HW) via **Ollama** — free/offline.
  *Outgrow → Qwen2.5-32B/70B on rented GPU.*
- **LLM free API:** Gemini 2.0 Flash · Groq · OpenRouter free models. *Outgrow → paid credits.*
- **Embeddings:** nomic-embed-text / BGE via Ollama. *Outgrow → Jina API.*
- **Reranker:** bge-reranker-base.
- **Vector + relational:** Postgres + pgvector (Supabase free 500MB). *Outgrow → Neon/Qdrant.*
- **Docs:** MongoDB Atlas free 512MB. **Cache/queue:** Upstash Redis + BullMQ.
- **Search:** Meilisearch self-host / Typesense free. **Storage:** Cloudflare R2 10GB.
- **Orchestration:** LangChain/LlamaIndex + CrewAI.
- **Crawl:** Crawl4AI + Playwright + Scrapy + trafilatura. **NER:** scispaCy. **Fuzzy:** RapidFuzz.
- **Export:** ExcelJS + @react-pdf/Puppeteer (Node) or openpyxl + WeasyPrint (Python).
- **Payments:** Razorpay (~2%+GST) / Stripe (~2.9%+fixed) — per-transaction only.
- **Hosting:** Vercel + Render/Fly.io + Cloudflare. **CI:** GitHub Actions. **Secrets:** GitHub/Doppler.
- **Monitoring:** Grafana Cloud + UptimeRobot + Sentry.

<a id="appendix-b"></a>
## Appendix B — Lawful Public Data Sources (provenance mandatory)

Crawl only where robots.txt/ToS permit; store `source_name, source_url, retrieved_at, lawful_basis`.

- **Government/official registries:** National Medical Commission (India) & state councils · US NPI
  Registry (NPPES) & state boards · UK GMC · Australia AHPRA · Canada provincial colleges · EU national
  chambers · WHO/ministry directories.
- **Research/academic:** PubMed/PMC, ORCID, Semantic Scholar API, Crossref, OpenAlex, university faculty
  pages, Google Scholar (per ToS).
- **Institutional:** hospital "find a doctor" directories, clinic sites.
- **Professional:** specialty society public member directories, conference speaker lists.
- **Open/aggregated:** Wikidata/Wikipedia (notable physicians), US CMS Open Payments.
- **Archival:** Internet Archive/Wayback for historical versions (respect terms).

**Historical depth ("80 years"):** bounded by what each source actually publishes and by law. Archival
registry/academic records are ingested where lawfully available; this is stated honestly rather than
implied to be unlimited. **Exclude** login-gated, paywalled-unlicensed, or sensitive/private data.
Provide a public **opt-out + erasure** endpoint.

<a id="appendix-c"></a>
## Appendix C — Version-Wise Build Plan

For each version, deliver: (1) files/code, (2) exact commands, (3) verify-before-next checklist,
(4) which free-tier limits it touches.

- **v0 — Foundations:** monorepo, Docker, Ollama models pulled, Postgres+pgvector, Next.js + NestJS +
  FastAPI hello-world deployed, CI skeleton.
- **v1 — Data model & taxonomy:** full schema + taxonomy import + migrations + super-admin seed.
- **v2 — Ingestion (read-only):** Crawl4AI/Playwright → extraction → provenance, 1–2 lawful sources.
- **v3 — Integrity engine:** dedup + fake detection + quarantine state machine.
- **v4 — Scoring/ranking/tiers:** Section 7 formula → ranking + tier + counters.
- **v5 — Public app + SEO:** listing, search, programmatic pages, JSON-LD, paywall modal + samples.
- **v6 — Monetization:** pricing/currency, qty cap, checkout, allocation+lock, webhooks, Excel+PDF.
- **v7 — Admin app:** all 0.J controls + verify queue + ledger viewer + revenue + admin provisioning.
- **v8 — Always-on + hardening:** continuous ingest, re-tier/rank, full security, monitoring, backups.
- **v9 — Polish & launch:** CWV, a11y, runbook, compliance center, opt-out, go-live checklist.

<div class="pagebreak"></div>

<a id="compliance-notice"></a>
## Compliance & Legal Notice (read before launch)

MedNexora's core activity — aggregating and **reselling personal data of identifiable individuals
(doctors)** — makes it a **regulated data broker**. "The source was public" is **not** a blanket lawful
basis under India's **DPDP Act 2023**, the EU **GDPR**, or comparable laws. Before going live in any
market you must:

1. Document a **lawful basis per field** (e.g. legitimate interest for professional registry data;
   consent where required).
2. Provide and honour a **public opt-out / erasure** flow (built into the platform).
3. Keep **provenance** (source URL + timestamp + basis) for every field.
4. Respect **robots.txt and each source's ToS**; maintain a crawl-policy register; skip disallowed
   sources.
5. **Exclude** sensitive/private data and anything behind login or unlicensed paywalls.
6. **Obtain a data-protection lawyer's sign-off for each jurisdiction** you operate in.

This document specifies the technical controls to support compliance; it is **not legal advice**.

---

*Prepared for MedNexora — Founder Yashwanth T R, Co-Founder Manjunath P. Build-ready, $0-infrastructure,
SEO-first, integrity-enforced. Diagrams in Mermaid; all code copy-paste ready.*
