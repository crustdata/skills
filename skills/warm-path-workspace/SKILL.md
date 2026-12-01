---
name: warm-path-workspace
description: Build an interactive Deal Workspace artifact for one or more target accounts - an auto-researched account brief, a buying-group map with deal roles, per-stakeholder dossiers (priorities, talking points, likely objections, a grounded opener) mined from each person's professional profile and social posts, live deal signals, prioritized plays, and a weighted warm-intro chain map that traces every route from your team's LinkedIn connections through real named intermediaries to the decision makers, ranked by how short and strong each route is. Use this whenever someone points at a company or list of companies and wants to know who to sell to and how to get in - especially if they mention or upload LinkedIn Connections.csv exports, or say things like "who do we know at X", "map our warm intros", "who are the decision makers at X", "build a stakeholder map", "find the warmest path into X", "multithread this account", or want account research turned into something shareable with their team. Trigger it even when they only say "research this account" or "help me get a meeting at X" - the warm-path mapping is the whole point.
display-name: Warm-Path Deal Workspace
category: sales-gtm
icon: network
summary: "See who decides at an account, and which teammate can introduce you, in one workspace."
sample-prompts:
  - "Map the buying group at Ramp and the warmest way in"
  - "Who decides at Snowflake, and who in my LinkedIn connections can introduce me?"
  - "Build one deal workspace for Datadog and Confluent from my and my cofounder's LinkedIn exports"
---

# Warm-Path Deal Workspace

Build one self-contained HTML workspace per run: who decides at each account, and which
teammate's connection can get you to them, with every route scored. Tabs per account:
Overview, Stakeholders, Relationship Map, Signals, Plays; an account switcher when there is
more than one.

## Inputs

Ask only for what is missing.

| Input | Required | Default |
|---|---|---|
| Target account(s) | yes | - |
| LinkedIn connection export(s) | no | skip warm paths, say so |
| Seller company + one-line product | no | infer from context |
| Deal stage | no | "Prospecting" |
| Depth | no | 6-8 stakeholders per account |

Exports: a bare `Connections.csv`, an unzipped `Basic_LinkedInDataExport_*` folder, or the
`.zip`. With `Profile.csv` the owner is read from it; don't ask. A bare `Connections.csv` has
no owner: pass `:Name` (the user's name, or "You"). Confirm owner names back to the user. A
pasted CSV: write it to a file in `$WORK`, quoting any field that contains a comma.

## Crustdata MCP rules

Server: `https://mcp.crustdata.com/mcp`. Tools take arguments in one `params` object
(`crustdata_credit_costs` and `crustdata_credits_check` take none). Examples show the
`params` contents.

- Pass `user_query` (the user's request, verbatim, minus any pasted export rows) on every call
  that accepts it.
- Run independent calls in parallel; keep identify → enrich and search → enrich sequential.
- `fields` on `crustdata_company_enrich_v2`, `crustdata_people_enrich_v2` and
  `crustdata_people_search_db_v2` takes dot-paths; list only what you read. On person enrich
  use the leaf paths shown below, never the whole `experience.employment_details.past`.
- Use `format: "json"` on search tools.
- Seniority values: `Owner / Partner`, `CXO`, `Vice President`, `Director`,
  `Experienced Manager`, `Entry Level Manager`, `Strategic`, `Senior`, `Entry Level`,
  `In Training`. Resolve other closed-set values with `crustdata_autocomplete_person_v2` (free).
- People-search filters match if ANY current entry matches; investors and board members appear
  as current. Keep only `current` entries whose `crustdata_company_id` is the target, and read
  the title (`seniority_level` mislabels some roles).
- Zero people-search results: read `remarks`, which names the condition that emptied it.
- Plan-gated fields: `crustdata_account_endpoints_v2` (free) lists access. A 403 naming a
  field: remove only that field, re-run, continue, tell the user what was unavailable, and
  don't retry it this session. Filtering and returning are gated separately.
- A result spilled to a file ends with a `_credits: ...` footer after the JSON: strip it
  before parsing. Credits are `credits.spent_this_call` in JSON responses, else in the footer.
- Errors: 402 → stop and tell the user. 429 → wait, retry once. 5xx → retry once, then record
  the gap and continue.

**Costs.** Call `crustdata_credit_costs` once per run; never quote prices from memory. Run the
free post counts (Phase 3 step 2) early, then estimate the run (per account: 1 enrich, ~15 job
listings, ~10 company posts, ~40 people-search rows, one profile enrich plus up to 10 posts per
stakeholder, one profile enrich per bench member verified, 1-2 web searches) and confirm with
the user if it is above ~25 credits. To fit a user's budget, cut in this order: posts per
stakeholder (down to 3), company posts (down to 5), stakeholders (down to 4). Sum each
response's "spent" (the footer balance lags) and report the total at the end.
- People search bills premium groups per profile, once for filtering and again for returning.
- `limit: 0` counts and aggregations bill nothing; empty results are free.

## Phase 0 - working directory

```bash
WORK="$(mktemp -d -t wpw)"
```

One directory per run, never shared. Then `crustdata_credit_costs`.

## Phase 1 - account brief (per account)

`crustdata_company_identify_v2` (free) with `domains` or `names`. Take the top
`confidence_score` match's `company_data.crustdata_company_id`; if the top two are close, ask.
Then `crustdata_company_enrich_v2`:

```json
{
  "crustdata_company_ids": [631625],
  "fields": [
    "basic_info",
    "headcount.total", "headcount.growth_percent",
    "funding.last_round_type", "funding.last_fundraise_date",
    "funding.total_investment_usd", "funding.investors",
    "revenue.public_markets", "revenue.acquisition_status",
    "locations.headquarters", "news"
  ]
}
```

- 12-month growth is `headcount.growth_percent.yoy`. Round types are slugs (`series_b`,
  `post_ipo_debt`); `secondary_market` is a share sale, not a raise.
- `news` (up to 100 items: `article_title`, `article_url`, `article_publisher_name`,
  `article_publish_date`) feeds `recent_activity`; skip titles that only mention the company in
  passing.
- An acquisition (`revenue.acquisition_status`, news) goes in the brief with the new parent.
  Never add the parent as an alias of the acquired account.
- A headcount swing above ~30% may be staff re-listing under a parent: say so.

**Hiring**, last 90 days (`<D90>` = today minus 90 days, `YYYY-MM-DD`), in parallel with
`crustdata_job_search`:

```json
{
  "filters": {"op": "and", "conditions": [
    {"field": "company.basic_info.crustdata_company_id", "type": "=", "value": 631625},
    {"field": "metadata.date_added", "type": "=>", "value": "<D90>"}
  ]},
  "aggregations": [{"type": "count"}, {"type": "group_by", "field": "job_details.category", "agg": "count", "size": 10}],
  "limit": 0
}
```

and the same filter with `"sorts": [{"field": "metadata.date_added", "order": "desc"}]`,
`"fields": "title,location,date_added,url"`, `"limit": 15` for `notable_roles`.
- Quote the total from `count`; the category breakdown covers only part of it, so call it a
  rough shape.
- Notable roles not this company's (wrong title family, wrong country, a namesake): skip the
  hiring signal and say why.
- Dedupe by title before quoting role counts. Count specific claims with `limit: 0` and `[.]`
  on `job_details.title`.

**Company posts**, `crustdata_social_post_search`:

```json
{
  "filters": {"op": "and", "conditions": [
    {"field": "actor.crustdata_entity_id", "type": "=", "value": 631625},
    {"field": "actor.actor_type", "type": "=", "value": "company"},
    {"field": "date_posted", "type": "=>", "value": "<D90>"}
  ]},
  "fields": ["share_url", "text", "date_posted", "engagement.total_reactions"],
  "format": "json",
  "limit": 10
}
```

Note the newest `date_posted` in `gaps` (the index lags).

Write a 3-4 sentence `brief` (what they do, scale, what is changing, why now), every number
from these payloads, cited in `brief_evidence`.

**Logo.** Download `basic_info.logo_permalink` (from identify), base64 it, and write
`account.logo_url` as `data:image/jpeg;base64,...` (a remote `<img src>` renders blank).

## Phase 2 - buying group

Seed with people the user named. Then `crustdata_people_search_db_v2`, with a title word for
the function you sell into (`"Data"`, `"Talent"`, `"Revenue"`):

```json
{
  "filters": {"op": "and", "conditions": [
    {"field": "experience.employment_details.current.company_id", "type": "=", "value": 631625},
    {"field": "experience.employment_details.current.seniority_level", "type": "in", "value": ["CXO", "Vice President", "Director"]},
    {"field": "experience.employment_details.current.title", "type": "[.]", "value": "Data"}
  ]},
  "fields": [
    "crustdata_person_id",
    "basic_profile.name", "basic_profile.headline",
    "basic_profile.profile_picture_permalink", "basic_profile.location.full_location",
    "experience.employment_details.current.title",
    "experience.employment_details.current.crustdata_company_id",
    "experience.employment_details.current.seniority_level",
    "experience.employment_details.current.start_date",
    "social_handles.professional_network_identifier.profile_url"
  ],
  "format": "json",
  "limit": 25
}
```

Then a second pull (`limit: 10`, no seniority condition) on titles for owning the systems you
sell into (`[.]` "Operations", "Systems", "Enablement", "Platform").

Trim to 6-8 people. Assign a provisional `deal_role` and `influence` (1-5). Set `entity` when
someone sits in an acquired sub-brand. When an acquired brand is its own Crustdata company
(identify it), put both ids in the company filter with `in`.

**Aliases.** Run 1-2 `crustdata_web_search_v2` queries (`sources: ["web"]`, e.g.
`"companies acquired by Cisco"`) and write the parent plus every acquired brand to
`$WORK/aliases.json`. For an account that was itself acquired, use its own former names.

```json
{"Cisco": ["cisco", "splunk", "meraki", "thousandeyes", "duo security", "appdynamics"]}
```

- Check every unrecognised company in the export against the account's acquisitions
  (`"acquired by <Account>" <Company>`).
- Multi-word aliases match as phrases, single words as whole tokens. Watch for collisions
  ("Observe.AI" is not "Observe, Inc.").
- Web-search URLs are often `google.com/goto` redirects: use them for names, not citations.

## Phase 3 - stakeholder deep dives

1. One `crustdata_people_enrich_v2` call for up to 25 stakeholder URLs (bench URLs can share
   it), with the profile fields in `references/stakeholder-agent.md`.
2. Post counts, free, in parallel: `crustdata_social_post_search` per person with
   `actor.crustdata_entity_id` = their `crustdata_person_id`, `actor.actor_type: "person"`,
   `date_posted => <D365>`, `limit: 0`. Pull posts only where the count is above 0, up to the
   per-person cap (default 10), same filters plus
   `fields: ["share_url", "text", "date_posted", "post_type", "engagement.total_reactions"]`,
   `format: "json"`. Pull per person, not one `in` pull for everyone.
3. Write each stakeholder object with the grounding rules in `references/stakeholder-agent.md`.
   With dozens of posts per person, give each person to a sub-agent with that prompt, all in
   one message.

Assemble into `$WORK/<slug>/dossier.json` per `references/dossier-schema.md`. A person you
could not research stays as a stub with a `gaps` note.

## Phase 4 - connections and bench verification

```bash
python3 scripts/parse_connections.py --out "$WORK/connections.json" \
  --input "/path/Connections.csv" \
  --input "/path/Basic_LinkedInDataExport_2026.zip"     # append ':Name' to override the owner
```

Report per-owner totals. The **bench** is the connections whose `company` matches an alias.
Verify it with one `crustdata_people_enrich_v2` call per 25 bench URLs:

```json
{
  "professional_network_profile_urls": ["https://www.linkedin.com/in/..."],
  "fields": [
    "basic_profile.name", "basic_profile.headline",
    "experience.employment_details.current.name",
    "experience.employment_details.current.title",
    "experience.employment_details.current.crustdata_company_id",
    "experience.employment_details.current.start_date",
    "experience.employment_details.past.name",
    "experience.employment_details.past.title",
    "experience.employment_details.past.crustdata_company_id",
    "experience.employment_details.past.start_date",
    "experience.employment_details.past.end_date"
  ]
}
```

- Current employer no longer matches an alias: drop the row from `connections.json` and list
  them in `gaps` ("left Snowflake for Cisco, 2025").
- Still there: overwrite the row's `title` with the verified current title.
- Unmatched URL (`matches: []`): keep the row, mark it unverified in `gaps`.
- More than 25 bench members: verify the 25 most senior, say how many went unverified, and ask
  before verifying more.

Write the same response to `$WORK/careers.json`, keyed by connection URL, one entry per current
and past role (ISO dates as returned; `end: null` = present). Stakeholders' `career[]` uses the
same shape:

```json
{"https://www.linkedin.com/in/someone": [{"company": "Red Hat", "crustdata_company_id": 12345, "start": "2021-03-01", "end": "2023-08-01"}]}
```

State two blind spots in `gaps`: connections with a **blank company** match nothing, and
**ex-employees** are invisible (the export carries current employer only).

## Phase 5 - route resolution

Read `references/chain-scoring.md`. The builder detects zero-hop and shared-history routes. For
the rest, resolve one named leader per (account, function present in the bench) with the
Phase 2 search (`limit: 5`, a function word in the title), and write
`$WORK/intermediaries.json`:

```json
{"Acme": {"Engineering": [{"name": "...", "title": "VP, Platform Engineering",
                           "linkedin_url": "...",
                           "basis": "most senior Engineering leader at Acme (people search, seniority Vice President)"}]}}
```

Always fill `basis` with how you found them; never phrase it as a manager relationship. Never
name a bench member as an intermediary: take the next leader.

## Phase 6 - signals and plays

`signals[]`: hiring surge, stakeholder buying signals, job changes, funding, news; newest
first, each with a severity. Then 3-6 `plays[]`, each naming the connection, the intermediary
and the decision maker, and citing the signal behind it.

## Phase 7 - build and publish

```bash
python3 scripts/build_workspace.py \
  --dossier "Acme=$WORK/acme/dossier.json" \
  --dossier "Globex=$WORK/globex/dossier.json" \
  --connections "$WORK/connections.json" \
  --aliases "$WORK/aliases.json" \
  --intermediaries "$WORK/intermediaries.json" \
  --careers "$WORK/careers.json" \
  --template assets/workspace-template.html \
  --title "Acme + Globex Deal Workspaces" \
  --out "$WORK/workspace.html"
```

Check the printed summary. Publish `$WORK/workspace.html` as an artifact if the client supports
it (Claude Code: load `artifact-design`, then the `Artifact` tool with a stable title);
otherwise hand over the file. Look at the rendered page and fix anything cut off first.

Report: stakeholders mapped, posts analysed, warm chains and how many are strong, zero-hop
routes, signals, plays, credits spent.

## Phase 8 - priced next steps

End with these offers, each priced from `crustdata_credit_costs` (or the watch preview). Run
each only on the user's yes to it.

**Contacts** for the stakeholders (and intermediaries, if asked).
- Check access, free, in parallel: `crustdata_account_endpoints_v2` with
  `path: "/person/contact/enrich"` and with `path: "/batch/person/contact/enrich"`. Neither
  `status: "enabled"`: don't offer; tell the user contact enrichment isn't on their plan.
- On yes:
  - Batch enabled: `crustdata_batch_person_contact_enrich` with
    `professional_network_profile_urls`, `fields: ["business_email"]`. A `batch_id` without
    results: fetch with `crustdata_get_batch` (never resubmit).
  - Only sync enabled: `crustdata_people_contact_enrich` with
    `professional_network_profile_urls`, `fields: ["contact.business_emails"]`.
  - Both take `verified: true` for deliverable-only addresses. A 403: skip and tell the user.
- Billed per matched person. Write the emails to each stakeholder's `email` as returned, with
  status, and rebuild (Phase 7, same file path).

**Watches**, `crustdata_watch_create` with `preview: true` first (free; shows
`credits.per_notification`), then create on yes:
- Account changes: `mode: "entity"`, `entity_type: "company"`,
  `entities: {"crustdata_company_ids": [<id>]}`, `track: {"op": "or", "conditions":
  [{"field": "news", "type": "added"}, {"field": "headcount.total", "type": "changed"},
  {"field": "funding.last_fundraise_date", "type": "changed"}]}`.
- Route changes (a stakeholder or bench member changes jobs): `mode: "entity"`,
  `entity_type: "person"`, `entities: {"professional_network_profile_urls": [...]}`,
  `track: {"op": "or", "conditions": [{"field": "experience.employment_details.current",
  "type": "added"}, {"field": "basic_profile.current_title", "type": "changed"}]}`.
- Both: `config: {"trigger": {"type": "interval", "every_hours": 24}}`; billed per
  notification, first run and no-change runs free. Ask where to deliver:
  `notifications: [{"type": "email", "to": [...]}]` or
  `[{"type": "slack", "webhook_url": "https://hooks.slack.com/..."}]`; `[]` is pull-only (read
  with `crustdata_watch_runs`). Report the watch id.

## Phase 9 - iterate

New export, re-run stakeholder, changed deal role, wider buying group: edit the inputs and
re-run Phase 7 to the same file path.

## Rules

- Never fabricate. Every claim carries evidence citing its payload; unevidenced claims go in
  `gaps`.
- No strong chains: say so and call the account warm-assisted outbound.
- Verify a company or person match is the right entity before it reaches the bench; drop
  procurement "strategic sourcing" roles when looking for talent sourcing.
- Openers and talking points: no em dashes or en dashes, no legal-entity suffixes.
- Never clip, ellipsis or silently drop content: wrap, grow the card, drop to one column, or add
  a scroll container. State any cap in the UI ("showing the 18 strongest of 34 routes").
- Branding on rendered artifacts (keep the template's when editing it):
  - Wordmark: `assets/crustdata-logo-light.png` (light backgrounds) and
    `assets/crustdata-logo-dark.png` (dark), base64-inlined at ~17px behind a small uppercase
    "Powered by", linking to crustdata.com. Never hotlink.
  - Accent `#5547E2` (`#8387FF` on dark). Geist via data-URI `@font-face`, system stack
    fallback. Lucide icons as inline SVG with `currentColor` (the template's `licon()`). No
    emojis in artifact UI.
  - Any other rendered page copies the lockup, font, accent and `licon()` from
    `assets/workspace-template.html`. Chat output and data files stay unbranded; render nothing
    just to carry the mark.
- Never run a contact lookup or create a watch without the user's yes to that offer.

## Tool dependencies

- **Crustdata MCP** (`https://mcp.crustdata.com/mcp`): `crustdata_credit_costs`,
  `crustdata_company_identify_v2`, `crustdata_company_enrich_v2`, `crustdata_job_search`,
  `crustdata_social_post_search`, `crustdata_people_search_db_v2`,
  `crustdata_autocomplete_person_v2`, `crustdata_people_enrich_v2`, `crustdata_web_search_v2`;
  for next steps `crustdata_account_endpoints_v2`, `crustdata_people_contact_enrich` /
  `crustdata_batch_person_contact_enrich`, `crustdata_get_batch`, `crustdata_watch_create`.
- **Python 3**: `scripts/parse_connections.py` (exports → connections.json),
  `scripts/build_workspace.py` (matching, route scoring, HTML), `scripts/test_build_workspace.py`.
- **Artifact publishing** where the client supports it.
