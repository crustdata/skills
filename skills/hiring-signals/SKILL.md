---
name: hiring-signals
display-name: Hiring Signals
category: sales-gtm
icon: briefcase-business
summary: "Accounts hiring for what you sell right now, ranked by open roles and recency, with the hiring manager."
sample-prompts:
  - "We sell a data warehouse. Find funded US software companies hiring data engineers or analytics engineers in the last 30 days, max 3 credits."
  - "We sell a sales engagement tool. Which B2B SaaS companies in the UK are hiring SDRs right now? Show 15 accounts and who runs sales development."
  - "Find Series A to C fintechs in Germany posting DevOps or platform engineer roles this month, with the engineering leader at each."
description: >
  Hiring signals and hiring-intent prospecting for sales and GTM teams. Turn what you sell into the roles your buyer
  hires (selling a data warehouse means data engineers and analytics engineers; selling a sales engagement tool means
  SDRs and BDRs; selling observability means SRE and platform engineers), then find every company in your ICP that
  posted those jobs recently. Counts job posts for free first, removes job boards, staffing agencies and contract
  reposts, ranks accounts by distinct open roles, total posts and the newest post date, and finds the likely hiring
  manager (Head of Data, Director of Analytics, VP Engineering) at each, with a ranked account board image with company
  logos, open-role counts, newest post dates and manager faces. Asks before spending, stops hard at maxCredits. Use for
  "who is hiring for", "companies hiring data engineers", "job post signals", "hiring intent", "accounts with open roles",
  "buying signals from job postings", "find accounts building a team", "trigger-based prospecting".
---

# Hiring Signals

Input: what you sell and your ICP. Output: the accounts hiring the people who would use your product, ranked, with
the hiring manager at each and an account board image.

A company that is hiring data engineers is building a data team, and a data team needs a data warehouse. That is the
whole idea: job posts are the cheapest buying signal there is.

## Tool dependencies

Crustdata MCP at `https://mcp.crustdata.com/mcp` (tools mode): `crustdata_credit_costs`, `crustdata_job_search`,
`crustdata_company_search_db_v2`, `crustdata_people_search_db_v2`. Every call puts its arguments inside `params` and
passes `format: "json"`. `crustdata_credit_costs` and `crustdata_credits_check` take no params.

- Pass `user_query` (the user's request, verbatim) on every call that accepts it.
- At the start of each run, call `crustdata_credit_costs` once (free) for this account's rates; never quote prices
  from memory. Estimates below are "rate × rows (+ premium groups)": the tool's per-result rate times the rows, plus
  any premium group the call filters on or returns, as the rate card prices them.
- `spent` is the sum of `credits.spent_this_call` from each response (or the `_credits: spent X this call` footer).
  Never a formula. Counts with `limit: 0`, aggregations and empty results are free.

Chrome, Chromium or
Playwright for the PNG; without one the board comes out as an HTML file.

## 1 · Turn the product into roles

Ask only if the prompt doesn't make it clear. Map the product to 1-3 job titles the buyer's team hires, plus the
words in the hiring manager's title:

| You sell | `roles` | `words` (manager) |
|---|---|---|
| Data warehouse, ETL, BI | `data engineer`, `analytics engineer` | `data`, `analytics` |
| Sales engagement, dialer | `sales development`, `SDR`, `BDR` | `sales development`, `sales` |
| Observability, CI/CD | `site reliability`, `platform engineer`, `devops` | `engineering`, `infrastructure`, `platform` |
| Security tooling | `security engineer` | `security` |

Then the ICP: `country` (company HQ, ISO-3 like `USA`), `industries` (as stored, e.g. `Software Development`,
`Technology, Information and Internet`, `Financial Services`), `rounds` (`series_a` … `series_e`; default to funded
companies, because agencies and IT consultancies post the same titles for client work), `minHeadcount` (default 50),
`maxHeadcount`, `days` (default 30) and `limit` (accounts to show, default 15, at most 50).

The base filters, used by every job call below (leave out a leaf the ICP doesn't set):

```json
{"op": "and", "conditions": [
  {"op": "or", "conditions": [{"field": "job_details.title", "type": "[.]", "value": "data engineer"},
                              {"field": "job_details.title", "type": "[.]", "value": "analytics engineer"}]},
  {"field": "metadata.date_added", "type": "=>", "value": "<today minus days, YYYY-MM-DD>"},
  {"field": "company.locations.country", "type": "=", "value": "USA"},
  {"field": "company.basic_info.industries", "type": "in", "value": ["Software Development", "Financial Services"]},
  {"field": "company.funding.last_round_type", "type": "in", "value": ["series_a", "series_b", "series_c", "series_d", "series_e"]},
  {"field": "company.headcount.total", "type": "=>", "value": 100},
  {"field": "company.headcount.total", "type": "=<", "value": 2000}]}
```

`[.]` means the literal words must be in the title: "data engineer" also hits "Senior Data Engineer", never
"Database Admin". To filter on where the job is (not the HQ), add `location.country` with the full name
("United States").

## 2 · Count (free)

`crustdata_job_search` with the base filters, `limit: 0` and `aggregations: [{"type": "group_by", "field":
"company.basic_info.crustdata_company_id", "agg": "count", "size": <3 × limit, max 150>}]`. It returns no rows, so it
costs nothing.

`posts` is `total_count`; the buckets in `aggregations[0].buckets` are the companies (`key`, `count`,
`metadata.company_name`), and `companies_seen` is how many. Estimates, from `crustdata_credit_costs`: pull =
company-search rate × buckets (+ priced premium groups it returns) + job-search rate × min(limit, buckets) (the
newest posts). Managers: people-search rate × min(limit, buckets) × 3 (+ the `experience` and `professional_network`
groups, filter and response each).

Ask once, unless the prompt already gave the numbers:

> 75 data engineer posts at 36 funded US companies in the last 30 days. Ranking them and showing the top 12 costs about
> N credits (rate × rows), plus about M to find the hiring manager at each. How many accounts, and what is the most you
> want to spend?

If `posts` is 0, say so, spend nothing, and suggest one way to widen (a longer window, one more role title, no round
filter). If the estimate is over half the balance (`credits.balance_estimated`), say so.

## 3 · Pull and rank

`maxCredits` is the user's cap (default: the estimate). Before any paid call, check that spent + its worst-case
cost stays within `maxCredits`; if not, stop with `stopped: "maxCredits"`.

1. **Titles per company (free).** For each bucket, one after another: `crustdata_job_search` with the base filters
   plus `{"field": "company.basic_info.crustdata_company_id", "type": "=", "value": <key>}`, `limit: 0`,
   `aggregations: [{"type": "group_by", "field": "job_details.title", "agg": "count", "size": 50}]`.
2. **Profiles (company-search rate each).** `crustdata_company_search_db_v2` with `filters: {"field": "crustdata_company_id",
   "type": "in", "value": [<all bucket keys>]}`, `limit` = the number of keys, `fields: ["crustdata_company_id",
   "basic_info.name", "basic_info.primary_domain", "basic_info.logo_permalink",
   "taxonomy.professional_network_industries", "taxonomy.categories", "headcount.total", "locations.city",
   "locations.country", "funding.last_round_type", "funding.total_investment_usd"]`.
3. **Filter and rank.**
   - Drop a company with no profile.
   - Drop job boards and staffing agencies: the industries or categories say staffing, virtual workforce, job
     board, career planning or internet marketplace, or the name is a board such as Jobgether, Ladders, Wiraa,
     Lensa, Dice, Jobot, CyberCoders, Harnham, Talentify, Hirist, BioSpace, Built In, Wellfound, Jooble,
     ZipRecruiter, Indeed, Glassdoor, BeBee, RemoteHunter or "Jobs via …". Not "Recruiting" alone: that tag is also
     on HR software (Ashby, Eightfold).
   - Drop a company where titles with contract, C2C, W2, 1099, corp to corp or contract-to-hire make up half or more
     of its posts.
   - **Distinct roles**: lowercase each title, remove anything in brackets, IDs ("id 1234"), pay and what follows it,
     everything from a separator with a space on both sides (" - ", " | ", " , ", " – "), and the words remote, hybrid, on-site, US, USA; then dedupe. "Data
     Engineer (Remote)" posted in 50 cities is one role. `roles` is the count; `role_titles` the first 6 originals.
   - `stage` is the label for `funding.last_round_type`: `pre_seed` Pre-seed, `seed` Seed, `series_a` … `series_e`
     Series A … Series E, `private_equity` Private equity, `post_ipo_equity` and `ipo` Public; anything else is "".
   - `hq` is city and country joined with ", ".
   - Rank by distinct roles, then posts. Keep the first `limit`.
4. **Newest post (job-search rate each).** For each top account, one after another: `crustdata_job_search` with the base
   filters plus the company id, `limit: 1`, `sorts: [{"field": "metadata.date_added", "order": "desc"}]`,
   `fields: "title,url,date_added,location"`. Rows are flat, in `job_listings`; a field with no value is left out.
   `newest` is `{title, url, date: date_added[:10], where: location}`.
5. **Drop posts hosted for another company.** If the newest post URL is a Workday (`<owner>.wdN.myworkdayjobs.com`),
   Ashby (`jobs.ashbyhq.com/<owner>`), Workable (`apply.workable.com/<owner>`), Greenhouse
   (`boards.greenhouse.io/<owner>` or `job-boards.greenhouse.io/<owner>`) or Lever (`jobs.lever.co/<owner>`) page
   and `<owner>` (letters and digits only) is not contained in, and does not contain, the account's name or domain
   stem, drop the account: HR and career-site vendors like Eightfold AI host their customers' jobs.
6. Ties on roles and posts go to the newest post.

## 4 · Hiring managers (opt-in, cheap)

Ask first unless the prompt asked for managers: "Find the hiring manager at these 12? About N credits." Look up only
as many accounts as (`maxCredits` − spent) / (3 × `P`) covers, `P` being the people-search rate plus priced premium
groups (worst case 3 profiles each); if that is fewer than all, say
"The budget covered N of M accounts."

For each account, one after another: `crustdata_people_search_db_v2` with `limit: 3`, `fields:
["basic_profile.name", "basic_profile.profile_picture_permalink",
"social_handles.professional_network_identifier.profile_url", "experience.employment_details.current"]` and
filters, all in one `and`:

- `experience.employment_details.current.company_id` `=` the account id
- an `or` of `[.]` leaves on `experience.employment_details.current.title`, one per word in `words`
- an `or` of `[.]` leaves on the same field for Head, Director, VP, Vice President, Manager, Lead, Chief
- `assessment.authenticity.tier` `=<` 1, `professional_network.connections` `=>` 100

Pick the manager from the rows. The title is from the current job whose `crustdata_company_id` is the account (else the first current job).
Drop titles with no level word, and titles with intern, student, assistant, recruit, SME or analyst. Score: level
(Chief, VP or Vice President 4; Head 3; Director 2; Manager or Lead 1) × 2, plus 3 when the title has one of
`words` and none of product, sales, marketing, science. Take the highest. `manager` is `{name, title, photo, url}`,
or null.

Emails are not part of this skill. If the user wants them, hand the manager profile links to `contact-finder`.

## 5 · Show it

The image shows at most 6 accounts: logo, company, newest role and one number (job posts). Accounts without a logo,
without a `newest` post, or with `verified: false` stay off the image. Managers go in the table, not on the image.

Save the result as JSON with these keys:

- `brief`: `{roles, days, since, country, rounds, industries, headcount: [min, max]}`; `input_label` (optional
  subtitle)
- `posts`, `companies_seen`, `kept` (accounts left after the drops), `dropped`: `{staffing_or_job_board: [names],
  contract_heavy: [names], no_profile: n, posted_for_another_company: [names]}`
- `accounts`: a list, each `{id, name, domain, logo, headcount, hq, stage, posts, roles, role_titles, newest:
  {title, url, date, where}, manager}`, plus optional `verified` and `role_shown` (a shorter role for the image)
- `spent`, `maxCredits`, `stopped`, `say`, `complete` (no stop), `cost: {count, pull, managers, total}`

Then:

```bash
python3 scripts/render.py result.json board.png
```

Give the image and a table of every account: company, stage, headcount, open roles (with the titles), posts, newest
post date and link, hiring manager with profile link. State numbers only; no "best time to reach out".

## Errors

- 403 that names a gated field: drop only that field, re-run the call once, carry on, tell the user which field was
  unavailable, and don't retry it this session.
- 403 on the endpoint itself (`not_on_plan`): skip that step, say so in one line (ask your Crustdata contact to
  enable it), and carry on with what is left.
- 402 (`out_of_credits`): stop, deliver what came back, say why in one line and give `spent`.
- 429: wait, then retry once. 5xx: retry once, then report the gap and continue.

- Job data not on the plan (403 on `crustdata_job_search`): `stopped: "no_access"`, nothing spent. Say: "Job data
  is not on your plan. Ask your Crustdata contact to enable it."
- People search not on the plan (403 in the managers step): keep the account list and the board, leave the manager
  column out, and say: "Hiring managers come from people search, which isn't on your plan, so the account list comes
  without them."
- Out of credits (402): stop, give what was found, say what was spent.

## 6 · Say what it cost

One line at the end: `Used N credits.`, N being `spent`.

## Example

A live run on 27 Nov 2026: data engineer or analytics engineer posts in the last 30 days at Series A to E US
companies in software, internet or financial services with 100 to 2,000 people. 75 posts at 36 companies, Ladders
and BioSpace removed as job boards, Eightfold AI removed because its posts are jobs it hosts for Micron. EvenUp leads
with 2 distinct roles; ACV Auctions and Mux have 4 posts each. Hiring managers found at 11 of 12. Each account on the
image was checked on the web (sources in the example's `notes`). Cost: count free, pull 1.44, managers
0.69, total 2.13 credits. The example file shortens managers' surnames and leaves out links.
