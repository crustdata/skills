---
name: meeting-prep
description: >
  Today's calls and today's inbound. Three modes - score an inbound lead against your
  ICP (single or a whole day's batch, ranked), build a one-screen pre-call brief
  (company + person + 3 talking points, one sharp opener, 2 discovery questions, the
  likely objection), and build a call plan (discovery question plan mapped to a
  qualification framework, or a demo flow built only from pains the prospect actually
  stated). Runs on Crustdata company, people, job, news, and post data. Use for
  "prep my 2pm", "prep my call with <company>", "score this lead", "is this inbound
  worth my time", "triage today's inbound", "build me a discovery plan".
display-name: Meeting Prep
category: sales-gtm
icon: calendar-clock
summary: "Score today's inbound, and walk into every call with a one-screen brief on who you're meeting."
sample-prompts:
  - "Prep my 2pm with browserbase.com. I'm meeting their Head of Engineering, linkedin.com/in/eli-bingham."
  - "Score this inbound lead: jordan@vercel.com, Director of Platform. We sell CI tooling to US software companies."
  - "Build a MEDDICC discovery plan for my call with ramp.com. We sell data-quality tooling to engineering teams."
---

# Meeting Prep

Three modes. Pick from the ask; ask only if it's unclear.

1. **Inbound triage**: "score this lead", "triage today's inbound"
2. **Pre-call brief**: "prep my 2pm", "prep my call with X"
3. **Call plan**: "discovery plan", "demo flow"

Every deliverable is one screen, every claim carries a date, nothing is invented to fill a section.

## Crustdata MCP rules

Server: `https://mcp.crustdata.com/mcp`. Tools take arguments in one `params` object (`crustdata_credit_costs` and `crustdata_credits_check` take none). Examples below show the `params` contents.

- Pass `user_query` (the user's request, verbatim) on every call that accepts it.
- Run independent calls in parallel; keep identify → enrich/search sequential.
- `fields` takes dot-paths; only those return. List every path you read. Whole groups are huge (enrich `headcount` returns its full timeseries). Use `format: "json"` on search tools when reading fields.
- Path names differ by tool: for 12-month headcount growth, enrich takes `headcount.growth_percent` in `fields` and returns it at `.yoy` (requesting `.yoy` itself is a 400); company search takes and returns `headcount.growth_percent.12m`.
- Round types are slugs (`series_b` → "Series B"). `secondary_market` is a share sale, not a raise.
- Plan-gated fields: access differs by account, so use a field when it helps. `crustdata_account_endpoints_v2` (free, `include_fields: true`) lists this account's fields. A gated field 403s the whole call, naming it: remove only that field, re-run, continue, tell the user what was unavailable, and don't retry it this session. Filtering and returning are gated separately.
- Closed-set values (industries, seniority): resolve with `crustdata_autocomplete_company_v2` / `crustdata_autocomplete_person_v2` (free); a wrong value returns zero rows.
- Errors: 403 → drop the named field (or say the endpoint isn't on this account). 402 → out of credits, stop and tell the user. 429 → wait, retry once. 5xx → retry once, then report the gap and continue. A failed call is a gap to report, never "no signal".

**Costs.** Call `crustdata_credit_costs` once per run for this account's rates; never quote prices from memory. Track spend by summing each response's "spent" (the footer balance lags). Confirm with the user before a run you estimate above ~25 credits (e.g. briefs for several meetings).
- Search tools bill per result plus premium groups (per result, on the filter side and again on the response side). `limit: 0` counts and aggregations cost nothing. Empty results are free.

Dates below: `<D60>` / `<D90>` / `<D365>` = today minus 60 / 90 / 365 days, `YYYY-MM-DD`.

## Step 0: context (never blocks)

- Read `config/gtm-config.md` / `config/persona-profile.md` in the working directory if present: ICP, what you sell, buyer titles, customers, competitors, voice.
- Otherwise ask once, inline: "Who do you sell to (industry, size, geo), which titles buy, and who are your competitors?" Or suggest **icp-builder**. Proceed with what you have.
- If a CRM, call recorder, or email tool is connected and working, sweep it read-only for the same domain (past threads, calls, deal notes). Never write. The deliverable must stand on public data alone.
- "Prep my 2pm" with no calendar connected: ask for the company and who you're meeting.

## Resolve a company (every mode)

`crustdata_company_identify_v2` with `domains` (or `names`; one type per call, up to 25):

```json
{"domains": ["ramp.com", "vercel.com"], "user_query": "..."}
```

- Deduplicate identifiers, identify in chunks of 25, then map results back to every input lead.
- **Never identify a free-mail domain** (gmail.com, yahoo.com, outlook.com, hotmail.com, icloud.com, proton.me, aol.com and similar): it returns junk matches. Mark that lead "personal email, no company".
- Accept a match only if its `basic_info.primary_domain` or `basic_info.all_domains` contains the input domain. Otherwise take the top `confidence_score`; if the top two are close, ask.
- Read `company_data.crustdata_company_id`, plus free `basic_info.name`, `basic_info.industries`, `basic_info.description`, `basic_info.logo_permalink`. `basic_info.employee_count_range` lags; use `headcount.total` for size.
- No match → list it as unresolved with the reason. Never guess a company. A name with several equal matches and no user to ask → stop at identify and ask for the domain or a LinkedIn URL.

## Mode 1: Inbound triage

Input: name, work email, company or domain, self-reported title, maybe a note or LinkedIn URL.

### Step 1: firmographics for the whole batch

Apply the free disqualifiers first (competitor, existing customer, free-mail domain): those leads get no paid calls. Resolve the rest, then use `crustdata_company_search_db_v2` scoped to the unique ids (not one enrich per lead). Industry comes free from identify, so don't request `taxonomy`.

```json
{
  "filters": {"field": "crustdata_company_id", "type": "in", "value": [689494, 631347]},
  "fields": [
    "crustdata_company_id", "basic_info.name", "basic_info.primary_domain",
    "headcount.total", "headcount.growth_percent.12m",
    "funding.last_round_type", "funding.last_fundraise_date", "funding.last_round_amount_usd",
    "locations.country"
  ],
  "format": "json",
  "limit": 25
}
```

Follow every `next_cursor` via `cursor`, keeping filters and fields unchanged. Merge by `crustdata_company_id`, then restore all input lead rows. Missing records or failed pages are data gaps, not zero headcount.

`locations.country` returns ISO-3 (`USA`). Single lead: use `crustdata_company_enrich_v2` instead, with the same paths (`headcount.growth_percent` in place of `.12m`; read `.yoy`) plus `news`. Batch: score news only for leads one point short of Route now, enriching their unique ids in chunks of at most 25 with `fields: ["news"]` (large: ~100 items per company).

### Step 2: timing signals, free

Run `crustdata_job_search` company-count aggregations in chunks of at most 100 ids:

```json
{
  "filters": {"op": "and", "conditions": [
    {"field": "company.basic_info.crustdata_company_id", "type": "in", "value": [689494, 631347]},
    {"field": "metadata.date_added", "type": "=>", "value": "<D90>"}
  ]},
  "aggregations": [{"type": "group_by", "field": "company.basic_info.crustdata_company_id", "agg": "count", "size": 100}],
  "limit": 0
}
```

Repeat with a `[.]` condition on `job_details.title` for the buyer function (e.g. "Data", "Platform").

Verify every positive company, single or batch, with a per-company `group_by` on `job_details.title`: same keyword and date filters, `size: 1000`, `agg: "count"`, `limit: 0`, `format: "json"`. Count only titles in the ICP function; HR/employee-data roles don't qualify for engineering buyers. Award a point only for a qualifying title. If bucket counts sum below `total_count`, report qualifying postings as "at least N", or "unconfirmed" with no point if none qualify. Only complete buckets establish zero relevant postings.

No bucket in a complete company-count response means 0. Say "N postings in the last 90 days", never "N open roles"; job boards can duplicate roles.

### Step 3: the person

- **LinkedIn URL given** → `crustdata_people_enrich_v2` with the brief's person `fields` (Mode 2). For a batch, only if the user asks.
- **No URL** → use the form title and **label it self-reported**.
- Match the title to the ICP's buyer titles. `experience.employment_details.current.seniority_level` gives the band (`Owner / Partner`, `CXO`, `Vice President`, `Director`, `Experienced Manager`, `Entry Level Manager`, `Strategic`, `Senior`, `Entry Level`, `In Training`); read the title too, the band mislabels some roles.

### Step 4: score out of 7, show the work

| Component | Points | What earns them |
|---|---|---|
| Firmographic fit | 0-3 | One point each: industry, size band, geography vs the ICP. Judge industry by what the company does (`basic_info.description`), not the label alone, and say which you used. If both are missing or junk, mark the point "assumed" and say why. Outside the size band loses the point; only below the floor disqualifies |
| Buyer-title match | 0-2 | Named buyer title or band = 2; adjacent or influencer = 1; unrelated = 0 |
| Timing | 0-2 | One point each, max 2: raise inside 6 months, 12-month growth above 20%, postings in the function you sell to (last 90 days), news inside 60 days that is about the company and signals change (a raise, launch, exec hire, expansion, acquisition); stock and earnings coverage doesn't count |

Never output a close-probability %.

**Hard disqualifiers override the score**: a competitor (from config or the user's list; ask if neither exists before applying it), an existing customer (route to the account owner), a student or job seeker, a personal email with no resolvable company, a geography you can't serve, headcount below your floor. Name the one that fired.

**Verdicts** (emoji in chat only; coloured pills in rendered output):
- 🔥 **Route now**: fit ≥ 2, title ≥ 1, at least one timing point, no disqualifier
- 🟡 **Nurture**: real company, wrong moment or person. Say what would flip it
- ⚪ **Decline**: no fit or a disqualifier fired

Every row shows reasons with dates ("Series G, 2026-10-09", "78 postings in the last 90 days"). A growth reading treated as unconfirmed (see Rules) earns no timing point.

**Batch**: one table: Lead | Company | Fit | Title | Timing | Score | Verdict | Why now. Sort by score, group by verdict. Unresolved leads go in a short list below with the reason. Close with "the three to call back today".

To rank your own book or a CSV of accounts, use **sales-prospecting** instead.

End with the priced offers (see **Next steps**): a watch on the Route-now accounts.

## Mode 2: Pre-call brief

Input: company (domain or name) and who you're meeting (name, ideally a LinkedIn URL).

### Pulls

Resolve the company, then run these in parallel:

**Company**, `crustdata_company_enrich_v2`:

```json
{
  "crustdata_company_ids": [1985131],
  "fields": [
    "basic_info.name", "basic_info.description",
    "headcount.total", "headcount.growth_percent",
    "funding.last_round_type", "funding.last_fundraise_date",
    "funding.last_round_amount_usd", "funding.total_investment_usd",
    "news"
  ]
}
```

`news` returns up to 100 items (`article_title`, `article_url`, `article_publisher_name`, `article_publish_date`, `source`); it can't be filtered in the request. Keep items inside 60 days; label older ones background. Cite an item only if its title is about the company: many only match a word in the name ("browser-based" for Browserbase), and `source: "crunchbase"` items are often about investors or other portfolio companies. `funding.last_fundraise_date` can differ from the announcement date: if news carries the announcement, quote that date.

**Hiring**, `crustdata_job_search`:

```json
{
  "filters": {"op": "and", "conditions": [
    {"field": "company.basic_info.crustdata_company_id", "type": "=", "value": 1985131},
    {"field": "metadata.date_added", "type": "=>", "value": "<D90>"}
  ]},
  "sorts": [{"field": "metadata.date_added", "order": "desc"}],
  "fields": "title,date_added,url",
  "limit": 15
}
```

Dedupe by title before quoting roles. On a big company, use a `limit: 0` `group_by` on `job_details.title` instead.

**Person**, `crustdata_people_enrich_v2` (1 profile):

```json
{
  "professional_network_profile_urls": ["https://www.linkedin.com/in/eli-bingham"],
  "fields": [
    "basic_profile",
    "experience.employment_details.current.name",
    "experience.employment_details.current.title",
    "experience.employment_details.current.crustdata_company_id",
    "experience.employment_details.current.start_date",
    "experience.employment_details.current.seniority_level",
    "experience.employment_details.past.name",
    "experience.employment_details.past.title",
    "experience.employment_details.past.start_date",
    "experience.employment_details.past.end_date",
    "education.schools.school",
    "education.schools.end_year",
    "social_handles.professional_network_identifier.profile_url"
  ]
}
```

Use the `current` entry whose `crustdata_company_id` is the target. No match → confirm the URL, then run the brief company-only and say the person block is thin. No URL → ask for it, or run company-only.

**Their posts**, after the person enrich (needs `crustdata_person_id`), `crustdata_social_post_search`, billed per post:

```json
{
  "filters": {"op": "and", "conditions": [
    {"field": "actor.crustdata_entity_id", "type": "=", "value": 788154},
    {"field": "actor.actor_type", "type": "=", "value": "person"},
    {"field": "date_posted", "type": "=>", "value": "<D90>"}
  ]},
  "fields": ["share_url", "text", "date_posted", "engagement.total_reactions"],
  "format": "json",
  "limit": 5
}
```

Run it with `limit: 0` first (free); fetch only if the count is above 0. The index can lag by weeks: say how fresh the newest post is. Zero posts → "no public posts in the last 90 days".

**Optional news gap-fill**: if enrich `news` has nothing inside 60 days, one `crustdata_web_search_v2` with `sources: ["news"]`, `start_date` = today minus 60 days in Unix seconds, query = the quoted company name. Results have no dates or publisher and `google.com/goto?...` links aren't citable: give the headline with "date unconfirmed", or skip it.

### The deliverable: one screen, in this order

**Company**: one line on what they do; headcount and 12-month growth; last round with date; 3-5 dated signals (news with URLs, the hiring shape, funding). State what the hiring implies.

A dated job posting inside 60 days counts as a real signal for the opener.

**Person**: role and tenure (from `start_date`), career path in one line, recent posts with dates, common ground (shared employer, school, city) only if real.

**What the rep reads**
1. **Three talking points**, each one sentence with evidence and date.
2. **One opener**, a single quoted sentence referencing something real dated inside 60 days. If nothing exists, say so and use role context. Never invent a recent event.
3. **Two discovery questions**, open and specific to this account.
4. **Likely objection + pre-empt**: the one objection this person is most likely to raise and the sentence that defuses it.

A section with nothing real is cut, with one line saying why.

**Several meetings**: identify all at once, then one brief per meeting in calendar order. Estimate the total from `crustdata_credit_costs` and confirm above ~25 credits.

End with the priced offers (see **Next steps**): business emails for attendees you don't have emails for, and a watch on the account.

## Mode 3: Call plan

Say which: **discovery** or **demo**.

### Discovery plan

Run the Mode 2 company, hiring and person pulls (posts if the person posts), but deliver only the plan below, not the brief.

1. **Two or three pain hypotheses, each with dated evidence** (postings, funding, growth, posts, news). Test them free with `limit: 0` counts, in parallel:

   ```json
   {
     "filters": {"op": "and", "conditions": [
       {"field": "company.basic_info.crustdata_company_id", "type": "=", "value": 1985131},
       {"field": "content.description", "type": "[.]", "value": "observability"},
       {"field": "metadata.date_added", "type": "=>", "value": "<D365>"}
     ]},
     "aggregations": [{"type": "count"}],
     "limit": 0
   }
   ```

   Use `[.]` for every keyword you count or cite (`(.)` floods results). A zero means "the postings don't mention X", not "they don't do X". Say it that way.

2. **8-12 open questions**, each mapped to a framework slot (MEDDICC by default; SPICED or another if the user or config says), the hypothesis it tests, and why now:

   | Slot | Question | Tests |
   |---|---|---|
   | Metrics | "How are you measuring the cost of that today?" | Hypothesis 1 is quantified |
   | Pain | "Walk me through what happens when a pipeline breaks at 2am." | Hypothesis 1 is real |
   | Champion | "Who else feels this every week?" | Multithreading path |

   Open, not leading, no yes/no. Never ask what the data already answered (headcount, funding). Order: situation, pain, impact, process.

3. **Committed next step**: the exact ask with a timeframe and a person (by name if known, else by role): "Would it make sense to get your platform lead on a 30-minute working session next Tuesday?"

4. **Coverage check**: framework slots this call won't fill.

### Demo flow

A stated pain is a problem the prospect said they want solved. A situation ("we're growing fast") or a behaviour (pricing-page visits) is context, not a pain. Sources: the user's discovery notes, a discovery plan earlier in this session, or a connected recorder/CRM (read-only). Public signals are hypotheses, never stated pains: keep them under separate headings. Run the Mode 2 company and hiring pulls only once the company is resolved.

**Thin discovery → say so first**: "You have one stated pain and two hypotheses. This demo will be generic. Want a 15-minute discovery block at the top instead?" Build the short version only if they still want it. Zero stated pains → the flow is a discovery block (4-6 open questions, the Discovery plan rules), the recap, and the close; no demo beats.

1. **Recap open**: their pains in their words; confirm before showing anything.
2. **One beat per stated pain**, in their priority order: what you'll show and why it matters to them, show it, confirm ("does that match how your team would use it?"). No stated pain → no beat. A beat built on a hypothesis is labeled as one.
3. **Close plan**: next step, who else needs to see it, what they decide, by when.

List what you're **not** showing and why.

## Next steps: priced offers

End the deliverable with the offers that fit, each priced from `crustdata_credit_costs` (or the watch preview). Run them only on the user's yes.

**Contacts** (brief attendees without an email).
- First check access, free: `crustdata_account_endpoints_v2` with `path: "/person/contact/enrich"` and with `path: "/batch/person/contact/enrich"` (in parallel). If neither returns `status: "enabled"`, don't offer contacts; tell the user contact enrichment isn't on their plan.
- On yes:
  - Batch enabled: `crustdata_batch_person_contact_enrich` with `professional_network_profile_urls`, `fields: ["business_email"]`. If it returns a `batch_id` without results, fetch them with `crustdata_get_batch` (never resubmit: that bills again).
  - Only sync enabled: `crustdata_people_contact_enrich` with `professional_network_profile_urls`, `fields: ["contact.business_emails"]`.
  - Both take `verified: true` for deliverable-only addresses. A 403 means skip and tell the user.
- Billed per matched person; unmatched are free. Show the returned emails as they come, with their status.

**Watch** (brief and call plan: the account; triage: Route-now accounts). `crustdata_watch_create` with `preview: true` first (free; shows `credits.per_notification`), then create on yes:
- `mode: "entity"`, `entity_type: "company"`, `entities: {"crustdata_company_ids": [<ids>]}`, `track: {"op": "or", "conditions": [{"field": "news", "type": "added"}, {"field": "headcount.total", "type": "changed"}, {"field": "funding.last_fundraise_date", "type": "changed"}]}`, `config: {"trigger": {"type": "interval", "every_hours": 24}}`. Billed per notification; the first run and no-change runs are free.
- Ask where to deliver: `notifications` `[{"type": "email", "to": [...]}]` or `[{"type": "slack", "webhook_url": "https://hooks.slack.com/..."}]`; with `[]` it's pull-only (read with `crustdata_watch_runs`). Report the watch id.

## Rules

- **Grounded only.** Every claim traces to a Crustdata result, a URL, or the user. Never invent an event, a mutual connection, or a pain. Label inference as inference.
- **Dates on everything.** Older than 60 days = background. A user-supplied fact with no date is labelled "date not given".
- A headcount growth swing beyond ±50% can be a data artifact or an acquisition: call it "unconfirmed" unless news or the longer series (`six_months`, `two_years`) backs it.
- **Self-reported vs verified.** Form data is self-reported until Crustdata confirms it.
- **Read-only** on CRM, recorder, email, calendar. Never write, log, send, or schedule.
- Drafted text (openers, questions): no em dashes, no "delve" / "leverage" / "streamline", no filler.
- Default to chat. Render a page only if the user asks. Rendered output:
  - Crustdata lockup in header or footer: small uppercase "Powered by" + the wordmark from `assets/` (`crustdata-logo-light.png` on light backgrounds, `crustdata-logo-dark.png` on dark), ~17px tall, linking to crustdata.com.
  - Accent `#5547E2` (`#8387FF` on dark). Geist if embeddable, else the system stack. Lucide icons as inline SVG with `currentColor`; no emojis (verdicts become coloured pills).
  - Company logo (`basic_info.logo_permalink`, free from identify) and photo (`basic_profile.profile_picture_permalink`): download and base64-inline as `data:image/jpeg;base64,...` (remote image URLs render blank). Same for the wordmark. Monogram fallback.
  - Never clip, ellipsis or silently drop content: wrap, grow, add a scroll container. State any cap ("showing 50 of 214"). Look at the rendered output before handing it over.
- Hand off: full account plan → **account-research**; lookalikes → **sales-prospecting**; no ICP → **icp-builder**; who we know there → **warm-path-workspace**; write the touch → **sales-outreach**.

## Tool dependencies

- **Crustdata MCP server** (`https://mcp.crustdata.com/mcp`): `crustdata_company_identify_v2`, `crustdata_company_search_db_v2`, `crustdata_company_enrich_v2`, `crustdata_people_enrich_v2`, `crustdata_job_search`, `crustdata_social_post_search`, `crustdata_web_search_v2`, `crustdata_autocomplete_company_v2`, `crustdata_autocomplete_person_v2`, `crustdata_credit_costs`, `crustdata_credits_check`, `crustdata_account_endpoints_v2`, `crustdata_watch_create` (opt-in). Contact enrichment (`crustdata_people_contact_enrich` / `crustdata_batch_person_contact_enrich`, opt-in) isn't on every plan and is checked before offering.
- **Optional connectors**: CRM, call recorder, calendar, email (read-only).
