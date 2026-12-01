# Org Chart Playbook (account-research mode 2)

Output: one standalone HTML file with a real tree: CEO at top, leaders below, each leader's people nested under them. Every card has photo, name, clean title, profile link. Never an inline widget.

Read `config/gtm-config.md` for what the user sells (picks the default department), if present.

## Step 1: Identify, then one company call

- `crustdata_company_identify_v2` (one identifier type) → top `confidence_score` match's `crustdata_company_id`, `basic_info.logo_permalink` (for the top bar) and `basic_info.employee_count_range`.
- `crustdata_company_enrich_v2`. Include the `people.*` paths only if `employee_count_range` is `201-500` or smaller; on bigger companies that group is hundreds of noisy entries (subsidiary execs, assistants, fake "CEO" profiles), so drop those paths and find the top in Step 3. Ask for these sub-groups, not the whole `people` group, which returns full profiles (~15k characters per person).

  ```json
  {
    "crustdata_company_ids": [1985131],
    "fields": [
      "headcount.total",
      "headcount.by_role_absolute",
      "people.founders.basic_profile",
      "people.cxos.basic_profile",
      "people.cxos.social_handles",
      "people.decision_makers.basic_profile",
      "people.decision_makers.social_handles",
      "people.decision_makers.experience.employment_details.current"
    ]
  }
  ```

  - `headcount.total` sets the size branch (not `employee_count_range`, which lags). It includes investors and advisors, so it runs high. If the user states a size, use the user's branch and mention both numbers. If the people you can verify then far exceed the branch, ask for scope as in the big branch.
  - `headcount.by_role_absolute`: departments with head counts, for Step 2.
  - `people.cxos` / `founders` → the root; `people.decision_makers` → the first layer. These are candidates: dedupe by name, drop entries with no title at the target, keep only people Step 3's people search also returns.
  - Nested-profile schema differs from people search: employer is `experience.employment_details.current[].employer_company_id` (list of id strings, `["1985131"]`), title is `employee_title`. Take the title from the entry containing the target id; `basic_profile.current_title` can be a side role.
- Optional, big companies: one `crustdata_web_search_v2` query (`site:` the company domain) on how it's run (flat? title-inflated?). Otherwise calibrate from the titles.

## Step 2: Scope and depth

- **Small (≤ ~50):** map the whole company, no questions.
- **Big:** show the departments from `headcount.by_role_absolute` with counts and ask which one (default: the one the user sells into), or offer the exec layer. Ask depth: exec-only / through managers / deep.

## Step 3: People and structure

1. **The top.** Small company: the confirmed Step 1 `cxos` / `founders` / `decision_makers`. Big company: the `CXO` and `Vice President` rows from the search below, with the CEO checked against the company's leadership page. Never rank by connection or follower count.
2. **The people search** (always run it: for a big company it is where the executives come from). `crustdata_people_search_db_v2`; estimate cost from `crustdata_credit_costs` and state it first. Depth sets the seniority filter: exec-only → `CXO`, `Vice President`, `Owner / Partner`; through managers → also `Director` and `Experienced Manager`; deep, or a small company → no seniority filter.

   ```json
   {
     "filters": {"op": "and", "conditions": [
       {"field": "experience.employment_details.current.company_id", "type": "=", "value": 1985131},
       {"field": "experience.employment_details.current.seniority_level", "type": "in", "value": ["CXO", "Vice President", "Director", "Owner / Partner"]}
     ]},
     "fields": [
       "basic_profile.name",
       "basic_profile.headline",
       "basic_profile.profile_picture_permalink",
       "experience.employment_details.current.title",
       "experience.employment_details.current.crustdata_company_id",
       "experience.employment_details.current.seniority_level",
       "social_handles.professional_network_identifier.profile_url"
     ],
     "format": "json",
     "limit": 100
   }
   ```

   - Page with `next_cursor`. Investors' `current` arrays hold many side roles, so 100 rows can pass 50k characters; page at 50 if results can't spill to a file.
   - `professional_network.connections` in `fields` helps curation (bills `professional_network`). On 403, drop it and re-run.
   - Investors, board members and advisors come back as current (some `Entry Level`), and `seniority_level` mislabels some staff (Chief of Staff as `CXO`). Read every title.
3. **Reporting lines.** Crustdata has none. Infer from title scope (Step 4) and public sources (leadership page, annual report, articles), and label inferred lines as inferred. The Org (`theorg.com/org/<company>`) is optional: its logged-out page shows placeholder people before "Log in or sign up to view org chart". Never chart a name from it that Crustdata doesn't confirm.
4. **Merge** by normalized name. Title = the `current` entry whose `crustdata_company_id` is the target.

## Step 4: Curate

- Read every title yourself; never keyword-regex. Hand-place each person.
- Nest by scope: Group/Global > region > country > sub-team ("Head of Retail Credit Risk" sits under "Group Head of Risk - Credit").
- Clean titles by hand ("CISO - Gerente Senior de Seguridad de la Información" → "CISO").
- Use only titles at the target company; ignore side, advisory and board roles elsewhere.
- Drop: investors, advisors, board members; placeholder headlines ("--", "."); obvious geography/role mismatches; vague titles you can't place ("Director", bare "Partner"); profiles under 100 connections. For a noisy big-company pull, add `{"field": "professional_network.connections", "type": "=>", "value": 100}` to the filters (bills `professional_network`; on 403, drop it and curate by hand).
- People whose manager the titles don't show go in one labeled group card under their function head ("Engineers, team not public"), never under a guessed manager. A function with no head gets its group card directly under the CEO ("Design, no public head"). Bare function titles ("GTM") go in their function's group card.
- A stale headline (another employer) loses to the `current` entry at the target.
- Big company: aim for the ~50-80 leaders you can verify. Smaller and correct beats big and messy.

## Step 5: Render

Write a small Python script that holds the curated tree as data and emits the HTML (no shell: write the HTML directly).
- Layout: CEO card → connector → horizontal rail → department-lead cards → each leader's people stacked beneath, connected.
- Top bar: company logo + title; on the right, the Crustdata lockup (uppercase "Powered by" + wordmark from `assets/`, `crustdata-logo-light.png` on a light chart, `crustdata-logo-dark.png` on dark, ~17px, links to crustdata.com).
- Every image (logo, wordmark, photos) base64-inlined; photos downscaled to ~100px first (full size blows past the 16 MB artifact limit). Never remote `<img src>`: the CDN's `binary/octet-stream` renders blank. `onerror` → initials fallback.
- Fit-to-width on load, +/- and Fit buttons, thin gray connectors, white cards, one accent on the root. No rainbow columns, headcount badges or clutter.
- Nothing hidden: wrap long titles, grow cards, scroll wide trees in their own container. If people are left out, say so on the page ("showing the 62 leaders we could verify").

## Step 6: Self-review (mandatory)

- **Shell available**: screenshot with headless Chrome (macOS `/Applications/Google Chrome.app/Contents/MacOS/Google Chrome`; Linux `google-chrome` or `chromium`), read it, then open the file for the user (`open` / `xdg-open`):
  ```
  <chrome-binary> --headless --disable-gpu \
    --screenshot=shot.png --window-size=1680,1050 --hide-scrollbars "file:///…/chart.html"
  ```
- **No shell** (Claude.ai / Desktop): render it in the preview/artifact view and inspect there.

Check: no truncated titles, no overlap, reads top-down, photos loaded, nothing off-screen. Fix and re-check before handing over.

Then offer contacts for the people on the chart and a watch on the company, priced (SKILL.md, **Next steps**).
