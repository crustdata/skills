---
name: sales-prospecting
description: >
  Prospecting hub. Opens by asking your GOAL, then routes to 7 playbooks - find new
  companies, lookalikes of best customers, rank my accounts, event prospecting,
  expansion radar, TAM builder, champion tracker (with a watch). Iterative
  Crustdata search, FIT x TIMING x WARMTH scoring, opt-in contacts and watches,
  handoff to sheet or CSV. Use for "build me a list", "find companies like <customer>",
  "who should I prospect", "rank my accounts", "who's hot in my book", "list for
  <conference>", "upsell targets", "how big is this market", "track champions who
  leave customers".
display-name: Sales Prospecting
category: sales-gtm
icon: list-filter
summary: "Seven playbooks: build target lists, rank your book, size the market, track champions."
sample-prompts:
  - "Rank these accounts and tell me who to work first this week: ramp.com, brex.com, deel.com, gusto.com"
  - "Find companies like notion.so and figma.com: US software, 51-1000 employees, raised in the last year"
  - "Which champions left ramp.com or brex.com in the last 6 months, and where did they go?"
---

# Sales Prospecting

Open with **"What's your goal?"** and show the menu, unless the request already names a goal. Route, then run that playbook. Named companies plus titles ("VPs of Sales at gong.io"): identify, then playbook 1 step 3.

1. **Find new companies**: a fresh list from an ICP plus signals
2. **Lookalikes**: companies like the user's best customers
3. **Rank my accounts**: a book, territory or CSV, ranked by who to work first
4. **Event prospecting**: who's at a conference worth meeting
5. **Expansion radar**: growth openings inside existing customers
6. **TAM builder**: market size from real company counts
7. **Champion tracker**: champions who left customers, plus a watch

## Step 0: context (never blocks)

- Read `config/gtm-config.md` / `config/persona-profile.md` in the working directory if present (ICP, what they sell, buyer titles, customers).
- Otherwise ask at most 2 questions inline ("Who do you sell to: industry, size, geo? Which titles buy?") or suggest **icp-builder**. Never block on it.
- Confirm scope in one line before spending credits.

## Crustdata MCP rules

Server: `https://mcp.crustdata.com/mcp`. Tools take arguments in one `params` object (`crustdata_credit_costs` and `crustdata_credits_check` take none). Examples below show the `params` contents.

- Pass `user_query` (the user's request, verbatim) on every call that accepts it.
- Run independent calls in parallel; keep identify → search and search → people sequential.
- `fields` on `crustdata_company_search_db_v2` and `crustdata_people_search_db_v2` takes dot-paths; only those return. List every path you read. Use `format: "json"` when reading fields. On people search pass `truncate: false` (the default 75K cap drops rows it still bills) and keep `limit` ≤ 100.
- Closed-set values (industries, funding rounds, seniority, titles): resolve with `crustdata_autocomplete_company_v2` / `crustdata_autocomplete_person_v2` (free). A wrong value returns zero rows. Industries filter on `basic_info.industries` (e.g. `Software Development`); rounds are snake_case (`series_a`). Seniority levels: `Owner / Partner`, `CXO`, `Vice President`, `Director`, `Experienced Manager`, `Entry Level Manager`, `Strategic`, `Senior`, `Entry Level`, `In Training`.
- Company search: `locations.country` takes ISO-3 (`USA`), though autocomplete shows full names. No `between`: send `=>` and `=<` leaves. 12-month growth is `headcount.growth_percent.12m` (filterable, not sortable). A drop beyond -50% at a company that is still hiring is usually a data artifact (Ramp read -61% with 300+ new postings): don't score on it. `locations.country` also matches non-HQ offices: return `locations.headquarters` and drop rows headquartered elsewhere. The response carries `total_count`.
- People search: filter `experience.employment_details.current.company_id` / `.company_website_domain`; they return as `.crustdata_company_id` / `.company_website`. Profile URL: `social_handles.professional_network_identifier.profile_url`. A person matches if ANY current entry matches, so keep only `current` entries at the target company. Zero results: read `remarks`, which names the condition that emptied it.
- Dedupe across rounds with `exclude_profiles` / `exclude_names` on people search.
- Plan-gated fields: access differs by account, so use a field when it helps. `crustdata_account_endpoints_v2` (free, `include_fields: true`) lists this account's fields. A gated field 403s the whole call, naming it: remove only that field, re-run, continue, tell the user what was unavailable, and don't retry it this session.
- Errors: 403 → drop the named field (or say the endpoint isn't on this account). 402 → out of credits, stop and tell the user. 429 → wait, retry once. 5xx → retry once, then report the gap and continue.

**Costs.** Call `crustdata_credit_costs` once per run for this account's rates; never quote prices from memory. State the estimate before any paid step, and confirm with the user before a run you estimate above ~25 credits. Track spend by summing each response's "spent".
- Search bills per result plus premium groups, once for filtering and again for returning. Company: `headcount`, `funding` and `taxonomy` are premium. People: filtering on the employer and returning the title both bill `experience`; the `professional_network.connections` filter bills `professional_network`, so it's opt-in.
- `crustdata_job_search` with `limit: 0` and aggregations is free. Empty results are free. Company search has no `limit: 0`: a count is `limit: 1`, read `total_count`.

## Playbooks

### 1. Find new companies

Intake: ICP (industry, size, geo, stage) + signals (palette below) + buyer titles + rows wanted.

1. Resolve every categorical value via autocomplete.
2. Broad `crustdata_company_search_db_v2` at `limit: 10`, read them, refine 2-4 rounds at `limit: 10` (stage, raise size, `basic_info.year_founded`, growth floor), then pull the final list. Report what each round dropped. To rank by growth, filter on it and sort on `headcount.total` or `funding.last_fundraise_date`.

```json
{
  "filters": {"op": "and", "conditions": [
    {"field": "basic_info.industries", "type": "in", "value": ["Software Development"]},
    {"field": "locations.country", "type": "=", "value": "USA"},
    {"field": "headcount.total", "type": "=>", "value": 51},
    {"field": "headcount.total", "type": "=<", "value": 1000},
    {"field": "funding.total_investment_usd", "type": "=>", "value": 5000000},
    {"field": "headcount.growth_percent.12m", "type": ">", "value": 20}
  ]},
  "fields": ["crustdata_company_id", "basic_info.name", "basic_info.primary_domain", "headcount.total",
             "headcount.growth_percent.12m", "funding.last_round_type", "funding.last_fundraise_date"],
  "sorts": [{"field": "funding.last_fundraise_date", "order": "desc"}],
  "format": "json",
  "limit": 25
}
```

3. People: start with one `crustdata_people_search_db_v2` scoped to the shortlist ids, buyer seniority, and an `or` group of `[.]` title leaves for the buyer's function (`function_category` misses most leaders). Exclude advisors, investors and look-alike roles (`field`, `solutions`, `sales`, `chief of staff` for engineering buyers) with `(!)` leaves, one value each.

```json
{
  "filters": {"op": "and", "conditions": [
    {"field": "experience.employment_details.current.company_id", "type": "in", "value": [778629, 691669]},
    {"field": "experience.employment_details.current.seniority_level", "type": "in", "value": ["Director", "Vice President", "CXO"]},
    {"op": "or", "conditions": [
      {"field": "experience.employment_details.current.title", "type": "[.]", "value": "Engineering"},
      {"field": "experience.employment_details.current.title", "type": "[.]", "value": "Chief Technology"},
      {"field": "experience.employment_details.current.title", "type": "[.]", "value": "CTO"}
    ]},
    {"field": "experience.employment_details.current.title", "type": "(!)", "value": "advisor"},
    {"field": "experience.employment_details.current.title", "type": "(!)", "value": "investor"}
  ]},
  "fields": ["basic_profile.name", "experience.employment_details.current.title",
             "experience.employment_details.current.name", "experience.employment_details.current.crustdata_company_id",
             "social_handles.professional_network_identifier.profile_url"],
  "format": "json", "truncate": false, "limit": 50
}
```

Recheck uncovered companies individually with the same buyer filters (`limit: 1`). Keep every company: only a successful zero-result check means "no buyer found"; errors or budget caps mean "coverage incomplete".

4. Score FIT x TIMING x WARMTH → 🔥/🟡/⚪, with the driving signal and its date on every row. FIT: how many ICP criteria and buyer signals match. TIMING: the playbook 3 tiers. WARMTH: a known contact, shared investor or customer alumni. 🔥 needs strong FIT and TIMING; when every row shares the same timing (sorted by raise date), separate them on FIT and hiring.

### 2. Lookalikes

1. `crustdata_company_identify_v2` the seeds, one identifier type per call (`domains` OR `names`, up to 25), `fields: ["basic_info"]`. Take the top `confidence_score` match per seed; accept a domain match only if `primary_domain` / `all_domains` contains the input.
2. One company search with `crustdata_company_id` `in` the seed ids, returning `basic_info.industries` (comes back as `taxonomy.professional_network_industries`), `headcount.total`, `headcount.growth_percent.12m`, `funding.last_round_type`, `locations.country`. Read the shared traits.
3. Those traits become the filters for playbook 1 step 2. Exclude seeds and existing customers with `crustdata_company_id` `not_in`.

### 3. Rank my accounts

1. Identify every row (batches of 25, in parallel). Flag unresolved rows in the output; never drop them silently.
2. One company search with `crustdata_company_id` `in` the ids, `limit` = id count, fields `basic_info.name`, `funding.last_round_type`, `funding.last_fundraise_date`, `funding.total_investment_usd`, `headcount.total`, `headcount.growth_percent.12m` (also `.6m`, `.3m` if useful).
3. Optional, free: open-role counts per account, last 90 days (`<D90>` = today minus 90 days):

```json
{
  "filters": {"op": "and", "conditions": [
    {"field": "company.basic_info.crustdata_company_id", "type": "in", "value": [689494, 691669]},
    {"field": "metadata.date_added", "type": "=>", "value": "<D90>"}
  ]},
  "aggregations": [{"type": "group_by", "field": "company.basic_info.crustdata_company_id", "agg": "count", "size": 100}],
  "limit": 0
}
```

   The job index keeps old postings and lists one role per job board: say "postings in the last 90 days". Accounts with 0 postings are missing from the buckets.
4. Score, timing-weighted: raise <3 months 🔥, 3-12 months 🟡, older ⚪. `secondary_market`, `private_equity`, crowdfunding and debt rounds aren't raises (also exclude them when sorting by raise date). Bump a tier for 12-month growth >20% or postings in the last 90 days above ~10% of headcount. Flag acquired companies (identify description, news) instead of scoring them. Output: ranked table, one-line "why" per row, this week's top 5.

### 4. Event prospecting

1. Source the roster; never invent attendees. `crustdata_web_search_v2` with `sources: ["web"]`, query `"<event> sponsors exhibitors"`, then `crustdata_web_fetch_v2` the official sponsor/exhibitor page. A user-provided list works too.
2. Identify the roster → one company search filtering to the ICP → people via playbook 1 step 3.
3. Optional: people posting about the event. `crustdata_social_post_search` with `text` `[.]` the event name, `date_posted` `=>` recent; run `limit: 0` first (free count), then a deliberate `limit` (10-20). The index can lag weeks.
4. Deliverable: meet-list ranked by fit, with booth/tier and an opener referencing the event.

### 5. Expansion radar

Input: customer list. Identify first, then sweep the whole book with scoped searches, not one call per account:

- **New money**: the playbook 3 company search.
- **New execs**: people search, `current.company_id` `in` customer ids, senior levels, `experience.employment_details.current.start_date` `=>` today minus 6 months. Return name, current title/name/crustdata_company_id/start_date, profile URL. A new exec in the function the user sells to is the best expansion trigger.
- **Hiring**: the playbook 3 job count. For tech named in postings, add `content.description` `[.]` the tool name (`(.)` is typo-tolerant and floods results).
- **Warm paths**: champions from config or playbook 7, and the referral ask.

Output per customer: opportunity, evidence (dated), rough size (seats/teams), warm path, suggested play. Rank the book by readiness.

### 6. TAM builder

Bottom-up: real company counts x ACV. Each layer is one company search with `limit: 1`, `fields: ["crustdata_company_id"]`, read `total_count`. Run layers in parallel.

- **TAM**: the user's stated segment, or the broadest qualifying definition (industry, geo, size).
- **SAM**: + what the product/GTM serves today (raise size, stage, geo). Optional "SAM, growing" with the growth floor.
- **SOM**: SAM x a stated win rate (default: show 3% and 10%, labeled as assumptions), or rep capacity. Never a database count.

$ = count x ACV (from config or the user). Print the exact filters next to every count. Cross-check top-down with `crustdata_web_search_v2` for analyst market-size figures, shown side by side; if they measure a different thing (global SaaS revenue), say so rather than compare. Offer breakdowns (size band, geo, stage) as extra count queries.

### 7. Champion tracker

1. People search for people who left customers and moved elsewhere:

```json
{
  "filters": {"op": "and", "conditions": [
    {"op": "and", "conditions": [
      {"field": "experience.employment_details.company_website_domain", "type": "in", "value": ["ramp.com", "brex.com"]},
      {"field": "experience.employment_details.end_date", "type": "=>", "value": "<D180>"},
      {"field": "experience.employment_details.seniority_level", "type": "in", "value": ["Experienced Manager", "Director", "Vice President", "CXO", "Owner / Partner"]}
    ]},
    {"field": "experience.employment_details.current.company_website_domain", "type": "not_in", "value": ["ramp.com", "brex.com"]},
    {"field": "experience.employment_details.past.title", "type": "(!)", "value": "advisor"},
    {"field": "experience.employment_details.past.title", "type": "(!)", "value": "investor"},
    {"field": "experience.employment_details.past.title", "type": "(!)", "value": "board"}
  ]},
  "fields": ["basic_profile.name", "experience.employment_details.current.title", "experience.employment_details.current.name",
             "experience.employment_details.current.start_date", "experience.employment_details.current.company_website", "experience.employment_details.past.title",
             "experience.employment_details.past.name", "experience.employment_details.past.company_website",
             "experience.employment_details.past.end_date", "social_handles.professional_network_identifier.profile_url"],
  "format": "json", "truncate": false, "limit": 25
}
```

   The inner `and` group makes one job match both conditions: they left a customer within the window (`<D180>` = today minus 180 days), at manager level or above (the champion cut; drop that leaf if the user wants every leaver). The `not_in` removes most internal movers. Estimate the cost from `total_count` and confirm before paging; page with `cursor` at `limit: 25` (bigger pages overflow).
2. Read the rows and drop, with a stated reason: internal moves the filter missed (check `current.company_website` and `current.name`), "current" roles that started before the exit (side gigs), people with no new role (list separately), acquisition or rebrand moves (nobody left), interns and short junior stints, side roles (angel, advisor) listed as current.
3. Rows: name, was [title] at [customer] (left [date]), now [title] at [company], since [date], profile URL. Flag landings at the user's competitors.
4. Offer the champion watch (see **Next steps**).

## Signal palette (offer at intake)

Growth (headcount %, revenue band) · Funding (recency, stage, size, investors) · Hiring (the role whose pain you solve, posting surge, tech named in postings) · Content (people or company posting a keyword) · People (champion moved, new exec, customer alumni) · Company events (news, launches) · Disqualifiers (layoffs, existing customers, competitors).

## Next steps: priced offers

End every list with the offers that fit, each priced from `crustdata_credit_costs` (or the watch preview). Run them only on the user's yes.

**Contacts** (people from playbooks 1, 4, 5, 7): business emails.
- First check access, free: `crustdata_account_endpoints_v2` with `path: "/person/contact/enrich"` and with `path: "/batch/person/contact/enrich"` (in parallel). If neither returns `status: "enabled"`, don't offer contacts; tell the user contact enrichment isn't on their plan.
- On yes:
  - Batch, when enabled: `crustdata_batch_person_contact_enrich` with `professional_network_profile_urls` (≤300), `fields: ["business_email"]`. If it returns a `batch_id` without results, fetch them with `crustdata_get_batch`. Never resubmit: that bills again.
  - Sync, only when batch isn't enabled: `crustdata_people_contact_enrich` with `professional_network_profile_urls` (≤100), `fields: ["contact.business_emails"]`.
  - `verified: true` if the user wants only deliverable addresses. A 403 means skip and tell the user.
  - No substitutes: no `crustdata_people_enrich_v2` email fields, no guessed address patterns.
- Billed per matched person. Show the returned emails as they come, with their status, in the list or its CSV. Don't filter them.

**Watches.** `crustdata_watch_create` with `preview: true` first (free; shows `count` and `credits.per_notification`), then create on yes. The preview `count` is every current match, not weekly volume; the default cap is 25 records per run:
- Champion tracker: `mode: "discovery"`, `entity_type: "person"`, the step 1 filters with the inner group replaced by `experience.employment_details.past.company_website_domain` `in` the customers plus `recently_changed_jobs` `=` true (a fixed date would go stale). It also catches long-gone alumni who change jobs; say so at the offer. Billed per new person.
- New ICP companies (playbooks 1, 2): `mode: "discovery"`, `entity_type: "company"`, the final filters plus `funding.last_fundraise_date` `=>` today. Billed per new company.
- Hiring at accounts (playbooks 3, 5): `mode: "discovery"`, `entity_type: "job"`, `company.basic_info.crustdata_company_id` `in` the ids. Billed per new posting.
- All: the first run is a free baseline. `config: {"trigger": {"type": "interval", "every_hours": 168}}` (weekly; ask). Ask where to deliver: `notifications` `[{"type": "email", "to": [...]}]` or `[{"type": "slack", "webhook_url": "https://hooks.slack.com/..."}]`; with `[]` it's pull-only (read with `crustdata_watch_runs`). Report the watch id after creating.

**Handoff**: CSV for a sequencer or CRM, a spreadsheet, or **account-research** on the top accounts.

## Rules

- Discovery playbooks iterate; never dump round-1 results. A scoped lookup on named companies is one round.
- Junk filter: advisors, investors, board, placeholder headlines, geo or role mismatches.
- Every row shows its signal and date. Label inference as inference.
- Drafted text (openers, plays, referral asks): no em dashes, no "delve" / "leverage" / "streamline", no filler.
- Default to chat tables or CSV; render a page only when the user asks. Rendered output:
  - Crustdata lockup in header or footer: small uppercase "Powered by" + the wordmark from `assets/` (`crustdata-logo-light.png` on light backgrounds, `crustdata-logo-dark.png` on dark), ~17px tall, linking to crustdata.com.
  - Accent `#5547E2` (`#8387FF` on dark). Geist if embeddable, else the system stack. Lucide icons as inline SVG with `currentColor`; no emojis (tiers become colored pills).
  - Company logos (`basic_info.logo_permalink`, from identify) and photos (`basic_profile.profile_picture_permalink`): download and base64-inline as `data:image/jpeg;base64,...` (the CDN serves `binary/octet-stream`, so remote `<img src>` renders blank). Same for the wordmark. Monogram fallback.
  - Never clip, ellipsis or silently drop content: wrap, grow cards, add a scroll container. State any cap ("showing 50 of 214"). Look at the rendered output before handing it over.
- Never run a contact lookup or create a watch without the user's yes to that specific offer.

## Tool dependencies

- **Crustdata MCP server** (`https://mcp.crustdata.com/mcp`): `crustdata_company_identify_v2`, `crustdata_company_search_db_v2`, `crustdata_people_search_db_v2`, `crustdata_job_search`, `crustdata_autocomplete_company_v2`, `crustdata_autocomplete_person_v2`, `crustdata_web_search_v2`, `crustdata_web_fetch_v2`, `crustdata_social_post_search`, `crustdata_credit_costs`, `crustdata_account_endpoints_v2`, `crustdata_watch_create`, `crustdata_watch_runs`. Contact enrichment (`crustdata_people_contact_enrich` / `crustdata_batch_person_contact_enrich` / `crustdata_get_batch`) isn't on every plan (checked before offering).
