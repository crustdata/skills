---
name: stealth-founders
display-name: Stealth Founders
category: more
icon: rocket
summary: "Spot founders before they launch: people who left top companies and now say Stealth, Founder or Building."
sample-prompts:
  - "Senior people who left OpenAI, Anthropic or Google DeepMind in the last 12 months and now found a company"
  - "Which product leaders left Figma or Notion this year to start a company?"
  - "Find ex-Anthropic and ex-DeepMind researchers who now list Founder or Stealth, with any co-founder overlaps"
description: >
  A talent pool in (one or more companies, a role, a time window), a set of founder cards out: the people who left
  those companies recently and now list themselves as Stealth, Founder, Co-founder or Building something new, with
  their prior role, how long they were there, where they are now, and pairs who look like co-founders (the same new
  company, or years together at a smaller earlier employer). Use for pre-seed and seed deal sourcing, founder
  tracking, spotting stealth startups before they announce, alumni networks, "who left X to start a company",
  ex-OpenAI or ex-Google founders, talent spinouts and venture scouting.
---

# Stealth Founders

Input: a talent pool, for example "senior people who left OpenAI, Anthropic or Google DeepMind in the last 12 months".
Output: a PNG of founder cards, the list behind it, co-founder overlaps and the cost.

## Tool dependencies

The Crustdata MCP at `https://mcp.crustdata.com/mcp` (tools mode). Tools: `crustdata_people_search_db_v2`, and
`crustdata_credit_costs` (free, no params) for this account's rates. Every call puts its arguments inside `params`
and passes `format: "json"` and `truncate: false`. Each answer carries `credits.spent_this_call`: add them up as
`spent`. Rows come back in `profiles`, with `total_count` and `next_cursor` beside them. Python 3 and a local
Chrome, Chromium or Playwright for `scripts/render.py`.

- Pass `user_query` (the user's request, verbatim) on every call that accepts it.
- At the start of each run, call `crustdata_credit_costs` once for this account's rates. Never quote prices from
  memory. People search bills a rate per result plus the premium groups it filters on or returns (`experience`
  and `professional_network` here), each billed once for filtering and again for returning. `perPerson` is that
  per-result rate plus those premium groups.
- 403 naming a gated field: drop only that field, re-run the call once, carry on, tell the user which field was
  unavailable, and don't ask for it again this session. 403 on people search itself, or 402: see Errors. 429: wait
  and retry once. 5xx: retry once, then report the gap.

## 1 · Count first, then ask (one row billed)

Turn the prompt into:

- `sources`: the companies' website domains (`openai.com`), lowercase, no `https://`, `www.` or path.
- `months`: how far back the exit can be (default 6). `cutoff` is today minus `months` × 30.44 days
  (`YYYY-MM-DD`).
- `role`: words their title there must contain, any of them. OpenAI and Anthropic title engineers "Member of
  Technical Staff", so add `"technical staff"` next to `"engineer"` when they are a source.
- `seniorOnly`: true when the user says senior.
- `limit` (default 150) and `maxCredits` (default 6).

The filter is one `and` of four parts:

- **Left a source**: an `or` with one `and` group per domain (one `and` group means one job entry matches all of
  it): `experience.employment_details.company_website_domain` `=` the domain,
  `experience.employment_details.end_date` `=>` cutoff and, when `role` is set,
  `experience.employment_details.title` `(.)` the role word (an `or` of such leaves for several words).
- **Now a founder**: an `or` of `experience.employment_details.current.title` `(.)` `founder`, `(.)` `stealth`,
  `(.)` `building something new`, `[.]` `CEO`, and `experience.employment_details.current.company_name` `(.)`
  `stealth`.
- `{field: "assessment.authenticity.tier", type: "=<", value: 1}`
- `{field: "professional_network.connections", type: "=>", value: 100}`

Call `crustdata_people_search_db_v2` with the filter, `fields: ["basic_profile.name"]` and `limit: 1`.
`total_count` is `total`. Estimate: min(total, limit) × `perPerson`. Then ask, in one message:

> 347 senior people left OpenAI, Anthropic or Google DeepMind in the last 12 months and now list Founder, CEO or
> Stealth. Checking all of them is 347 × `perPerson` = about <estimate> credits. Go ahead, or cap it?

If the prompt already gave a budget, skip the question. A pool over 300 people: suggest a narrower role or fewer
sources first. `total` is 0: say so and suggest a longer window, a broader role or more sources.

## 2 · Pull and check

Same filter, pages of up to 50 (fewer on the last page, so you stop at `limit`), passing `next_cursor` back as
`cursor`, with these fields:

```json
["crustdata_person_id", "basic_profile.name", "basic_profile.headline",
 "basic_profile.profile_picture_permalink", "basic_profile.location",
 "social_handles.professional_network_identifier.profile_url",
 "experience.employment_details.current.name", "experience.employment_details.current.title",
 "experience.employment_details.current.company_website", "experience.employment_details.current.start_date",
 "experience.employment_details.current.crustdata_company_id",
 "experience.employment_details.current.company_profile_picture_permalink",
 "experience.employment_details.past.name", "experience.employment_details.past.title",
 "experience.employment_details.past.company_website", "experience.employment_details.past.start_date",
 "experience.employment_details.past.end_date", "experience.employment_details.past.crustdata_company_id",
 "experience.employment_details.past.company_profile_picture_permalink"]
```

Before each page, check that `spent` + page size × `perPerson` stays within `maxCredits`; if not, stop and set
`complete: false`. Stop when `next_cursor` is null or you have `limit` people.

Title search is fuzzy, so re-check every person in this order, and count each removal by reason in `droppedWhy`:

1. **Exit.** An entry is "at a source" when its `company_website` domain (no `https://`, `www.` or path) is the
   source domain or ends in `.` + it, or the domain's first word appears as a word in the company name (Google rows
   say goo.gle). Take the past entries at a source that ended on or after `cutoff` and whose title is not intern,
   student, trainee, apprentice or new grad; keep the latest. None: "no matching exit in the window".
2. **Role.** With `role` set, that entry's title holds a role word; else "last title there was ...".
3. **Left.** No current entry at a source; else "still at ...".
4. **Venture.** A current entry whose title says co-founder, founder, CEO, stealth, building something new or
   building something, or whose company name says stealth; that started no earlier than 183 days before the exit
   (a venture may start a little before the exit, an old side project does not count); and whose title is not
   founder in residence, founding engineer, founding member, founding team, founders office, founders associate,
   investor, advisor, board, assistant, chief of staff, or "to the CEO / founder / co-CEO" ("Chief of Staff to the
   CEO" matches a CEO search). None: "now <that excluded title>" when a current title is excluded, else "founder
   title predates the exit".
5. **No new job.** No other current entry that started after that point, unless it is an advisor, mentor, angel,
   volunteer or board role; else "also took a job".
6. **Senior**, when `seniorOnly`: the exit title says senior, sr, staff, principal, lead, manager, director, head,
   VP, distinguished, fellow, architect or member of technical staff, or 6+ years in total at that source
   (summed over its entries, one decimal); else "not senior".

Each kept person:

- `from`: `{company, domain, logo, title, left (exit date), tenure (years at that source), start}`
- `level`: `founder` when the venture title says co-founder, founder, CEO, CTO, chief or building, else
  `early team`
- `now`: `{status, title, company, companyId, logo, since}`. `status` is `Stealth` when the venture's company name
  or title says stealth (or the headline says stealth), then `Building something new` when the title says
  building, else `Founder`. For stealth, `company` is `Stealth` and `companyId` and `logo` are empty.
- `senior` (true or false)

**Overlaps**: pairs with the same non-stealth new `crustdata_company_id` ("same new company"), or 12+ months
together at the same past employer that is not a source company ("worked together", with the years). Overlap at
the big source company itself is skipped: thousands of people.

## 3 · Check, then render

The image never names a private person's unannounced plans. People in stealth, and anyone whose new company has
not been announced publicly, are counted ("26 still in stealth") and listed in the chat report for the user only,
never drawn.

For the image, pick up to 4 people whose new company was announced in the press (a launch post, a funding round,
coverage that names them), check each on the open web, and put the URLs in their `sources`. Public founders in
their public role keep full names. Write what you checked in the JSON's `notes`. Leave off anyone whose profile
contradicts the press, and anyone without a photo. Show no years or exit dates on the image: profile dates can
differ from press dates by weeks. If nobody qualifies, do not render: `render.py` falls back to drawing everyone
in `people` when `featured` is empty, which would show stealth founders. Give the chat report only.

Save the result as `result.json` with these keys:

- `sources`, `cutoff`, `role`, `seniorOnly`, `total`, `fetched`, `founders` (people kept), `bySource`,
  `byStatus`, `byLevel` (counts), `people` (each `{id, name, headline, photo, profile, location, from, level, now,
  senior}`, longest tenure first), `overlaps` (each `{a, b, kind, what, years}`), `droppedCount`, `droppedWhy`,
  `spent`, `maxCredits`, `stopped`, `complete`
- `title`, `subtitle` (the pool in plain words), `moreLine` ("58 in the full list: 26 still in stealth, 32 with a
  named company"), `notes`
- `featured`: up to 4 of the people, each with `fromLine` (prior title) and `nowLine` (the new role), `sources`,
  and optionally `display` (the name to show) and `with` (a co-founder's name)

Then:

```bash
python3 scripts/render.py result.json stealth-founders.png
```

One row per person: face, name and prior title, the company they left with its logo, and the new role in the
accent colour. Open the PNG at about 750px wide before sending it.

## 4 · Report

The image, then:

1. How many, from which sources, how many in stealth vs. a named company.
2. The overlaps, in one line each, with the evidence (same new company, or employer and years). Name people
   only to the user, in chat, never on a shared image.
3. What was removed, with counts.

End with `Used N credits.`, N being `spent` (the sum of `credits.spent_this_call`). Never call someone a founder the
data does not show, and never guess what a stealth company does: say "stealth".

## Errors

- 402, `stopped: "out_of_credits"`: stop, give the people checked so far and what it spent.
- 403 on people search itself, `stopped: "no_access"`: say so in one line: "People search isn't on your plan, so
  I can't run this. Ask your Crustdata contact to enable it." A 403 that names one field instead: drop that field,
  re-run once, carry on, and say which field was unavailable.
- `total` is 0: say so and suggest a longer window, a broader role or more sources.
- A source with no matches: say it plainly; it is a finding, not an error.

## Example

A live run: senior people who left OpenAI, Anthropic or
Google DeepMind in the last 12 months. 347 matched, 58 passed the checks: 26 still in stealth, 32 with a named
company, and 3 pairs co-founding the same new company. Shown, each checked in the press: Andrew Dai (Elorian),
Kevin Weil (Warp Sciences), Thore Graepel (Metis Reasoning) and Junhyuk Oh (Ineffable Intelligence). Removed: 77
not senior, 77 with an older founder title, 48 who took another job, 33 now investor, advisor or founding engineer,
31 still at a source company, 21 with no matching exit, 2 assistant titles. 10.44 credits.
