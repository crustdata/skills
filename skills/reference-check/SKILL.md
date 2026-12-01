---
name: reference-check
display-name: Reference Check
category: recruiting
icon: user-check
summary: "Who actually worked with a candidate: colleagues who overlapped, ranked by months together and seniority."
sample-prompts:
  - "Who worked longest with Ivan Zhao at Notion? Managers and peers first, max 10 credits."
  - "Who worked with Patrick Collison at his past companies? Count them before you spend anything."
  - "Backchannel reference check for linkedin.com/in/ivanhzhao, top 50 colleagues per company."
description: >
  Reference check and backchannel references for a candidate: one person in (LinkedIn profile URL or
  "Name @ Company"), everyone who worked at the same company at the same time out, meaning managers, peers and
  reports with overlapping tenure, ranked by months together and seniority, with former colleague names, their
  title then, the overlap dates and a timeline image of the candidate's career with faces and company logos.
  Counts overlapping colleagues per company first, shows the credit estimate, asks for a budget, and stops hard
  at maxCredits. Use for "find references", "reference check", "backchannel", "who worked with", "former
  colleagues of", "who managed this candidate", "peers of a candidate", "verify a candidate's work history".
---

# Reference Check

Input: one candidate, as a profile URL or `Name @ Company`. Output: a PNG, the ranked list, and one line on what
it cost.

## Tool dependencies

The Crustdata MCP at `https://mcp.crustdata.com/mcp` (tools mode). Tools: `crustdata_people_contact_enrich` (with
no contact fields it only resolves a URL and bills no contact type), `crustdata_people_enrich_v2` (the fallback,
billed per profile), `crustdata_people_search_db_v2`, and `crustdata_credit_costs` and `crustdata_credits_check`
(free, no params) for the rates and the balance. Every call puts its arguments inside `params`; searches also pass
`format: "json"` and `truncate: false`. Each answer carries `credits.spent_this_call` (or a `_credits: spent X
this call` footer): add them up as `spent`. Search rows come back in `profiles`, with `total_count` and
`next_cursor` beside them. Python 3 and Chrome, Chromium or Playwright for `scripts/render.py`; without a browser
the chart comes out as a self-contained HTML file.

- Pass `user_query` (the user's request, verbatim) on every call that accepts it.
- At the start of each run, call `crustdata_credit_costs` once for this account's rates. Never quote prices from
  memory. People search bills a rate per result plus the premium groups it filters on or returns (`experience`
  and `professional_network` here), each billed once for filtering and again for returning. `perPerson` is that
  per-result rate plus those premium groups.
- 403 naming a gated field: drop only that field, re-run the call once, carry on, tell the user which field was
  unavailable, and don't ask for it again this session. 403 on the endpoint itself: skip that step and say so.
  402: out of credits, stop the run, rank what was pulled and say what it spent. 429: wait and retry once. 5xx:
  retry once, then report the gap.

In the filters below, `GATES` is `{field: "assessment.authenticity.tier", type: "=<", value: 1}` and
`{field: "professional_network.connections", type: "=>", value: 100}`. `E.` is `experience.employment_details.`
and `C.` is `experience.employment_details.current.`.

## 1 · Find the candidate, then count

1. **The candidate.**
   - A profile URL (free): `crustdata_people_contact_enrich` with `professional_network_profile_urls: [url]` and
     `fields: ["crustdata_person_id"]`. The id is `results[0].crustdata_person_id`. On a 403 (no contact data on
     the plan), use `crustdata_people_enrich_v2` with the same URL and `fields: ["basic_profile.name"]` (its
     per-profile rate);
     the id is `[0].matches[0].person_data.crustdata_person_id`. Say so in `resolved_via`. If that 403s too, ask
     for "Name @ Company".
   - `Name @ Company`: `crustdata_people_search_db_v2` with an `and` of `basic_profile.name = <name>`,
     `C.company_name (.) <company>` and `GATES`, `fields: ["crustdata_person_id"]`, `limit: 2`. Two hits and no
     company: ask for the URL or the company. None: say no profile was found.
2. **The history (one row billed).** `crustdata_people_search_db_v2` with `filters: {field: "crustdata_person_id",
   type: "=", value: <id>}`, `limit: 1` and these fields:

   ```json
   ["basic_profile.name", "basic_profile.current_title", "basic_profile.profile_picture_permalink",
    "social_handles.professional_network_identifier.profile_url",
    "experience.employment_details.current.name", "experience.employment_details.current.title",
    "experience.employment_details.current.start_date", "experience.employment_details.current.crustdata_company_id",
    "experience.employment_details.current.company_profile_picture_permalink",
    "experience.employment_details.current.function_category",
    "experience.employment_details.current.seniority_level",
    "experience.employment_details.past.name", "experience.employment_details.past.title",
    "experience.employment_details.past.start_date", "experience.employment_details.past.end_date",
    "experience.employment_details.past.crustdata_company_id",
    "experience.employment_details.past.company_profile_picture_permalink",
    "experience.employment_details.past.function_category", "experience.employment_details.past.seniority_level"]
   ```

   Build the **tenures** by company id; use a normalised name only when ids are missing and unambiguous. Never
   combine different ids. Skip rows with no start date or whose title says intern, internship, student, trainee,
   apprentice, working student, summer, advisor, adviser, board member, investor, mentor, volunteer or angel.
   Per employer, merge only overlapping or touching dates into `intervals: [{start, end}]` (open ends are null,
   measured through today). Drop intervals ended before `minYear` (default 2010), then employers with none.
   `key` is the string company id, else the name; `cid` is the id or 0. Keep the first logo, remaining date bounds,
   current if any interval is open, and the latest title. `fn` is the most common
   `function_category` on their rows there, else the most common across all their rows (a CRO row often has
   none), else empty. Newest first.
3. **Count per company (one row billed each).** For each tenure, `crustdata_people_search_db_v2` with `filters:
   OVERLAP`, `exclude_profiles: [candidate url]`, `limit: 1`, `fields: ["crustdata_person_id"]`. `total_count` is
   the count. `OVERLAP` is an `and` of `GATES` and an `or` of two groups (someone there at the same time: a row
   there that overlaps an interval, or a current job there that started before it ended). Repeat both groups
   per candidate interval inside the `or`, using that interval's start and end:
   - `E.company_id = <cid>`, `E.start_date =< <end>`, `E.end_date => <start>`, and `WHO` on `E.`
   - `C.company_id = <cid>`, `C.start_date =< <end>`, and `WHO` on `C.`

   `WHO` is an `or` of `function_category = <fn>` and `seniority_level in ["CXO", "Vice President", "Director",
   "Owner / Partner"]`: the same function at any level, plus anyone Director and up, because for a senior hire
   those are the peers and managers. With no `fn`, only the seniority leaf. With no company id, match
   `company_name =` the company instead. Dates are `YYYY-MM-DD`; `<end>` is today for a current job.

Then ask, in one short message, unless the prompt already gave a budget:

> The candidate overlapped with 2,268 people across Notion (640), GitHub (1,212) and ServiceSource (416).
> Pulling the top 100 per company is 300 × `perPerson` = about <estimate> credits. How many per company, and
> what is the most you want to spend?

The estimate is the sum of min(count, `perCompany`) × `perPerson`. Default to `perCompany: 100` and `maxCredits:
10`. If the estimate is over half the balance (`account.credits` from `crustdata_credits_check`), say so.

## 2 · Fetch

Per tenure, newest first: the same `OVERLAP` and `exclude_profiles`, `sorts: [{field:
"experience.employment_details.years_at_company_raw", order: "desc"}]` (longest tenure first), `limit:` the
smallest of 50, `perCompany` minus pulled and count minus pulled, passing `next_cursor` back as `cursor`, with
these fields:

```json
["crustdata_person_id", "basic_profile.name", "basic_profile.profile_picture_permalink",
 "basic_profile.current_title", "social_handles.professional_network_identifier.profile_url",
 "experience.employment_details.current.name", "experience.employment_details.current.title",
 "experience.employment_details.current.start_date", "experience.employment_details.current.crustdata_company_id",
 "experience.employment_details.current.function_category",
 "experience.employment_details.past.name", "experience.employment_details.past.title",
 "experience.employment_details.past.start_date", "experience.employment_details.past.end_date",
 "experience.employment_details.past.crustdata_company_id", "experience.employment_details.past.function_category"]
```

Before each page, stop if `spent` + page size × `perPerson` would pass `maxCredits`, and set `complete: false`: say
which companies were cut. A 402 stops the walk with `stopped: "out_of_credits"`; everything pulled so far is still
ranked.

To ask about specific people ("did Kyle Daigle work with her?"), take `check: ["Name", ...]`. Each company gets one
extra call, if it fits the cap: `OVERLAP` plus `basic_profile.name in [names]`, `limit:` the number of names
(`perPerson` per person found). Those people are marked `checked: true`.

Rank each colleague, once per person and company:

- Their rows at that company: same `crustdata_company_id` (or same name when there is no id), with a start date,
  and not junior or side titles as in the tenures.
- **Drop** them if any of those rows says via, ambassador, solutions partner, reseller, consultant, contractor,
  freelance, board, non-executive, advisor, adviser, investor or mentor (partners, resellers and board members are
  not colleagues), or if the overlap is under 3 months.
- Overlap: intersect their actual job intervals with the candidate's intervals, then union the intersections as
  `overlaps: [{start, end}]`. Months = total days ÷ 30.44, rounded; never count gaps or promotions twice.
  `overlap_start` and `overlap_end` are outer bounds only; report and draw the individual intervals.
- Their title then: the highest-ranked role that overlaps one of those intervals.
- **Rank** from the title, not the stored seniority label (that label tags an executive assistant to the CEO as
  CXO and a founder as Owner / Partner). First remove "to the" or "for the" + CEO, CFO, COO, CTO, president or
  founder ("Chief of Staff to the CEO" is not the CEO). Then: an assistant, executive partner, chief of staff or EA
  title without VP, director or head is 2; founder, co-founder, CEO, chief executive or president (not vice
  president) 7; chief or C?O (not deputy, not chief of staff) 6; SVP, EVP, senior or executive vice president
  5.5; VP or vice president 5; senior director or deputy 4.5; director or head of 4; manager, lead or principal
  3; else 2.
- **Relation**: compare with the candidate's own role at the midpoint of the longest overlap interval (the last of their roles there
  that started by then): 0.5 or more higher is `above`, 0.5 or more lower is `below`, else `peer`.
- **Score** = round(months together × (1 + rank / 3) × 1.25 if `function_category` equals the tenure's `fn`,
  else × 1).

Sort by score. `by_company` holds the top 8 per employer key, checked people first. Report disjoint dates separately.
With no references, skip the timeline.

For a shared example, show only people whose title and dates you have confirmed on the open web, and record the
sources in the example's `notes`. Profiles can be stale.

## 3 · Render

Save the result as `result.json` with these keys:

- `candidate`: `{name, title, photo, url}`; `resolved_via`
- `tenures`: `[{key, company, cid, logo, intervals, start, end (null when current), current, fn, title, count, fetched}]`, dates
  `YYYY-MM-DD`
- `complete`, `stopped`, `maxCredits`, `spent`, `references` (people kept), `top` (the first 40),
  `by_company` (`{key: [people]}`, top 8 each), `checked` (`{name: [{company, title_then, overlaps, overlap_start,
  overlap_end, overlap_months, relation}]}`, only when `check` was given), `by_relation: {above, peer, below}`
- each person: `{name, photo, url, now, company, cid, title_then, rank, relation, overlaps, overlap_start, overlap_end,
  overlap_months, same_function, score}` (plus `checked: true` when asked about)

Then:

```bash
python3 scripts/render.py result.json references.png
```

A timeline. A year axis runs across the top. For the two companies with the strongest references, the candidate's
own intervals are tinted bands with the company logo, and under them three colleagues: face, name, title then and
total time together on the left, with a separate accent bar per overlap interval. Long titles wrap,
nothing is cut. Every image is inlined, so the HTML stands alone. In a live run a missing photo falls back to
initials and a missing logo to a lettered tile; never guess a logo by name (two different companies are called
ServiceSource). For an image meant to be shared, add `--faces-only`: it leaves out anyone without a real photo and
any company without a real logo.

Only if you produce this rendered image: it carries the "Data by Crustdata" mark in its footer. Chat answers and
data files stay unbranded, and nothing is rendered just to carry the mark.

## 4 · Report

The image, the top 10 as a table (name, then-title, company, months together, relation, profile URL), then one
line: `276 references across 3 companies; strongest same-function peer: a GitHub VP of sales, 7 years together.
Used N credits.` N is `spent`, the sum of every `credits.spent_this_call`.

## Example

`examples/cro-notion.json` and `examples/cro-notion.png` (every surname cut to an initial): a CRO at Notion,
previously at GitHub (2013 to 2023) and ServiceSource, run with `check` for six public executives. 2,268 overlapping
colleagues counted, 300 pulled, 278 kept. The timeline (rendered with `--faces-only`) shows the six checked people,
each title and overlap confirmed on the open web (sources in `notes`): at GitHub Kyle D. (VP, Strategy, 9 years 5
months), Thomas D. (CEO, 4 years 5 months), Erica B. (COO, 2 years 6 months); at Notion Ivan Z., Akshay K. and
Rama K. (3 years 9 months each). Used 9.3 credits.
