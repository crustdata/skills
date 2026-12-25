---
name: contact-finder
display-name: Contact Finder
category: recruiting
icon: contact-round
summary: "Business email, personal email and phone for a list of candidates, priced before you spend and capped."
sample-prompts:
  - "Find business emails for Patrick Collison @ Stripe and Ivan Zhao @ Notion."
  - "What would business emails cost for John Collison @ Stripe and Akshay Kothari @ Notion? Ask before spending."
  - "Business emails only for linkedin.com/in/patrickcollison and linkedin.com/in/ivanhzhao, then tell me what it cost."
description: >
  Contact finder and candidate contact enrichment for recruiters: a list of people in (LinkedIn profile URLs or
  "Name @ Company"), their business email, personal email and phone number out, each marked found, not found or
  invalid, with the cost per person and a contact sheet image with faces and company logos. Prices the lookup
  first from the account's own rates (billed per channel, per matched person), asks which channels to pay for,
  defaults to business email only, and stops hard at maxCredits. Use for "get contact details", "find candidate
  emails", "personal email and phone", "how do I reach these candidates", "email lookup for a shortlist",
  "phone number for this LinkedIn profile", "contact info for my pipeline".
---

# Contact Finder

Input: up to 25 people, as profile URLs or `Name @ Company`. Output: a contact sheet PNG, the contacts as a table,
and one line saying what it cost.

Contact lookups are the expensive step, so this skill always prices first and asks.

## Tool dependencies

The Crustdata MCP at `https://mcp.crustdata.com/mcp` (tools mode). Tools: `crustdata_account_endpoints_v2`
(free), `crustdata_people_contact_enrich`, `crustdata_get_batch` (free), `crustdata_people_search_db_v2`,
`crustdata_people_enrich_v2`, and
`crustdata_credit_costs` and `crustdata_credits_check` (free, no params) for the rates and the balance. Every call
puts its arguments inside `params`; searches also pass `format: "json"` and `truncate: false`. Each answer carries
`credits.spent_this_call` (or a `_credits: spent X this call` footer): add them up as `spent`. Python 3 and Chrome,
Chromium or Playwright for `scripts/render.py`; without a browser the contact sheet comes out as a self-contained
HTML file.

- Pass `user_query` (the user's request, verbatim) on every call that accepts it.
- At the start of each run, call `crustdata_credit_costs` once for this account's rates. Never quote prices from
  memory. Contacts bill per matched person, per channel returned, at that channel's rate (unmatched people are
  free; `verified: true` adds its own rate per matched person). People search bills a rate per result plus the
  premium groups it filters on or returns (`professional_network` here), once for filtering and again for
  returning; `perPerson` is that sum. `<enrich rate>` is the `crustdata_people_enrich_v2` per-profile rate.
- 429: wait and retry once. 5xx: retry once, then report the gap. 403s and 402s: see "No access".

The `fields` value per channel: business `business_emails`, personal `personal_emails`, phone `phone_numbers`.
Name only the channels wanted: each one is billed.

## No access (plan-gated contact data)

- Contact enrichment not on the plan at all (neither `/batch/person/contact/enrich` nor `/person/contact/enrich`
  returns `status: "enabled"`): stop with `stopped: "no_access"` and spend nothing more. Say: "Contact enrichment
  isn't on your plan, so nothing was looked up. Ask your Crustdata contact to enable contact data."
- One channel off the plan (for example phone): drop it up front and name it in `unavailable`; the other channels
  run as normal. The image marks it "Not on plan".
- A 403 during the fetch that names a gated field: drop only that field (add its channel to `unavailable`),
  re-run the call once, carry on, tell the user, and don't ask for it again this session. Any other 403 from
  `crustdata_people_contact_enrich`: `stopped: "no_access"`, keep everyone already looked up.
- Out of credits (402): stop (`stopped: "out_of_credits"`) and give what was found so far with `spent`.

## 1 · Estimate (only `Name @ Company` searches are billed here)

1. **The plan** (free), two calls in parallel: `crustdata_account_endpoints_v2` with
   `{path: "/batch/person/contact/enrich", user_query: "<the user's request>"}` and with
   `{path: "/person/contact/enrich", include_fields: true, user_query: "<the user's request>"}`. Neither
   `status: "enabled"`: stop with the no-access line. A wanted channel's field in the sync endpoint's
   `fields.disabled`: drop it and name it in `unavailable`.
2. **Profile URLs**: normalise each to `https://www.linkedin.com/in/<handle>`. Nothing is looked up for them yet:
   the contact call in step 2 matches them and returns their ids.
3. **`Name @ Company`** (`perPerson` per hit), one call each: `crustdata_people_search_db_v2` with `limit: 2`, the
   profile fields below, and an `and` of `basic_profile.name = <name>`,
   `experience.employment_details.current.company_name (.) <company>` (when given),
   `assessment.authenticity.tier =< 1` and `professional_network.connections => 100`. One hit, or a company was
   given: take the first. Several hits and no company: ambiguous, list it in `not_matched` and ask for the URL;
   never guess. The profile fields:

   ```json
   ["crustdata_person_id", "basic_profile.name", "basic_profile.current_title",
    "basic_profile.profile_picture_permalink", "basic_profile.location.city",
    "social_handles.professional_network_identifier.profile_url", "contact.has_business_email",
    "experience.employment_details.current.name", "experience.employment_details.current.title",
    "experience.employment_details.current.crustdata_company_id",
    "experience.employment_details.current.company_profile_picture_permalink",
    "experience.employment_details.current.is_default"]
   ```

   Title, company and logo come from the `is_default: true` current job, else the first (title falls back to
   `current_title`). A person without a logo borrows one from another person at the same company.
4. **Estimate** per person, from the channel rates on the rate card: the worst case counts every wanted channel.
   For a person found by name, the likely case skips the business email when `has_business_email` is false (a
   `false` profile still returns an email now and then). A profile URL has no profile yet, so it gets the worst
   case only, plus `<enrich rate>` for its name, title and photo.

Then ask, in one short message, unless the prompt already named the channels and a budget:

> 5 people. Billed per matched person, per channel: business email <rate>, personal email <rate>, phone <rate>.
> Business only: up to 5 × <business rate> = <estimate> credits. All three: up to 5 × <sum of the three rates>.
> Which do you want, and what is the most you want to spend?

When some people were found by name, add how many of them have a business email on file. Mention any
`unavailable` channel. Default to business only when the user does not say, and to `maxCredits: 10`. If the
estimate is over half the balance (`account.credits` from `crustdata_credits_check`), say so.

## 2 · Fetch

1. **Who goes in.** Go in list order. A person goes in only if their worst case still fits under `maxCredits` with
   what is already spent on contacts. Everyone after the cap goes in `skipped` and `complete` is false: say so.
2. **Contacts, one call** (paid): `crustdata_people_contact_enrich` with
   `{"professional_network_profile_urls": [...], "fields": [<wanted channels>], "user_query": "<the user's
   request>"}`. The URLs are the profile URLs given plus the profile URL of everyone found by name. It can take a
   few minutes. If it comes back still running, follow its message and fetch the results with
   `crustdata_get_batch` and the `batch_id` it gives. Never call it again for the same people: that bills them
   twice. Each row of `results[]` has `matched_on` (the URL sent), `match_status`, `crustdata_person_id`,
   `business_emails[]` and `personal_emails[]` (`{email, status}`), and `phone_numbers[]` (plain strings, status
   `unknown`). `not_found` goes in `not_matched` (free). `redacted` was removed at the person's request: leave it
   out and say so.
3. **Profiles for the URLs** (`<enrich rate>` each): one `crustdata_people_enrich_v2` call on the `matched_on` URLs,
   with the profile fields from step 1 minus `contact.has_business_email` (enrich rejects it), for as many as fit
   under `maxCredits`. Match rows back on the handle after `/in/`. A person not looked up or not returned keeps the
   URL and initials.

Show every email as returned, with its status. An email with `status: "invalid"` is shown with that status but
does not count as found. Never drop an email because its domain differs from the person's current employer; you
may note it. Billing is per channel returned, whatever its status. Use `credits.spent_this_call` (or the
`_credits` footer) for the real spend. `spent` is the contact credits plus the search and profile credits.

## 3 · Render

Save the result as `result.json` with these keys:

- `step: "fetch"`, `want` (e.g. `["business", "personal"]`), `unavailable`, `stopped`, `message`, `maxCredits`,
  `total`, `fetched`, `complete`, `skipped` (names), `not_matched` (inputs), `found: {business, personal, phone}`
  (counts, `null` for channels not asked), `spent`, `contact_credits`, `search_credits` (search and enrich)
- `people`: each `{name, title, company, logo, photo, city, url, result}`, where `result` is `{business, personal,
  phone}`, each a list of `{value, status}` (or `null` when not asked), and `result` is `null` for skipped people

Then:

```bash
python3 scripts/render.py result.json contacts.png
```

One row per person: face, name, "role · company", then each requested channel as plain text, the address on the
employer's own domain first. Every image is inlined, so the HTML stands
alone. The image masks every value (`p•••@datadoghq.com`) because it gets shared; give the full values as a table
in the reply. In a live run a missing value reads "Not found", a gated channel "Not on plan", and a missing photo
falls back to initials.

Only if you produce this rendered image: it carries the "Data by Crustdata" mark in its footer. Chat answers and
data files stay unbranded, and nothing is rendered just to carry the mark.

## 4 · Report

The image, the table of full contacts, then one line: `Found 5 business emails and 5 personal emails for 5
people. Used N credits.`, N being `spent`.

## Example

`examples/staff-engineers.json` and `.png` (surnames cut to an initial, values masked): five staff engineers at
Stripe, Datadog, Airbnb, Shopify and Atlassian, given as "Name @ Company", business and personal email, cap 15.
Business email found for 5 of 5, all on the employer's domain; personal email for 5 of 5. Used 15.3 credits.
