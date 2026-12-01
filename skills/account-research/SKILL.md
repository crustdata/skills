---
name: account-research
description: >
  Know a company completely. Opens by asking your goal and where your context lives
  (CRM? call recorder? team chat? email?), then routes to 4 modes - account deep-dive & plan
  (external + your internal history with them), org chart (who runs it), tech stack &
  wedge, competitive battlecard. Use for "tell me about <company>", "account plan for
  <company>", "org chart for <company>", "what's their tech stack", "battlecard for
  <competitor>", "how do we beat <X>", "research this account".
display-name: Account Research
category: sales-gtm
icon: building-2
summary: "Know a company before you call it: account plan, org chart, tech stack, or battlecard."
sample-prompts:
  - "Account plan for acme.com. We sell a data-quality platform to engineering teams."
  - "Org chart for Ramp: who runs engineering and who reports to whom?"
  - "Battlecard against clay.com. We sell a data enrichment API to growth teams."
---

# Account Research

Combine public data (Crustdata + web) with what the user's team already knows (CRM, calls, team chat, email).

## Crustdata MCP rules

Server: `https://mcp.crustdata.com/mcp`. Tools take arguments in one `params` object (`crustdata_credit_costs` and `crustdata_credits_check` take none). Examples below show the `params` contents.

- Pass `user_query` (the user's request, verbatim) on every call that accepts it.
- Run independent calls in parallel; keep identify → enrich and search → read sequential.
- `fields` on `crustdata_company_enrich_v2` and `crustdata_people_search_db_v2` takes dot-paths (`headcount.total`); only those return. List every path you read. Whole groups are huge (`headcount` returns its full timeseries). Still large even with paths: `news` (up to 100 articles), `people.*` (one object per person, hundreds on big companies), people search at `limit: 100`. If a result spills to a file, parse the file.
- Use `format: "json"` on search tools when reading fields.
- Plan-gated fields: access differs by account, so use a field when it helps. `crustdata_account_endpoints_v2` (free) lists this account's fields. A gated field 403s the whole call, naming it: remove only that field, re-run, continue, tell the user what was unavailable, and don't retry it this session. Filtering and returning are gated separately.
- Closed-set values (industries, funding rounds, seniority): resolve with `crustdata_autocomplete_person_v2` / `crustdata_autocomplete_company_v2` (free); a wrong value returns zero rows. Seniority levels: `Owner / Partner`, `CXO`, `Vice President`, `Director`, `Experienced Manager`, `Entry Level Manager`, `Strategic`, `Senior`, `Entry Level`, `In Training`.
- Zero people-search results: read `remarks`, which names the condition that emptied it. Fix that condition.
- Errors: 403 → drop the named field (or say the endpoint isn't on this account). 402 → out of credits, stop and tell the user. 429 → wait, retry once. 5xx → retry once, then report the gap and continue.

**Costs.** Call `crustdata_credit_costs` once per run for this account's rates; never quote prices from memory. Track spend by summing each response's "spent" (the footer balance lags). Confirm with the user before a run you estimate above ~25 credits.
- People search bills premium groups per profile, once for filtering and again for returning. Filtering on `experience.employment_details.current.company_id` and returning the title both bill `experience`; the `professional_network.connections` filter bills `professional_network`.
- Search tools bill per result, so `limit: 0` counts and aggregations cost nothing. Empty results are free.

## Step 0: Intake

Skip any question the prompt already answers ("tell me about X" is Mode 1).

1. Read `config/gtm-config.md` / `config/persona-profile.md` in the working directory if present. Otherwise ask "What do you sell, and who's your buyer?" (or suggest **icp-builder**). Never block on it.
2. Ask once per session: "Which of these do you have connected: a CRM? A call recorder? Team chat? Email?" Use only sources the user named that also have a working tool here. A named source with no tool, or whose tool errors, is not connected: say which and suggest reconnecting it.
3. Battlecard: also ask for 2-3 differentiators if no config gives them. If you assume them, say so in the battlecard.
4. Ask the goal and the company:
   1. **Account deep-dive & plan**
   2. **Org chart**: follow `orgchart-playbook.md`
   3. **Tech stack & wedge**
   4. **Competitive battlecard**

## Mode 1: Account deep-dive & plan

### A. External sweep

**Identify → enrich.** `crustdata_company_identify_v2` with one identifier type (`domains` OR `names`). Take the top `confidence_score` match's `company_data.crustdata_company_id`; if the top two are close, ask. Then:

```json
{
  "crustdata_company_ids": [1985131],
  "fields": [
    "basic_info",
    "headcount.total", "headcount.growth_percent",
    "funding.last_round_type", "funding.last_fundraise_date",
    "funding.last_round_amount_usd", "funding.total_investment_usd", "funding.investors",
    "news"
  ]
}
```

- 12-month growth is `headcount.growth_percent.yoy` (`six_months`, `qoq`, `mom` exist too). Before calling a big swing a trend, check the news for an acquisition or merger.
- Round types are slugs (`series_b` → "Series B"). `secondary_market` is a share sale, not a raise.
- `news` items carry `article_title`, `article_url`, `article_publisher_name`, `article_publish_date`: cite them. Read each title; many only mention the company in passing, and dictionary-word names (Clay, Ramp) pull unrelated articles.

**Hiring.** The job index keeps old postings: always filter to the last 90 days (`<D90>` = today minus 90 days, `YYYY-MM-DD`) and say "postings in the last 90 days". The same role is often listed once per job board; dedupe by title before quoting a role count. Run in parallel:

```json
{
  "filters": {"op": "and", "conditions": [
    {"field": "company.basic_info.primary_domain", "type": "=", "value": "acme.com"},
    {"field": "metadata.date_added", "type": "=>", "value": "<D90>"}
  ]},
  "aggregations": [{"type": "group_by", "field": "job_details.category", "agg": "count", "size": 10}],
  "limit": 0
}
```

```json
{
  "filters": {"op": "and", "conditions": [
    {"field": "company.basic_info.primary_domain", "type": "=", "value": "acme.com"},
    {"field": "metadata.date_added", "type": "=>", "value": "<D90>"}
  ]},
  "sorts": [{"field": "metadata.date_added", "order": "desc"}],
  "fields": "title,date_added,url",
  "limit": 15
}
```

`job_details.category` is a rough shape only (big `Others` bucket, overlapping labels, sometimes the company's own ATS codes). For any claim, count with `group_by` on `job_details.title` or `limit: 0` counts with `[.]` on `job_details.title` / `content.description`. State what the hiring implies (20 data engineers → a data problem).

**News, last 90 days.** `crustdata_web_search_v2`, `sources: ["news"]`, `start_date` = today minus 90 days in Unix seconds, quoted company name (`"\"Acme\" funding OR launch OR hires"`), 1-3 queries; if one returns nothing, drop the OR chain and retry with the bare quoted name. Results have no dates or publisher, and `start_date` can let old stories through: check the snippet, and skip ones not about the company (for a subsidiary, exclude the parent's coverage, e.g. `-earnings`). `google.com/goto?...` links aren't citable: cite the same story from enrich `news`, else give the headline without a link.

**Their posts.** `crustdata_social_post_search`, billed per post:

```json
{
  "filters": {"op": "and", "conditions": [
    {"field": "actor.crustdata_entity_id", "type": "=", "value": 1985131},
    {"field": "actor.actor_type", "type": "=", "value": "company"},
    {"field": "date_posted", "type": "=>", "value": "<D90>"}
  ]},
  "fields": ["share_url", "text", "date_posted", "engagement"],
  "limit": 10
}
```

The index can lag by weeks: report the newest `date_posted` so the user knows how fresh the picture is.

**Leadership.** Use people search, not the enrich `people` group (noisy on big companies). Results are unordered, so on a big company add a title condition for the buyer's function (`[.]` on `experience.employment_details.current.title`, e.g. `"Data"`) and run a second small pull for the CEO and founders (`[.]` "Chief Executive" / "Founder"):

```json
{
  "filters": {"op": "and", "conditions": [
    {"field": "experience.employment_details.current.company_id", "type": "=", "value": 1985131},
    {"field": "experience.employment_details.current.seniority_level", "type": "in", "value": ["CXO", "Vice President", "Director", "Owner / Partner"]}
  ]},
  "fields": [
    "basic_profile.name",
    "basic_profile.profile_picture_permalink",
    "experience.employment_details.current.title",
    "experience.employment_details.current.crustdata_company_id",
    "experience.employment_details.current.seniority_level",
    "social_handles.professional_network_identifier.profile_url"
  ],
  "format": "json",
  "limit": 25
}
```

Use only `current` entries whose `crustdata_company_id` is the target (merge several into one title). The `current` entry beats a stale headline. Read titles: investors and board members appear as current, and `seniority_level` mislabels some roles (Chief of Staff as `CXO`). Duplicate or impostor profiles can claim C-titles: keep a C-level name only if the company's site or news confirms it.

### B. Internal sweep (read-only, connected sources only)

- **CRM**: past/open deals, known contacts, notes, why deals died
- **Call recorder**: past calls with the account: their words, objections, promises
- **Team chat**: the account name: chatter, warm intros, who knows them
- **Email**: threads with their domain

Summarize as "our history with them". Never write to these systems. Nothing connected → say the plan is external-only.

### C. The account plan

- One-line read: what they do, where they're going, why now
- **Why we win here**: evidenced pains (cite job post, article, post) mapped to what we sell
- **Who to talk to**: champion / economic-buyer hypotheses
- **Our history** (from B)
- **Entry play**: first move, warm path, opener angle
- **Risks**: incumbent, timing, past failed deal
- 90-day next steps, dated

End with the priced offers (see **Next steps**): contacts for the people under "Who to talk to", and a watch on this account. Also offer a doc, the org chart, or lookalikes via **sales-prospecting**.

## Mode 3: Tech stack & wedge

1. `crustdata_company_technographics` with the company id and `max_technologies: 5` (each entry carries up to ~20 evidence posts; 15 already returns ~90k characters). Read `top_technologies` and `total_technologies`. Each entry has `sources`, `posting_count` and `evidence` (unsorted; web-signal entries have null URL/title/date). Sort evidence by `posted_at`, cite the newest. A tool missing from the list may be below the cut.
2. Probe, in parallel, the tools the user named that step 1 didn't return, plus our own category and direct competitors (e.g. "data catalog" for a catalog seller), last 12 months (`<D365>`):

   ```json
   {
     "filters": {"op": "and", "conditions": [
       {"field": "company.basic_info.primary_domain", "type": "=", "value": "acme.com"},
       {"field": "content.description", "type": "[.]", "value": "dbt"},
       {"field": "metadata.date_added", "type": "=>", "value": "<D365>"}
     ]},
     "aggregations": [{"type": "count"}],
     "limit": 0
   }
   ```

   Use `[.]` for everything you count or cite (`(.)` matches all words in any order, with typos, and floods results). Counts are listings (one role per job board); dedupe by title before quoting roles. For a cited hit, pull a few listings (`fields: "title,date_added,url"`) and check the role; to read a description, use `format: "json"`, `compact: false` and no `fields`. vendors name tools they integrate with in sales, devrel and product posts. Only internal-use roles (data, analytics, finance, IT, platform engineering) make a tool `job-post-confirmed`.
3. Optional context: `crustdata_company_enrich_v2` with `["basic_info", "competitors", "software_reviews", "taxonomy"]` (sanity-check `competitors`; it can be lookalike-name noise). `crustdata_web_fetch_v2` on a specific engineering post or integrations page found via `crustdata_web_search_v2` with `site:`, not a blog index.
4. Classify each tool vs what we sell: **incumbent competitor** (name the switching cost), **complement**, or **gap**.
5. Output: a stack map, each item tagged `job-post-confirmed` (cite the post) or `inferred`. Then **THE WEDGE**: exactly one quoted first-person sentence (under ~35 words) a rep could say, naming the owning team if the evidence shows it. Not a pitch paragraph.

## Mode 4: Competitive battlecard

1. Profile the competitor:
   - identify → enrich (the Mode 1 call)
   - `crustdata_job_search` with the Mode 1 hiring filter, `limit: 0`, two `group_by` aggregations: `job_details.category` and `job_details.title` (`size: 100`) (hiring = roadmap)
   - `crustdata_web_search_v2` news, last 90 days: launches, pricing, exec moves, layoffs
   - `crustdata_social_post_search` with the Mode 1 filter, `limit` ~10: their messaging
   - If connected: CRM deals lost to them and call mentions of them (read-only)
2. The battlecard:
   - Their ICP & strengths, honestly, with sources
   - Their gaps vs our differentiators
   - Landmine discovery questions that expose the gaps
   - Top 3 objections + responses
   - Traps to avoid (their claims we can't beat head-on)
3. Every messaging or momentum claim comes from a source dated in the last 90 days, or is flagged as possibly stale.
4. For a live deal, mark which differentiators matter for this prospect's stated pains.
5. End with the priced offer of a watch on the competitor (see **Next steps**).

## Next steps: priced offers

End every deliverable with the offers that fit it, each with its price from `crustdata_credit_costs` (or the watch preview). Run them only on the user's yes.

**Contacts** (account plan "Who to talk to", org chart people): business emails for the named people.
- First check access, free: `crustdata_account_endpoints_v2` with `path: "/person/contact/enrich"` and with `path: "/batch/person/contact/enrich"` (in parallel). If neither returns `status: "enabled"`, don't offer contacts; tell the user contact enrichment isn't on their plan.
- Offer it with the price from `crustdata_credit_costs`. On yes:
  - Batch, when enabled: `crustdata_batch_person_contact_enrich` with `professional_network_profile_urls`, `fields: ["business_email"]`. It waits for the job; if it returns a `batch_id` without results, fetch them with `crustdata_get_batch` (never resubmit: that bills again).
  - Sync, only when batch isn't enabled: `crustdata_people_contact_enrich` with `professional_network_profile_urls`, `fields: ["contact.business_emails"]`.
  - Both take `verified: true` if the user wants only deliverable addresses. A 403 means skip and tell the user.
- Billed per matched person; unmatched are free. Show the returned emails as they come, with their status, in the deliverable or its CSV.

**Watch** (account plan: this account; battlecard: the competitor). `crustdata_watch_create`, `preview: true` first (free; shows `credits.per_notification`), then create on yes:
- Company changes, `mode: "entity"`, `entity_type: "company"`, `entities: {"crustdata_company_ids": [<id>]}`, `track: {"op": "or", "conditions": [{"field": "news", "type": "added"}, {"field": "headcount.total", "type": "changed"}, {"field": "funding.last_fundraise_date", "type": "changed"}]}`. Billed per notification; the first run and no-change runs are free.
- New job postings, `mode: "discovery"`, `entity_type: "job"`, `filters` on `company.basic_info.crustdata_company_id`. Billed per new posting; the first run is a free baseline.
- Both: `config: {"trigger": {"type": "interval", "every_hours": 24}}`. Ask where to deliver: `notifications` `[{"type": "email", "to": [...]}]` or `[{"type": "slack", "webhook_url": "https://hooks.slack.com/..."}]`; with `[]` the watch is pull-only (read it with `crustdata_watch_runs`). Report the watch id after creating.

## Rules

- Facts get sources (Crustdata result, URL, call, CRM note). Label inference as inference.
- Deliverables: no em dashes, no "delve" / "leverage" / "streamline", no filler sections.
- Default to chat or plain files; render a page only when the deliverable calls for it (the org chart, or a doc/page the user asks for). Rendered output:
  - Crustdata lockup in header or footer: small uppercase "Powered by" + the wordmark from `assets/` (`crustdata-logo-light.png` on light backgrounds, `crustdata-logo-dark.png` on dark), ~17px tall, linking to crustdata.com.
  - Accent `#5547E2` (`#8387FF` on dark). Geist if embeddable, else the system stack. Lucide icons as inline SVG with `currentColor`; no emojis.
  - Company logo (`basic_info.logo_permalink`) and photos (`basic_profile.profile_picture_permalink`): download, downscale photos to ~100px, base64-inline as `data:image/jpeg;base64,...` (the CDN serves `binary/octet-stream`, so remote `<img src>` renders blank). Same for the wordmark. Monogram fallback for missing images.
  - Never clip, ellipsis or silently drop content: wrap, grow cards, add a scroll container. State any cap on the page ("showing 50 of 214"). Look at the rendered output before handing it over.
- Hand off: lookalikes → **sales-prospecting**; no ICP → **icp-builder**.
- Never run a contact lookup or create a watch without the user's yes to that specific offer.

## Tool dependencies

- **Crustdata MCP server** (`https://mcp.crustdata.com/mcp`). Contact enrichment (`crustdata_people_contact_enrich` / `crustdata_batch_person_contact_enrich`) isn't on every plan (checked before offering); the rest works on self-serve plans.
- **Optional connectors**: CRM, call recorder, team chat, email (read-only).
- **Optional, Claude Code**: Python and headless Chrome for the org chart (fallbacks in `orgchart-playbook.md`).
