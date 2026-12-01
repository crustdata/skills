---
name: warm-intros
display-name: Warm Intros
category: sales-gtm
icon: handshake
summary: "Match every leader at a target account to the teammate who really worked with them, and draft the intro ask."
sample-prompts:
  - "Get us a warm intro to Airbnb's leadership. Our team is everyone at atlassian.com."
  - "Which of my teammates worked with Ramp's leadership, and for how long? Team: these 8 profile URLs."
  - "Find the strongest warm path into Databricks' VPs from our company (acme.com) and draft the intro asks. Max 10 credits."
description: >
  Warm intro finder and warm path mapper for sales, founders and account executives. Takes your team (your company
  domain, or a list of teammate profile URLs) and one target account, pulls the account's directors, VPs, heads and
  C-level who share a past employer or school with anyone on your team, and keeps only real ties: the same company
  at the same time with overlapping dates (months together), co-founders, the same board, the same fund, or the same
  school in the same years. Investor, advisor and mentor roles never count on their own. Ranks every path by
  strength (longer overlap, smaller shared company, more recent, more senior leader), picks the best path per
  leader, and drafts the intro ask to your teammate ("Hey James, you and Kalinda were both at LinkedIn for years, would
  you intro me?"). Draws a network graph: teammates left, leaders right, one curved line per path labelled with the
  shared company and the months together. Work emails for the leaders are an opt-in step. Counts first, asks for a
  budget, stops hard at maxCredits. Use for "warm intro", "warm path", "who knows someone at", "mutual connection",
  "referral into an account", "account mapping", "relationship intelligence", "intro request", "who on my team
  worked with".
---

# Warm Intros

Input: your team (company domain or profile URLs) and one target account (domain).
Output: the best path into each leader, a drafted intro ask per path, and a PNG network graph of the top paths.

## Tool dependencies

Crustdata MCP at `https://mcp.crustdata.com/mcp` (tools mode): `crustdata_credit_costs`,
`crustdata_company_identify_v2`, `crustdata_people_search_db_v2`, `crustdata_people_enrich_v2` (for a pasted team),
and for the opt-in contact step `crustdata_account_endpoints_v2`, `crustdata_batch_person_contact_enrich`,
`crustdata_get_batch` and `crustdata_people_contact_enrich`. Every call puts its arguments inside `params` and
passes `format: "json"` where the tool takes it; people calls also pass `truncate: false`. `crustdata_credit_costs`
and `crustdata_credits_check` take no params.

- Pass `user_query` (the user's request, verbatim) on every call that accepts it.
- At the start of each run, call `crustdata_credit_costs` once (free) for this account's rates; never quote prices
  from memory. Estimates below are "rate × rows (+ premium groups)": the tool's per-result rate times the rows, plus
  any premium group the call filters on or returns, as the rate card prices them.
- `spent` is the sum of `credits.spent_this_call` from each response (or the `_credits: spent X this call` footer).
  Never a formula. Counts with `limit: 0`, aggregations and empty results are free.

Chrome, Chromium or Playwright for the PNG; without one the graph comes out as a
self-contained HTML file.

Shared values:

- `FIELDS` for people: `["basic_profile.name", "basic_profile.current_title",
  "basic_profile.profile_picture_permalink", "social_handles.professional_network_identifier.profile_url",
  "experience.employment_details.current", "experience.employment_details.past", "education.schools",
  "professional_network.connections"]`.
- `ED.` stands for `experience.employment_details.`. A filter leaf is `{field, type, value}`; a branch is
  `{op: "and" | "or", conditions: [...]}`.
- `maxCredits` defaults to 10, `leaderLimit` to 100.
- Before every paid call, require `spent` + its worst-case cost ≤ `maxCredits`; otherwise stop and report partial coverage.

## 1 · Count, then ask (credit guard)

1. **Companies** (free): `crustdata_company_identify_v2` with `{domains: [account, team domain]}` (the team domain
   only when the team is a domain). Per domain, take the match whose `company_data.basic_info.primary_domain` is
   the input, else the first (Atlassian's primary domain is trello.com). Keep `crustdata_company_id`, name and
   `logo_permalink` as `account` (`{id, name, domain, logo}`) and `team` (`{id, name, logo}`). No account match:
   say so and stop.
2. **Team.**
   - From a domain: `crustdata_people_search_db_v2` with `filters` an `and` of `ED.current.company_id` `=` team id,
     `assessment.authenticity.tier` `=<` 1 and, if `teamSeniority` is set (`["CXO"]` keeps only your leadership),
     `ED.current.seniority_level` `in` teamSeniority; `fields: FIELDS`. Price up to 200 teammates at the search
     rate plus premium groups and ask before pulling, unless the prompt gave a budget. Set `limit` to
     min(200, floor((maxCredits − spent) / per-teammate cost)); at 0, stop. If `total_count` exceeds the rows
     returned, set `complete: false` and say paths cover only that team sample.
   - From profile URLs: free to count (the estimate is the `crustdata_people_enrich_v2` rate × profiles); ask before
     pulling. Then
     `crustdata_people_enrich_v2` with `{professional_network_profile_urls: <up to 25>, fields: FIELDS}`, one call
     at a time, never more profiles than the cap allows. The person is `matches[0].person_data`; each match bills
     the enrich rate.
   - A team over 200 people: suggest the 25 to 50 people most likely to make intros (founders, sales, execs) as URLs.
3. **Stints and schools.** For every person (teammates now, leaders later), a stint is an `ED.current` or
   `ED.past` entry with a `start_date`, a `crustdata_company_id` above 0 that is not the account's or the team's,
   and a company name that is not `-`, null, self-employed, freelance, stealth, confidential, private,
   independent, multiple companies, career break, sabbatical or me, and does not contain universit, college,
   school, institute of tech, academy, club, council, society, hackathon, ncaa or athletics. Drop titles holding
   intern, internship, student, trainee, volunteer, member, ambassador, fellow, teaching assistant, research
   assistant or apprentice as a word. A stint runs from `start_date` to `end_date` (no end means today). A school
   (`education.schools[]`) counts only with both `start_year` and `end_year`; it runs from 1 January of the start
   year to 1 January of the end year.
4. **Count leaders.** Collect every company id from the team's stints and every dated school name. Nothing to
   match on: say so and stop. `crustdata_people_search_db_v2` with `{filters, limit: 1, fields:
   ["basic_profile.name"]}`, where `filters` is an `and` of:
   - `ED.current.company_id` `=` account id;
   - leadership: `ED.current.seniority_level` `in` leaderSeniority if given (`["CXO"]` keeps only their C-level),
     else an `or` of `ED.current.seniority_level` `in` `["CXO", "Vice President", "Director"]` and
     `ED.current.title` `[.]` `"Head"`;
   - an `or` of `ED.company_id` `in` the company ids (first 500) and `education.schools.school` `in` the schools
     (first 200); just the first leaf when there are no schools;
   - `assessment.authenticity.tier` `=<` 1 and `professional_network.connections` `=>` 100.

   `total_count` is `leaders_with_a_shared_past`. Estimate: `spent` + people-search rate × min(total, leaderLimit)
   (+ the `experience`, `education` and `professional_network` groups, filter and response each).

Then ask in one message, for example: "299 Airbnb leaders share a past employer with your 45 teammates. Checking all
of them costs about N credits (rate × 299). Go ahead, and what is your cap?" Skip the question if the prompt gave a budget.

## 2 · Pull and match

**Pull leaders.** The same `filters` with `fields: FIELDS`. Page size is the smaller of 100, what is left of
`min(leaderLimit, total)`, and what is left of `maxCredits` divided by the per-leader cost (rate plus priced
premium groups); stop at 0 or when there is no
`next_cursor`. Pass `cursor: next_cursor`. The leader's title is the title of their `ED.current` entry at the
account, else `basic_profile.current_title`.

What counts as a tie (dates must overlap by 3 months or more):

- **Worked together**: both employed at the same company at the same time.
- **Co-founded**: both hold a founder title at the same company.
- **Same board** or **same fund**: both sat on that board, or both were investors there.
- **Same school, same years**: the same school name and 6 or more months of overlap.

Two stints at the same company id overlap from the later start to the earlier end; months are days ÷ 30.44,
rounded. Tie type (`kind`): both titles hold founder is `cofounded`; both hold board is `board`; both hold investor,
angel, general partner, venture partner or limited partner is `investor`; if only one side holds investor, advisor,
adviser, mentor, board, angel, limited partner, venture partner, scout or lp, there is no tie (an angel cheque does
not mean you know the VP); else `worked`.

Strength `score` = months together (capped at 60) × company size (≤50 people ×3, ≤200 ×2.2, ≤1,000 ×1.6,
≤10,000 ×1, ≤50,000 ×0.6, larger ×0.35, unknown ×1; size is `company_headcount_latest`) ÷ (1 + years since the
overlap ended / 5) × tie type (cofounded ×3, worked ×1, board or investor ×0.6) × leader seniority. School `score`
= months (capped at 48) × 0.8 ÷ (1 + years since / 5) × leader seniority. Leader seniority reads the title before
the first comma, " - " or " | ", with brackets removed ("Design Lead (Office of the CFO)" is not a CFO): chief, a
C-level acronym, founder or president ×1.5; SVP, EVP, VP, vice president or head ×1.3; else ×1. Round to one
decimal.

A leader with no tie has no path. If no leader has one, say so: the shared employers were too large or the
overlaps too short, and suggest more leaders (`leaderLimit`) or more teammates.

Each leader keeps the best path as `best`; `alternates` lists the next two (`{mate, via, months}`) and
`other_paths` counts the rest. Sort paths by `best.score`, highest first.

A path (`best`) carries `mate`, `mate_title`, `mate_face`, `mate_url`, `via` (company or school name), `via_id`,
`via_logo` (the leader's stint logo, else the teammate's), `via_headcount`, `kind`, `months`, `from` (`YYYY-MM`, the
year for a school), `to` (`now` if the overlap ended in the last 45 days, else `YYYY-MM`; the year for a school),
`mate_role`, `leader_role_then` and `score`.

**The ask**, one per path, with first names and the company without a trailing Technologies, Technology, Inc,
LLC, Ltd, Corporation or Group: "Hey <teammate>, you worked with <leader> at <company> for <duration>. I'd love to
talk to <leader> about <pitch>. Would you be up for a quick intro? Happy to send a blurb you can forward." The
duration is "N years" when months is 24 or more and a multiple of 12, else "N months". Other kinds replace the
first clause: "you co-founded <company> with <leader>", "you sat on the <company> board with <leader>", "you both
backed <company>", "you overlapped at <school> (<from> to <to>)". Without a `pitch`, use "what we're building for
<account name>".

## Errors

- 403 that names a gated field: drop only that field, re-run the call once, carry on, tell the user which field was
  unavailable, and don't retry it this session.
- 403 on the endpoint itself (`not_on_plan`): skip that step, say so in one line (ask your Crustdata contact to
  enable it), and carry on with what is left.
- 402 (`out_of_credits`): stop, deliver what came back, say why in one line and give `spent`.
- 429: wait, then retry once. 5xx: retry once, then report the gap and continue.

When a step is skipped or the run stops, deliver what came back. Set `stopped` to `{step, reason, status, message}`
and `notice` to the one-line reason. A plan without contact data only skips the contact step; the paths still
arrive.

## 3 · Render

Save the result as JSON with these keys:

- `account`: `{id, name, domain, logo}`; `team`: `{id, name, logo}` (null for a pasted team)
- `team_size`, `leaders_with_a_shared_past`, `fetched`, `complete` (both team and leader pulls complete), `leaders_with_a_path`,
  `teammates_with_a_path`, `spent`, `stopped` (null if none), `notice` (null if none)
- `shown`: leader names, at most 5, best paths first, each teammate once
- `paths`: a list, each `{leader, leader_title, leader_face, leader_url, best, other_paths, alternates, ask}` with
  `best` as in step 2

Then:

```bash
python3 scripts/render.py result.json warm-intros.png [--public] [--pick "Leader A,Leader B"]
```

Teammates left, leaders right with photos, one curved line per path with the shared company's logo, name and
"6 months · 2024". A path may carry `span_label`, the overlap as the sources date it, which replaces the computed
months; `mate_public: true` keeps a teammate's full name under `--public`. At most 5 paths and each teammate once
(the best path for each). `--pick` features the leaders the user cares about. `--public` shows private people as
first name and surname initial. Images are inlined. An empty `paths` renders fine.

Before sharing the image outside the team, check each shown path on the open web: both people's tenure at the
shared company must be dated in a published source (press, company announcement, Wikipedia). Drop any path you
cannot date on both sides, and keep the source URLs with the result. Profiles can be stale.

## 4 · Report

The image, then a table: leader, title, teammate, shared company, months together, dates. Then the drafted ask for
each path, ready to paste into Slack. End with `Used N credits.`, N being `spent`.

## 5 · Contacts (opt-in)

Only after the user says yes to the leaders they picked.

1. Access first, free: `crustdata_account_endpoints_v2` with `path: "/batch/person/contact/enrich"` and with
   `path: "/person/contact/enrich"`, in parallel. If neither returns `status: "enabled"`, skip contacts and tell the
   user contact enrichment isn't on their plan.
2. Price it from `crustdata_credit_costs`: the business-email rate per matched person (unmatched people are free;
   `verified: true` adds 0.5); phones and personal emails have their own per-type rates. Ask, for example: "Find work emails for these 4 leaders? Up to <rate> × N credits,
   charged only for people matched." Send only as many URLs as `maxCredits` covers at that rate.
3. Batch first: `crustdata_batch_person_contact_enrich` with `professional_network_profile_urls`, `fields:
   ["business_email"]` and `user_query`. If it returns a `batch_id` without results, fetch them with
   `crustdata_get_batch` (free); never resubmit, because that bills again. The batch call reports its spend as an estimate (often 0) and bills when the job finishes, so count it as matched people × the contact rate from `crustdata_credit_costs`. If batch isn't enabled or returns a 403,
   fall back to `crustdata_people_contact_enrich` with `fields: ["contact.business_emails"]` (up to 100 URLs a call).
4. Show each email as returned, with its status. Never drop an email because its domain differs from the company's;
   add a note if it does.

Phones only when asked: then add `personal_contact_info.phone_numbers` to the batch `fields`, or
`contact.phone_numbers` on the sync tool. Name the contact fields one by one, never the whole contact group. Then
offer to draft the outreach for the leaders whose intro did not come through. Never send anything yourself.

## Example

`examples/airbnb-warm-intros.json` and `.png`, run 27 Nov 2026: Atlassian's C-level (`teamSeniority: ["CXO"]`) into
Airbnb's C-level (`leaderSeniority: ["CXO"]`). The script found 8 paths; the image keeps the two where both people's
tenure is dated in published sources: Charlie Sutton to Rebecca Van Dyck (both at Meta until 2022) and James Chuong
to Kalinda Raina (both at LinkedIn 2017 to 2023). The JSON lists every source URL. Cost 2.68 credits.
