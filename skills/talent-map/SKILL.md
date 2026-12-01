---
name: talent-map
display-name: Talent Map
category: recruiting
icon: map
summary: "See where a role works in a city: top employers, seniority, tenure, past companies, schools and skills."
sample-prompts:
  - "Talent map of backend engineers in Berlin"
  - "Where do product designers in London work, and how senior are they?"
  - "Map data scientists in New York: top employers, schools, skills and who has been in their job 2 to 4 years"
description: >
  A role and a city in, a talent-map chart out. Shows how many people hold that role in that city and which
  companies employ them, as a bubble chart with logos and company size. Also shows seniority (lead, senior,
  mid), how long they have been in their current job, where they worked before, where they studied, their top
  skills and languages, and how many work remotely for companies based elsewhere. Use when someone asks for a
  talent map, a talent landscape, market mapping for a role, where a role works, which companies to source
  from, who employs the most engineers or designers in a city, or how big a talent pool is before opening a role.
---

# Talent Map

Input: a role and a city. Output: a PNG talent map, the numbers behind it and three short lines of findings.

## Tool dependencies

The Crustdata MCP at `https://mcp.crustdata.com/mcp` (tools mode). Tools: `crustdata_people_search_db_v2`, and
`crustdata_credit_costs` (free, takes no params) for this account's rates. Every call puts its arguments inside
`params` and passes `format: "json"` and `truncate: false`. Each answer carries `credits.spent_this_call`: add them
up as `spent`. The rows come back in `profiles`, with `total_count` and `next_cursor` beside them. Python 3 and a
local Chrome, Chromium or Playwright for `scripts/render.py`.

- Pass `user_query` (the user's request, verbatim) on every call that accepts it.
- At the start of each run, call `crustdata_credit_costs` once for this account's rates. Never quote prices from
  memory. People search bills a rate per result plus any premium groups it filters on or returns (the
  `professional_network` filter below, and the `experience`, `education`, `skills` and `professional_network`
  groups in the pull), each billed once for filtering and again for returning; read them off the rate card.
- 403 naming a gated field: drop only that field, re-run the call once, carry on, tell the user which field was
  unavailable, and don't ask for it again this session. 403 on the endpoint itself: people search isn't on the
  account, stop. 402: out of credits, stop. 429: wait and retry once. 5xx: retry once, then report the gap.

The filter, used by every call, is one `and` of:

- `{field: "experience.employment_details.current.title", type: "(.)", value: role}`
- `{field: "basic_profile.location.city", type: "=", value: city}`
- `{field: "assessment.authenticity.tier", type: "=<", value: 1}`
- `{field: "professional_network.connections", type: "=>", value: 100}`

## 1 · Count first, then ask

Call `crustdata_people_search_db_v2` with the filter, `fields: ["basic_profile.name"]` and `limit: 1` (one row
billed). `total_count` is `total`. `perPerson` is the per-result rate plus the premium groups the pull filters on and
returns, from `crustdata_credit_costs`; the estimate is total × `perPerson`.

Tell the user in one message, and wait for the answer:

> 558 backend engineers in Berlin match. The full map is 558 × `perPerson` = about
> <estimate> credits. Go ahead, or cap it?

- If the prompt already gave a budget ("under 10 credits"), skip the question and use it as `maxCredits`.
- If the estimate is over 30 credits, suggest a cap. The default `maxCredits` is 30; it maps 30 ÷ `perPerson`
  people. The first 1,000 people already show the biggest employers clearly.
- If `total` is 0, say so and suggest a broader role ("backend" instead of "backend engineer") or a nearby city.

## 2 · Pull

Same tool and filter, `limit: 50`, and only these fields (full job entries carry long descriptions and blow up
the page):

```json
["experience.employment_details.current.title", "experience.employment_details.current.name",
 "experience.employment_details.current.crustdata_company_id",
 "experience.employment_details.current.company_profile_picture_permalink",
 "experience.employment_details.current.start_date", "experience.employment_details.current.is_default",
 "experience.employment_details.current.seniority_level",
 "experience.employment_details.current.company_headcount_latest",
 "experience.employment_details.current.location", "experience.employment_details.current.company_hq_location",
 "experience.employment_details.past.title", "experience.employment_details.past.name",
 "experience.employment_details.past.crustdata_company_id",
 "experience.employment_details.past.company_profile_picture_permalink",
 "experience.employment_details.past.end_date", "education.schools.school",
 "skills.professional_network_skills", "professional_network.languages"]
```

Languages are read from `professional_network.languages`: `basic_profile.languages` is filter-only and listing it
in `fields` returns a 400.

Pass `next_cursor` back as `cursor` for the next page. Before each page, check that `spent` + 50 × `perPerson`
stays within `maxCredits`; if not, stop. Stop too when `next_cursor` is null or a page is empty. `fetched` is the rows
read. `complete` is true only when `next_cursor` came back null; if false, say "mapped the first `fetched` of
`total`".

Then aggregate the rows with these rules. "Junk" company names are `-`, self-employed, freelance, stealth,
confidential, n/a or independent. "Junior" titles say intern, internship, student, trainee, apprentice, working
student or werkstudent.

- **The job**: among the current entries with a name that is not junk and a title that holds every role word in
  order, take the one with `is_default: true`, else the first. No job, or a junior title: count it in `cut` and
  skip the person. Everyone else counts in `people`.
- **Employer**: group by `crustdata_company_id` (else the lowercased name). Keep the name, a logo
  (`company_profile_picture_permalink`, the first one found), people `n`, `senior` and `lead` counts,
  `company_headcount_latest` as `headcount`, and the median years in job as `tenure` (one decimal).
- **Level** from the title: head, director, VP, chief, CTO, lead, staff, principal or architect is `Lead`; senior
  or sr, or `seniority_level` `Senior`, is `Senior`; else `Mid / junior`.
- **Size** by `company_headcount_latest`: 1 to 50 `Startup (1-50)`, 51 to 1,000 `Scale-up (51-1k)`, more
  `Enterprise (1k+)`. No headcount: not counted.
- **Tenure** since the job's `start_date`, in years: `<1 yr`, `1-2 yrs`, `2-4 yrs`, `4+ yrs`.
- **Remote**: the job's `location.raw` plus `company_hq_location` is not empty and does not contain the city name.
- **Feeder**: the past entry with the latest `end_date` whose name is not junk, title is not junior, and company
  differs from the current job's. Group by company id (else name), keep name, logo and `n`.
- **School**: the first school whose name contains universit, hochschule, college, institut, school of,
  polytechn, TU, ETH or EPFL. Cut the name at the first " - ", "–" or comma.
- **Skills**: count each skill once per person. Take the top 40, drop the generic ones (teamwork, communication,
  english, german, problem solving, leadership, management, agile methodologies, scrum, software development,
  software engineering, programming, computer science, team leadership), keep 14.
- **Languages**: strip the "(... proficiency)" part, count, keep 6.

## 3 · Render

Save the result as `result.json` with exactly these keys:

- `role`, `city`, `total`, `fetched`, `people`, `cut`, `employers` (number of distinct employers), `spent`
  (2 decimals), `stopped` (`null`, `"out_of_credits"` or `"no_access"`), `complete`
- `companies`: top 28 by `n`, each `{name, logo, n, senior, lead, headcount, tenure}`
- `levels`: `{"Lead": n, "Senior": n, "Mid / junior": n}`
- `sizes`: `{"Startup (1-50)": n, "Scale-up (51-1k)": n, "Enterprise (1k+)": n}`
- `tenure`: `{"<1 yr": n, "1-2 yrs": n, "2-4 yrs": n, "4+ yrs": n}`
- `remote`: a number
- `feeders` (top 8, each `{name, logo, n}`), `schools` (top 6), `skills` (top 14), `languages` (top 6), the last
  three each `{name, n}`

Then:

```bash
python3 scripts/render.py result.json talent-map.png
```

It draws the top 7 employers as bubbles (size = people) with one grey bubble for everyone else, and a small
panel with seniority and where they worked before. Schools, skills and languages stay in the JSON and go in the
chat report. Everything is sized to read at 750px wide.

When the chart goes into an HTML artifact instead, follow the artifact branding rule: put the "Powered by" +
Crustdata wordmark from `assets/` in the footer, base64-inline every logo, and keep a monogram fallback.

## 4 · Report

Give the image, then three lines with real numbers:

1. The pool: people, companies, and the top three employers.
2. The mix: the seniority split and how long people have been in their current job, with the numbers.
3. Where to look next: the top previous employers and schools.

End with `Used N credits.`, N being `spent` (the sum of `credits.spent_this_call`). Never round or invent companies
the data does not show.

## Errors

- 402 (out of credits): set `stopped: "out_of_credits"`. Give what was done so far as a partial result, say what
  it spent, and point the user to buying credits.
- 403 naming a gated field (for example `professional_network.languages`): drop only that field, re-run the page
  once, carry on, and say which field was unavailable (its section stays empty). 403 on people search itself: set
  `stopped: "no_access"`, say so in one line and stop.
- 5xx on a page: retry it once with the same `cursor`; if it fails again, stop, aggregate what came back, report
  `fetched` and `complete: false`.
- Any other failed page: stop, aggregate what came back, report `fetched` and `complete: false`.
- Rate limit (429): wait a few seconds and retry that page once with the same `cursor`, so nothing is paid twice.
- A very generic role ("engineer") returns tens of thousands of people. Ask the user to narrow it first.

## Example

`examples/backend-engineers-berlin.json` and `.png`, run live in November 2026:

- 528 backend engineers at 302 companies. HelloFresh 20, N26 18, GitLab 15.
- 58% senior. 176 have been in their job 2 to 4 years.
- They came from HelloFresh, Delivery Hero and Babbel, and studied at TU Berlin, HTW Berlin and HPI.

The run cost 16.8 credits.
