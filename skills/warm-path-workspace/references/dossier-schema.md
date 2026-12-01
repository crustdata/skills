# Dossier schema (one per account)

`build_workspace.py` reads one dossier JSON per account and injects it into the template.
Write one file per account to `<WORK>/<slug>/dossier.json`.

Required: `account.name` and `stakeholders`; other keys are optional. Fill `priorities`,
`opener` and `linkedin_summary` wherever the evidence supports them.

## Top level

```jsonc
{
  "meta": {
    "generated_at": "2026-07-23",
    "seller": {"name": "Acme", "domain": "acme.com"},
    "product_one_liner": "what you sell, one sentence",
    "deal_stage": "Prospecting",
    "run_id": "..."
  },
  "account": { ... },
  "stakeholders": [ ... ],
  "signals": [ ... ],
  "plays": [ ... ],
  "gaps": ["what you could not verify"]
}
```

Do **not** hand-write `graph` or `warm_paths` - `build_workspace.py` computes both from the
connections file and overwrites whatever is there.

## `account`

```jsonc
{
  "name": "Acme", "domain": "acme.com", "linkedin_url": "...", "logo_url": "data:image/jpeg;base64,...",
  "one_liner": "...", "industry": "...", "hq": "...", "founded": 1999,
  "headcount": 12000, "headcount_range": "10001+", "headcount_growth_pct_12mo": 4.2,
  "estimated_revenue": null, "total_funding_usd": null,
  "last_round": {"type": "Series F", "date": "2025-03-01"},
  "investors": ["..."], "stock_symbol": "ACME", "competitors": ["..."],
  "brief": "3-4 sentences: what they do, scale, what is changing, why now",
  "brief_evidence": [{"source": "crustdata_company_enrich_v2", "detail": "headcount 12,000, +4.2% yoy"}],
  "hiring_signal": {
    "open_roles_total": 812,
    "by_function": [{"function": "Engineering", "count": 401}],
    "surge_note": "one line on what the hiring mix implies",
    "surge_evidence": [{"source": "crustdata_job_search group_by, last 90 days", "detail": "..."}],
    "notable_roles": [{"title": "...", "location": "...", "url": "..."}]
  },
  "recent_activity": [{"date": "2026-07-01", "type": "news|post", "title": "...", "url": "..."}]
}
```

## `stakeholders[]`

One per buying-group member. `id` is referenced by the graph, so keep it stable.

```jsonc
{
  "id": "s1",
  "name": "...", "title": "...", "linkedin_url": "...",
  "seniority": "Director", "function": "Talent Acquisition",
  "tenure_years": 2.7, "location": "...",
  "entity": "Acme",              // sub-brand/acquired unit if they sit in one; enables same-unit routing
  "deal_role": "Economic Buyer", // Economic Buyer | Champion | Technical Buyer | Influencer | Blocker | End User | Unknown
  "engagement": "Not contacted", // Not contacted | Cold | Engaged | Champion | Detractor
  "influence": 4,                // 1-5
  "email": null,                 // filled only after the opt-in contact step (Phase 8)
  "phone": null, "twitter_handle": null,
  "photo_url": "data:image/jpeg;base64,...",   // see "Logos and photos are free" below

  "summary": "who they are and why they matter to this deal",
  "summary_evidence": [{"source": "crustdata_people_enrich_v2", "detail": "..."}],
  "linkedin_summary": "a paragraph synthesising the post read - the headline output",
  "priorities":       [{"text": "...", "evidence": [{"source": "post 2026-05-02", "detail": "..."}]}],
  "talking_points":   [{"text": "...", "evidence": [...]}],
  "likely_objections":[{"text": "...", "evidence": [...]}],
  "buying_signals":   [{"text": "...", "evidence": [...]}],
  "opener": "one or two sentences that paraphrase something real they said or own",
  "opener_evidence": {"source": "post 2026-05-02", "detail": "..."},
  "posting_themes": [{"theme": "...", "weight": 0.35, "example": "..."}],
  "notable_posts": [{"date": "...", "excerpt": "...", "url": "...",
                     "signal": "buying_intent|hiring|thought_leadership|job_change|personal"}],
  "career": [{"company": "...", "crustdata_company_id": 12345, "title": "...", "start": "2021-01-01", "end": null}],
  "education": [{"school": "...", "degree": "...", "field": "..."}],
  "posts_analyzed": 10,
  "data_sources": ["crustdata_people_enrich_v2", "posts:10, newest 2026-09-12"],
  "gaps": ["what was thin or unverified for this person"]
}
```

### Logos and photos

- **Account logo**: `basic_info.logo_permalink`, from `crustdata_company_identify_v2` (free).
- **Stakeholder photo**: `basic_profile.profile_picture_permalink`, from the people search and
  profile enrich.

Write both as base64 data-URIs (`data:image/jpeg;base64,...`) into `logo_url` / `photo_url`,
never remote URLs. Omit the field when there is no image (the renderer shows a monogram).

### The evidence convention

`priorities`, `talking_points`, `likely_objections`, `buying_signals` are `{text, evidence}`
objects; `summary` and `opener` get sibling `summary_evidence` / `opener_evidence`. Evidence
is a string, a list of strings, or a list of `{source, detail}`. The renderer turns these
into an "evidence" dropdown next to each claim.

A claim with no evidence is dropped (and noted in `gaps`).

## `signals[]` and `plays[]`

```jsonc
"signals": [{"date": "2026-07-01", "type": "hiring|intent|job_change|funding|news|post",
             "text": "...", "severity": "high|medium|low",
             "stakeholder_id": "s3", "evidence": [...]}]

"plays":   [{"title": "...", "why": "cite the signal or gap", "action": "who, via which path, with what angle",
             "priority": "high|medium|low", "evidence": [...]}]
```

Each play names the connection and the decision maker.
