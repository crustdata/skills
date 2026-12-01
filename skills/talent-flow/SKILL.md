---
name: talent-flow
display-name: Talent Flow
category: recruiting
icon: git-compare-arrows
summary: "Who a company hired and lost in six months, where they came from and where they went, as a chart."
sample-prompts:
  - "Show me Notion's talent flow"
  - "Where does Zalando hire engineers from, and who do they lose people to?"
  - "Talent flow for stripe.com, last six months"
description: >
  One company in, a talent-flow chart out: everyone who joined or left in the last six full months, the companies
  they came from and went to, with interns, internal moves and fake profiles removed. Use when someone asks where a
  company hires from, who it loses people to, its talent flow, or which companies to source from.
---

# Talent Flow

Input: one company domain. Output: a PNG chart, the numbers behind it, and two short lines of findings.

## Tool dependencies

The Crustdata MCP at `https://mcp.crustdata.com/mcp` (tools mode). Tools: `crustdata_company_identify_v2`
and `crustdata_people_search_db_v2`. Every call puts its arguments inside `params`; people searches also pass
`format: "json"` and `truncate: false`. Each search answer carries `credits.spent_this_call`: add them up as
`spent`. People rows come back in `profiles`, with `total_count` and `next_cursor` beside them. Python 3 and a
local Chrome, Chromium or Playwright for `scripts/render.py`.

- Pass `user_query` (the user's request, verbatim) on every call that accepts it.
- At the start of each run, call `crustdata_credit_costs` once (free, takes no params) for this account's rates.
  Never quote prices from memory. People search bills a rate per result plus the premium groups it filters on or
  returns (here `experience` and `professional_network` in the filters, `experience` in the fields), each billed
  once for filtering and again for returning. `perPerson` is that per-result rate plus those premium groups.
- 403 naming a gated field: drop only that field, re-run the call once, carry on, tell the user which field was
  unavailable, and don't ask for it again this session. 403 on the endpoint itself: it isn't on the account, stop.
  402: out of credits, stop. 429: wait and retry once. 5xx: retry once, then report the gap.

## 1 · Company, count, then ask

The window is the last **six full months**: `to` is the first day of the current month (exclusive), `from` is six
months before it. The running month is always thin and bends the chart.

1. **Company** (billed per matched domain at the rate-card rate): `crustdata_company_identify_v2` with `{domains:
   [domain]}`. Use the company's real domain (`notion.com`, not `notion.so`). Of `[0].matches`, keep the ones whose
   `company_data.basic_info.primary_domain` is exactly the input (lowercase, no `www.`), then take the one with the
   biggest `employee_count_range` (the last number in it). Shared hosts (notion.so, github.io) match hundreds of
   tiny pages, and a regional arm can come back first. Its `company_data.crustdata_company_id` is `CID`; keep
   `basic_info.name` and `basic_info.logo_permalink`. No match: say so and ask for the main website.
2. **Count** (three rows billed): `crustdata_people_search_db_v2` three times with `fields: ["basic_profile.name"],
   limit: 1`. Every filter is an `and` that ends with `{field: "assessment.authenticity.tier", type: "=<", value:
   1}` and `{field: "professional_network.connections", type: "=>", value: 100}`. `E.` is
   `experience.employment_details.`.
   - joiners `JF`: `E.company_id` `=` CID, `E.start_date` `=>` from
   - leavers `LF`: `E.company_id` `=` CID, `E.end_date` `=>` from
   - hidden `HF`: an `{op: "all_of"}` group of `E.current.company_id` `=` CID and `E.current.start_date` `=>` from

   `total_count` of each is `joiners`, `leavers`, `hidden`; the estimate is their sum × `perPerson`.

Tell the user, and wait:

> Notion: about 1,970 profiles to read, 1,970 × `perPerson` = about <estimate> credits. Go ahead, or cap it?

- If the prompt already gave a budget, skip the question and use it as `maxCredits` (default 100).
- Over 100 credits, suggest a shorter window (three months) or a cap.

## 2 · Pull

Walk each of the three filters with `limit: 50`, at most 76 pages each, passing `next_cursor` back as `cursor`,
and only these fields:

```json
["basic_profile.name", "social_handles.professional_network_identifier.profile_url",
 "experience.employment_details.current.name", "experience.employment_details.current.title",
 "experience.employment_details.current.start_date", "experience.employment_details.current.crustdata_company_id",
 "experience.employment_details.current.company_profile_picture_permalink",
 "experience.employment_details.current.is_default",
 "experience.employment_details.current.company_headcount_latest",
 "experience.employment_details.past.name", "experience.employment_details.past.title",
 "experience.employment_details.past.start_date", "experience.employment_details.past.end_date",
 "experience.employment_details.past.crustdata_company_id",
 "experience.employment_details.past.company_profile_picture_permalink"]
```

Before each page, check that `spent` + 50 × `perPerson` stays within `maxCredits`; if not, stop. `complete` is true
only when every walk read all `total_count` rows; if false, say the chart is partial. Also make one count of the
people there now (`E.current.company_id` `=` CID plus the two gates, `limit: 1`) as `workforce`.

Apply these rules to the rows. Dates are compared on the date part only (first 10 characters), so a start on
exactly `from` never slips out. Word lists:

- **Junior**: intern, internship, student, trainee, apprentice, co-op, fellow, extern, working student, summer.
- **Side role**: advisor, adviser, board member, board of, investor, mentor, angel, volunteer, lecturer, adjunct,
  reservist, reserve, or a title ending in "member".
- **Home advisory** (a title at the company itself, whole title): advisor, adviser, senior or special advisor,
  board member, "... council member", "... advisory board ...". "Strategic Advisor / Manager" is a job.
- **Junk employer**: `-`, self-employed, freelance, stealth, confidential, private, multiple, n/a, independent,
  career break, sabbatical.
- **School**: universit, college, school of, institute of technology, academy.
- A row is **ok** when it has a name, its title is neither side role nor junior, and its name is not junk.

**Joiners** (from `JF`). Take every entry at CID (current and past) with a start date. The first start there:
- before `from`: internal or returning, skip. On or after `to`: skip.
- The first role there has a junior title: skip. A home advisory title: skip.
- Otherwise it is a join. The feeder is the other employer (not CID) that started before the join and is ok,
  with the latest end date (an entry with no end date counts as ending on the join date). No feeder, or the gap
  from its end to the join is over 183 days: "no recent employer", not drawn. A feeder whose name is a school:
  "from academia", not drawn. Else count the feeder.

**Leavers** (from `LF`). Still at CID in a current entry: internal move, skip. Take the past entry at CID with the
latest end. It ended before `from` or on or after `to`: skip. Junior or home advisory title: skip. Otherwise it is
a leave. The destination is among the current entries that started no more than 120 days before that exit and are
ok: the `is_default: true` one, else the latest start. None: "no next role", not drawn.

**Hidden leavers** (from `HF`). The latest current entry at CID must have started before `from` and not be junior.
Then take the newest current entry elsewhere that started inside the window and after that CID start, is ok, has
`company_headcount_latest` of 20 or more, and whose title does not say founder, owner or partner (a founder row
beside a day job is usually a side project). If there is one, count it as a leave with that entry as destination.

Group feeders and destinations by `crustdata_company_id` (else the lowercased name), keep the most common name and
the first `company_profile_picture_permalink`, and take the top 8 by count.

## 3 · Render

Save the result as `result.json` with these keys:

- `company` (name), `cid`, `logo` (the company's `logo_permalink`), `domain`, `window` (`[from, to]`),
  `workforce`, `joined`, `left` (leaves plus hidden leaves), `spent`, `stopped` (`null`, `"out_of_credits"` or
  `"no_access"`), `complete`
- `joiners`: `{raw, after_window, internal_or_returning, interns_fellows, side_roles, joined, joined_and_left,
  no_recent_employer, from_academia}`
- `leavers`: `{raw, after_window, internal_move, interns_fellows, side_roles, left, no_next_role, hidden_leavers}`
- `came_from` and `went_to`: each a list of `{n, name, logo}`, biggest first

Then:

```bash
python3 scripts/render.py result.json talent-flow.png
```

The chart shows the top five companies on each side, ribbons sized by people. Without Chrome, Chromium or
Playwright it writes the same chart as an HTML file next to it, which you can open or attach instead.

When the chart goes into an HTML artifact instead, follow the artifact branding rule: put the "Powered by" +
Crustdata wordmark from `assets/` in the footer, base64-inline every logo, and keep a monogram fallback.

## 4 · Report

Give the image, then two lines: where most hires came from and where most leavers went, with the numbers. Say the
window and that profiles are verified only. End with `Used N credits.`, N being `spent` (the sum of
`credits.spent_this_call`). Do not round or invent companies the data does not show.

## Errors

- 402 (out of credits): set `stopped: "out_of_credits"`. Give what was done so far as a partial result, say what
  it spent, and point the user to buying credits.
- 403 naming a gated field: drop only that field, re-run the page once, carry on, and say which field was
  unavailable. 403 on people search itself: set `stopped: "no_access"`, say so in one line and stop.
- No company for the domain: say so and ask for the main website.
- A 5xx page: retry it once with the same `cursor`; if it fails again, stop that walk, keep what came back, set
  `complete: false`. A 429: wait a few seconds and retry
  that page once with the same `cursor`, so nothing is paid twice.

## Example

`examples/notion-2026-05-to-10.json` and `examples/notion-talent-flow.png`: Notion, May to October 2026,
408 joined and 363 left; top feeders Salesforce (9) and LinkedIn (6); top destinations Anthropic (9) and OpenAI (7).
