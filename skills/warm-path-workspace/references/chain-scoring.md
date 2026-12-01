# Warm-path chains: scoring, and resolving the people in the middle

## The score

`build_workspace.py` computes this; use it to explain a ranking.

**Seniority rank** from the connection's title, 1 to 5:

| Rank | Signals in title |
|---|---|
| 5 | founder, chief/CxO, EVP, president |
| 4 | VP, SVP, head of, global head |
| 3 | director, principal, staff, distinguished |
| 2 | manager, senior, lead, architect |
| 1 | everything else (IC, intern, analyst, coordinator) |

**Function** from the title: People, Exec, GTM, Product, Data, Engineering, Other, checked in
that order ("VP People Engineering" reads as People).

**Cross-function penalty** (extra hops into the buyer's org): People 0, Exec 0, GTM 1,
Product 1, Data 2, Engineering 2, Other 2.

**Hops** = `(5 - rank) + penalty`, clamped to 1-5. A connection inside a small acquired unit
the decision maker also belongs to gets a shorter path.

**Strength** = `100 - (hops - 1) x 20`, then `+15` if same unit, `+8` if in the People org.
Tiers: strong >= 75, medium >= 45, weak below.

## Three kinds of route, best first

1. **Zero hop**: the connection is a stakeholder (matched on LinkedIn URL, then name). Strength 100.
2. **Date-verified shared history**: the connection and a stakeholder overlapped at the same
   employer, from `careers.json` and the stakeholder's `career[]`. Strength 95, with the overlap
   window in the chain note. Same-employer pairs with no overlap become dead ends in `gaps`.
   Employers match on `crustdata_company_id`, else the exact name; the account itself never
   counts.
3. **Org-layer bridge**: everyone else, through a named leader (below).

## Resolving the named intermediaries

Reporting lines are not in the data: never invent a manager. Name a real person in the org
layer the referral must cross. Resolve per (account, function), not per connection. For each
function present in the bench, `crustdata_people_search_db_v2`:

```json
{
  "filters": {"op": "and", "conditions": [
    {"field": "experience.employment_details.current.company_id", "type": "=", "value": 631625},
    {"field": "experience.employment_details.current.seniority_level", "type": "in", "value": ["CXO", "Vice President", "Director"]},
    {"field": "experience.employment_details.current.title", "type": "[.]", "value": "Engineering"}
  ]},
  "fields": [
    "basic_profile.name",
    "experience.employment_details.current.title",
    "experience.employment_details.current.crustdata_company_id",
    "experience.employment_details.current.seniority_level",
    "social_handles.professional_network_identifier.profile_url"
  ],
  "format": "json",
  "limit": 5
}
```

Keep only entries at the target company, skip investors and board members, and pick the most
senior credible title:

```jsonc
{
  "Acme": {
    "Engineering": [{"name": "...", "title": "VP, Platform Engineering",
                     "linkedin_url": "...",
                     "basis": "most senior Engineering leader at Acme (people search, seniority Vice President)"}],
    "GTM": [{...}]
  }
}
```

Write that to `intermediaries.json`. The builder attaches the first entry per function to that
function's bridge node: `connection -> named leader (their title) -> decision maker`.

**Always fill `basis`** with how the person was found and why they qualify. Never assert a
reporting relationship. If a function returns nothing credible, leave it out: the bridge falls
back to the generic label ("Engineering org").
