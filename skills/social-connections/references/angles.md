# deriving the angle set

No fixed list: build 6-10 angles from the target's career, each independently checkable
and producing rows the others would not.

## the four families

**1. employment overlap**: one angle per significant employer, split by team or role
when a tenure is long ("Acme payments 2014-2016" and "Acme platform 2016-2019" are
separate angles). At a big company, gate on function + window:

    {"op": "and", "conditions": [
      {"field": "experience.employment_details.company_id", "type": "=", "value": <id>},
      {"field": "experience.employment_details.function_category", "type": "in",
       "value": [<values from crustdata_autocomplete_person_v2>]}]}

`experience.employment_details.*` covers current and past jobs. Return the employment
entries and compute window overlap in the script.

**2. education and research**: one angle per school, plus lab/advisor/co-authors for an
academic. Verify co-authors and co-inventors with `crustdata_web_search_v2`
(`sources: ["scholar-articles"]` or `["web"]`) and a name-collision check. Never run a
bare school cohort: `and` an `education.schools.school` condition with an
`experience.employment_details.past.company_id` condition (same school, later a shared
employer).

**3. first-party engagement**: always one dedicated agent.

| part | how | strength |
|---|---|---|
| people whose posts tag the target | `crustdata_social_post_search` on `mentions.person_id` = target id, `actor.actor_type` = person | medium if the post tags 5 people or fewer, else weak; strong for 2+ posts or a named shared event |
| people who commented on the target's posts | `crustdata_social_posts_v2` by `social_post_url` on the target's top posts, `fields: ["comments"]` (live, opt-in) | medium for one comment, strong for 2+ or a personal tie |
| people whose posts the target commented on | `crustdata_social_post_search` on `comments.crustdata_entity_id` = target id, `comments.actor_type` = person | strong |
| people whose posts the target reacted to | same, on `reactors.*` | medium |

Company pages that tag the target: record the employer, not a row.

**4. web footprint**: co-panelists, press naming individuals, deal counterparties,
patents, board/advisory rosters, alumni pages. Always include it.

Incomplete profiles: when an exec's early career is missing (first job starts late, one
long current role), recover it with a web search, resolve each employer, and build
angles from it. With no past jobs (a long-tenure founder), split the current employer
by window (early team vs later leadership) and find co-founders, investors and board on
the web, then verify each name by people search or enrich.

## shaping by career type

| target shape | angles that pay | angles that waste calls |
|---|---|---|
| engineer / researcher | team-level employment, lab + co-authors, patents | broad school cohorts, company-wide employer pulls |
| recruiter / talent | req cohorts, hiring-manager orgs, vendor + agency account teams, sister brands after renames | function filters (recruiting titles are inconsistent) |
| exec / founder | leadership peers, board, investors, deal counterparties, press | IC-level headcount at any employer |
| sales / GTM | account teams, partner orgs, customer-side counterparties | engineering orgs at the same employer |
| academic | co-authors, lab alumni, program committees, cohort | employer angles generally |

Exec targets: `function_category` is usually empty. A leadership peer (C-suite or EVP,
same company, overlapping window) and a board co-member (same board, overlapping window)
are strong. Board titles: `[.]` on "Board of Directors", "Board Member", "Director" with
seniority `Owner / Partner` or `CXO`, never `(.)` "board". Keep a profile claiming an
exec title only if a second angle or the web confirms it.

## sizing

Count every angle's pool before launching (people search `limit: 1` with
`fields: ["crustdata_person_id"]`; post search `limit: 0`). Over ~2,000: add function,
window or location, and log what you narrowed. For a right-sized pool past a few pages,
use `crustdata_run_batch` with `tool: "person_search"` instead of cursor paging.

## company ids

Resolve every employer to a `crustdata_company_id` in the main loop with
`crustdata_company_identify_v2` and hand it to the agents. Positions with
`crustdata_company_id` null or 0 are invisible to id filters: when someone you expect is
missing, look them up by url.
