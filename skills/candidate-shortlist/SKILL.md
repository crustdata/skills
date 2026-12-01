---
name: candidate-shortlist
display-name: Candidate Shortlist
category: recruiting
icon: user-search
summary: "A job description in, a ranked shortlist out, then emails and outreach drafts for the ones you pick."
sample-prompts:
  - "Source senior backend engineers in Berlin who work at fintechs. Give me 25 candidates."
  - "Here is our job description. Find 20 candidates who fit it, max 5 credits: [paste the job description or its link]"
  - "Shortlist lead data engineers in Amsterdam with Kafka and Spark, then get emails for the top 5."
description: >
  Candidate sourcing and recruiting shortlist from a job description (pasted text or a link) or a role brief: role,
  city or remote, seniority (senior, staff, lead), company type or industry (fintech, banking, SaaS), must-have and
  nice-to-have skills, and dealbreakers. Parses the JD into a brief and shows it back for correction first. Returns a ranked shortlist of verified
  people with proof of work for each: current title and company, past employers, tenure, years of experience,
  notable companies, matched skills and a score out of 100, plus a shortlist image with faces and company logos.
  Counts matches first, shows the credit estimate, asks for a budget, stops hard at maxCredits, and looks up
  business emails only for the candidates the user picks, then drafts a short personal outreach email for each one
  (Gmail drafts when Gmail is connected, never sent). Use for "source candidates", "find engineers in",
  "shortlist for a role", "talent search", "recruiting pipeline", "who could we hire", "sourcing list with emails", "candidates for this job description", "who fits this JD", "draft outreach to candidates", "recruiting emails".
---

# Candidate Shortlist

Input: a job description or a role brief. Output: a ranked shortlist, a PNG of the top five, and, for the people
the user picks, their emails and an outreach draft each.

Every step spends credits, so every step is counted and capped. Never run two steps in one go.

## Tool dependencies

The Crustdata MCP at `https://mcp.crustdata.com/mcp` (tools mode). Tools: `crustdata_people_search_db_v2`; for
emails `crustdata_account_endpoints_v2` (free), `crustdata_batch_person_contact_enrich`, `crustdata_get_batch`
(free) and `crustdata_people_contact_enrich`; `crustdata_credit_costs` and `crustdata_credits_check` (free, no
params) for the rates and the balance. Every call puts its arguments inside `params`; searches also pass
`format: "json"` and `truncate: false`. Each answer carries `credits.spent_this_call` (or a `_credits: spent X this
call` footer): add them up as `spent`. Search rows come back in `profiles`, with `total_count` and
`next_cursor` beside them. Python 3 and Chrome, Chromium or Playwright for `scripts/render.py`; without a browser
the shortlist comes out as a self-contained HTML file. Optional: a Gmail connector that can create drafts, for
step 7.

- Pass `user_query` (the user's request, verbatim) on every call that accepts it.
- At the start of each run, call `crustdata_credit_costs` once for this account's rates. Never quote prices from
  memory. People search bills a rate per result plus the premium groups it filters on or returns (`experience`,
  `skills` and `professional_network` here), each billed once for filtering and again for returning. `perPerson`
  is that per-result rate plus those premium groups.
- 403 naming a gated field: drop only that field, re-run the call once, carry on, tell the user which field was
  unavailable, and don't ask for it again this session. 403 on the endpoint itself: skip that step and say so.
  402 or "insufficient credits": stop and tell the user, keep what came back. 429: wait and retry once. 5xx: retry
  once, then report the gap.

## 1 · Start from a job description (when the user gives one)

Pasted text: read it. A link: open it with your own web fetch; if you cannot, ask for the text. Then pull out the
brief and show it back in 4 to 6 short lines before anything is spent:

> Role: senior backend engineer (the 80-95k EUR band fits senior, not staff)
> Where: Berlin, hybrid
> Must have: Java or Go, cloud (AWS, GCP or Azure), distributed systems
> Nice to have: observability, security, Kubernetes
> Source from: fintech and banking companies
> Dealbreakers: people already at Solaris
>
> Anything to change?

- Seniority comes from the title, then the salary band and years asked for. Salary is never a filter.
- "Remote" means no city: use the country (`country: "Germany"`), or ask which country.
- If the JD names no company type, propose one from the hiring company's own industry and say it is a guess.
- Dealbreakers: always the hiring company itself. Any other company goes in `exclude`. Name the ones the data
  cannot check (a degree, a language, a visa) instead of dropping them quietly.

Wait for a yes or a correction, then count.

## 2 · Read the brief

Turn the brief into these fields:

| Field | Example | Notes |
|---|---|---|
| `role` | `"backend engineer"` | words in the current title |
| `city` | `"Berlin"` | or `country` for a remote role |
| `seniority` | `["senior", "staff", "lead"]` | optional. senior = Senior/Sr, staff = Staff/Principal, lead = Lead/Head/Architect |
| `industries` | `["Financial Services", "Banking"]` | optional. The current employer's industry, as stored ("fintech" means these two) |
| `skills` | `["go", "java", "kafka"]` | optional. Ranks, does not filter. Whole words, so `go` never matches Google |
| `nice` | `["observability", "kubernetes"]` | optional. Nice-to-haves, a smaller share of the score |
| `exclude` | `["solaris"]` | optional. Current employers to skip; always the hiring company |
| `limit` | `25` | shortlist size |

## 3 · Count (one row billed)

The filter is an `and` of:

- where: `{field: "basic_profile.location.city", type: "=", value: city}`, or `basic_profile.location.country`
  for a remote role
- `{field: "experience.employment_details.current.title", type: "(.)", value: role}`
- seniority, when given: an `or` of `{field: "experience.employment_details.current.title", type: "(.)", value:
  <word>}` per word (senior: Senior, Sr; staff: Staff, Principal; lead: Lead, Head, Architect)
- industries, when given: `{field: "experience.employment_details.current.company_industries", type: "in", value:
  [...]}`
- `{field: "assessment.authenticity.tier", type: "=<", value: 1}`, `{field: "professional_network.connections",
  type: "=>", value: 100}`

Call `crustdata_people_search_db_v2` with that filter, `fields: ["basic_profile.name"]`, `limit: 1`.
`total_count` is `total`. The `pool` to pull is min(total, max(2 × limit, 50), 200); the estimate is
pool × `perPerson`.

Then ask once, in one short message, unless the prompt already gave the numbers:

> 60 senior backend engineers in Berlin work at fintechs. Pulling 50 to rank a shortlist of 25 is 50 ×
> `perPerson` = about <estimate> credits. How many candidates do you want, and what is the most you want to spend?

If `total` is 0 or tiny, say so, spend nothing more, and suggest one concrete way to widen the brief (a nearby
city, no industry, one more seniority level). If the estimate is over half the balance (`account.credits` from
`crustdata_credits_check`), say so.

## 4 · Pull and rank

Same tool and filter, pages of up to 50 (fewer on the last page, so you stop at `pool`), passing `next_cursor`
back as `cursor`, and only these fields:

```json
["crustdata_person_id", "basic_profile.name", "basic_profile.profile_picture_permalink",
 "social_handles.professional_network_identifier.profile_url",
 "experience.employment_details.current.name", "experience.employment_details.current.title",
 "experience.employment_details.current.is_default", "experience.employment_details.current.employment_type",
 "experience.employment_details.current.start_date", "experience.employment_details.current.crustdata_company_id",
 "experience.employment_details.current.company_profile_picture_permalink",
 "experience.employment_details.past.name", "experience.employment_details.past.title",
 "experience.employment_details.past.start_date", "experience.employment_details.past.end_date",
 "experience.employment_details.past.crustdata_company_id",
 "experience.employment_details.past.company_headcount_latest",
 "experience.employment_details.past.company_profile_picture_permalink",
 "skills.professional_network_skills", "years_of_experience_raw"]
```

`maxCredits` defaults to pool × `perPerson`. Before each page, if `spent` + page size × `perPerson` would pass
`maxCredits`, stop and set `stopped: "maxCredits"`: say the shortlist was ranked from fewer people than planned. A
refused page sets `stopped` to `"no_access"` or `"out_of_credits"` and you rank what came back. `complete` is true
when `fetched` reached `pool`.

Rank the rows with these rules:

- Dedupe on `crustdata_person_id`.
- The current job: among the current entries whose title holds the role words in order, the `is_default: true`
  one, else the first. None: drop (`no_role_match`).
- Drop (`excluded_company`): the job's company name contains an `exclude` value (case-insensitive).
- Drop (`junior_or_intern`): the title says intern, internship, student, trainee, apprentice, working student,
  werkstudent, junior or graduate.
- Drop (`freelance_or_stealth`): the company is `-`, self-employed, freelance, stealth, confidential or
  independent, or the title or `employment_type` says freelance, contract, self-employed or consultant.
- Past jobs: past entries with a name and start date, not junior, company not junk, newest first.

The score is out of 100, every part kept in `parts`:

- **level** 25: the title says staff, principal, lead, head or architect 25 · senior or sr 20 · other 10
- **experience** 20, from `years_of_experience_raw`: 6 to 18 years 20 · 4 or more 14 · over 18 12 · else 6
- **notable** 20: 8 per distinct past employer with `company_headcount_latest` 500 or more, not the current
  company, and not a school (universit, college, school, institut, academy, forschung, research cent, TU,
  technische, rptu, hochschule); keep at most 3, cap 20
- **skills** 20: skills match as whole words on `skills.professional_network_skills`, case-insensitive (`go`
  never matches Google, `java` never matches JavaScript). `mustW` is 15 when the brief has nice-to-haves, else
  20. Must-haves score round(`mustW` × min(1, hits / min(3, number of skills))); no skills given scores
  `mustW` / 2. Nice-to-haves (skills not already counted as must-haves) add round(5 × min(1, hits / min(2,
  number of nice))).
- **tenure** 15: add up the years per employer (current job plus past jobs; one company is one stint, so
  promotions count once) and average them: 2 years or more 15 · 1.2 or more 9 · else 3

Sort by score, then by years of experience.

## 5 · Show the shortlist

Save the result as `result.json` with these keys:

- `brief`: `{role, city, country, seniority, industries, skills, nice, exclude}`; add `jd: {title, location}` at
  the top level when the run started from a job description (it becomes the headline)
- `total`, `pool`, `fetched`, `kept`, `dropped` (`{excluded_company, junior_or_intern, freelance_or_stealth,
  no_role_match, duplicate}`), `spent`, `maxCredits`, `stopped`, `complete`, `cost: {count, pull, emails, total}`
- `shortlist`: the top `limit`, each `{id, name, photo, url, title, company, logo, since (YYYY-MM),
  tenure_years, in_role_years, years_experience, avg_stint_years, past: [{name, title, years, logo}] (up to 4),
  notable: [{name, logo}], skills (matched skills, else the first 5 on the profile), score, parts: {level,
  experience, notable, skills, tenure}}`. Years have 2 decimals. Always include `photo`, even when empty.

Then:

```bash
python3 scripts/render.py result.json shortlist.png
```

The image is one ranked list of the top five: face, name, role · company, and the fit score as a bar. For a
public example add `--showcase`, which keeps only candidates with a real photo and `verified: true`. Before a
public example ships, check each shown person's current title and company on the open web and record the source
URLs in the example JSON's `notes`; leave off anyone you cannot confirm.

It needs Chrome, Chromium or Playwright; without them it writes the same page as HTML. Give the image and a
table of the full shortlist: name, title, company, years, notable employers, score, profile link.

## 6 · Emails, only on request

Never look up emails for the whole list.

1. **Access** (free): `crustdata_account_endpoints_v2` with `path: "/batch/person/contact/enrich"` and with
   `path: "/person/contact/enrich"`, in parallel. If neither returns `status: "enabled"`, don't offer emails: give
   the shortlist and the image plus one line, "Contact enrichment isn't on your plan, so the list comes without
   emails. Ask your Crustdata contact to enable contact data."
2. **Ask**, with the price from `crustdata_credit_costs` (business email rate per matched person; unmatched people
   are free; `verified: true` adds its own rate per matched person):

   > Find business emails for these 5? Up to 5 × <business email rate> = <estimate> credits, billed only for
   > people matched.

3. **Look up** the profile links the user picked. Skip a call whose worst case (URLs × the business email rate)
   would pass `maxCredits`.
   - Batch enabled: `crustdata_batch_person_contact_enrich` with `{"professional_network_profile_urls": [...],
     "fields": ["business_email"], "user_query": "<the user's request>"}`. If it returns a `batch_id` without
     results, fetch them with `crustdata_get_batch` and that `batch_id`. Never resubmit: that bills again. The batch call reports its spend as an estimate (often 0) and bills when the job finishes, so count it as matched people × the contact rate from `crustdata_credit_costs`.
   - Batch not enabled, or it returns a 403: `crustdata_people_contact_enrich` with
     `{"professional_network_profile_urls": [...], "fields": ["contact.business_emails"], "user_query": "<the
     user's request>"}` (25 per call).
4. **Show** every email as returned, with its status, for each person (`null` when none came back), how many were
   found and what was spent (the sum of `credits.spent_this_call`). Never drop an email because its domain differs
   from the current employer's; you may add a note saying so.

If both endpoints are refused, the shortlist still stands and nothing more is spent: say contact enrichment isn't
on the plan. 402 (out of credits): give the emails found so far, say how many were looked up and what was spent.

## 7 · Draft outreach, only on request

After the shortlist (and emails, if the user got them), offer once:

> Draft a short outreach email for these 3? It costs no credits. I'll save them as Gmail drafts, never send.

Write one email per candidate the user picks, in the user's voice:

- Subject: short and specific, no clickbait ("Backend at Northwind, after your Amazon years").
- First line: one real fact from that candidate's row: a past employer, tenure at the current company, a step up
  (Lead, Head of), or a must-have skill on their profile. Only use what the shortlist returned. Never invent a
  project, a talk, a repo or a number.
- Then one or two lines on the role, from the job description. Then one plain ask (a 20-minute call). Under 90
  words, no flattery, no "I came across your profile", no em dashes.
- Sign with the user's name and company. If you don't know them, ask once before writing.
- Someone under six months in their current job: still draft it, and tell the user they just started.

Where the drafts go:

- Gmail connected (a tool that creates drafts): create one draft per candidate addressed to the email from step 6.
  Never call a send tool, not even when asked to "send them all": say the drafts are ready to review and send.
- No Gmail, or no email for that candidate: print the drafts in the reply, with the address when there is one.
- End with one line saying how many drafts were created and where.

## 8 · Say what it cost

One line at the end: `Used N credits.`, N being `spent` (the sum of every `credits.spent_this_call`).

## Example

`examples/jd-senior-backend-berlin.json` and `.png`, from a public posting: Solaris SE, "Senior Backend Engineer -
Java/Go", Berlin, hybrid. Parsed brief: senior backend engineer, Berlin, Java or Go plus cloud and distributed
systems, nice to have observability, security, Kubernetes, sourced from Financial Services and Banking, Solaris
excluded. 53 matched, 50 pulled, 48 kept, 25 ranked. Top three: Moni V. (Qonto, ex-Amazon), Newton B. (SumUp),
Fachrin N. (Klar), emails found for all three, and `examples/outreach-drafts.md` holds their three drafts. Cost: 0.03 count +
1.53 pull + 3 emails = 4.56 credits; the drafts cost nothing. The example file shortens surnames, leaves out profile links and addresses, and its `notes` hold the web
check: four of the top candidates confirmed and drawn on the image, the rest left off.
