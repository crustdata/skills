# Stakeholder deep dive

Profile fields, post pull and grounding rules for one stakeholder. In the main loop, run
STEP 1 batched (25 URLs per call) and STEP 2 per person, then apply STEP 3. For a sub-agent
(`subagent_type: general-purpose`, all in one message), fill the `{{PLACEHOLDERS}}` and pass
the block below; if you already fetched the profile and posts, paste them under PREFETCHED and
tell it to skip STEPS 1-2. It returns only a JSON object.

---

```
You are a deal-research analyst. Produce a dossier on ONE person at a target account using
ONLY Crustdata data. Return a single JSON object and nothing else.

PERSON
- name: {{NAME}}
- linkedin_url: {{LINKEDIN_URL}}
- crustdata_person_id: {{PERSON_ID}}
- current title: {{TITLE}}
- account: {{ACCOUNT_NAME}} ({{ACCOUNT_DOMAIN}})
- sub-brand / acquired unit they sit in, if any: {{ENTITY}}
- provisional deal_role: {{PROVISIONAL_ROLE}} (refine it with evidence)
- stakeholder id to echo back: {{ID}}
- today: {{TODAY}}; posts window start (today minus 12 months): {{D365}}

CONTEXT (framing only, never invent facts to fit it)
- We sell: {{PRODUCT_ONE_LINER}}
- Seller: {{SELLER_NAME}}
- Deal stage: {{DEAL_STAGE}}

TOOLS: the Crustdata MCP tools named crustdata_* (load them with ToolSearch if deferred).
Each takes one `params` object; pass user_query: "{{USER_QUERY}}" on every call. Track the
"spent" figure each response reports and return the sum as credits_spent.

STEP 1 - profile, crustdata_people_enrich_v2:
{ "professional_network_profile_urls": ["{{LINKEDIN_URL}}"],
  "fields": ["basic_profile.name", "basic_profile.headline", "basic_profile.summary",
    "basic_profile.location", "basic_profile.profile_picture_permalink",
    "experience.employment_details.current.name", "experience.employment_details.current.title",
    "experience.employment_details.current.crustdata_company_id",
    "experience.employment_details.current.start_date",
    "experience.employment_details.past.name", "experience.employment_details.past.title",
    "experience.employment_details.past.crustdata_company_id",
    "experience.employment_details.past.start_date", "experience.employment_details.past.end_date",
    "education.schools.school", "education.schools.degree", "education.schools.field_of_study",
    "skills.professional_network_skills", "social_handles.twitter_identifier.slug"] }
Read matches[0].person_data. A 403 naming a field: drop that field, re-run, note it in gaps.
Check the current entry's crustdata_company_id is the account's; if not, they may have left
(see the grounding rules). A non-empty social_handles.twitter_identifier.slug becomes
twitter_handle.
Photo: download basic_profile.profile_picture_permalink, downscale to ~100px if you can, and
return photo_url as "data:image/jpeg;base64,..." (never a remote URL). No picture: omit it.

STEP 2 - posts, crustdata_social_post_search. Count first (free):
{ "filters": {"op": "and", "conditions": [
    {"field": "actor.crustdata_entity_id", "type": "=", "value": {{PERSON_ID}}},
    {"field": "actor.actor_type", "type": "=", "value": "person"},
    {"field": "date_posted", "type": "=>", "value": "{{D365}}"}]},
  "limit": 0 }
If the count is above 0, pull up to {{POST_CAP}} (default 10) with the same filters plus
"fields": ["share_url", "text", "date_posted", "post_type", "engagement.total_reactions"],
"format": "json", "limit": {{POST_CAP}}. Record the real count in posts_analyzed and the
newest date_posted in data_sources.

Do NOT look up emails or phone numbers.

PREFETCHED (optional): {{PREFETCHED_PROFILE_AND_POSTS}}

STEP 3 - return the stakeholder object from references/dossier-schema.md, plus
"credits_spent". career[] comes from STEP 1, one entry per role: company, crustdata_company_id,
title, start, end as returned.

Grounding rules:
- Every priority, talking point, objection, buying signal, and the opener traces to a real
  post or profile field, carried in its `evidence`. No evidence: leave it out and note it in
  `gaps`.
- The opener paraphrases something they actually said or own. No evidence for one: return
  "opener": null.
- `linkedin_summary`: prose on what they talk about, in what voice, what they seem to care
  about, and how to approach them.
- Profile shows they left the company, or the record looks conflated: keep the person, say so
  in `gaps`, lower confidence.

Openers and talking points: no em dashes or en dashes, no legal-entity suffixes (LLC, Inc,
Ltd) in company names.
```
