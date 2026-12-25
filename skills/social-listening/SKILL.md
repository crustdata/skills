---
name: social-listening
display-name: Social Listening
category: sales-gtm
icon: megaphone
summary: "Give it a topic and see who posts about it on LinkedIn, the most engaged voices and the themes they raise."
sample-prompts:
  - "Who is posting about data enrichment on LinkedIn? Show me the most engaged voices and the themes."
  - "Find people talking about Clay alternatives in the last 3 months, keep it under 10 credits"
  - "Social listening on 'AI SDR': top voices, their titles and companies, and what they complain about"
description: >
  A topic or keyword in, a social listening report out. Searches professional network (LinkedIn) posts that
  mention the topic, keeps the ones that are really about it, and shows the most engaged authors with their
  face, title, company, follower count, reactions and comments, plus the themes people raise and how many
  posts raise each. Use for social listening, finding influencers or creators in a niche, finding thought
  leaders to partner with or sponsor, seeing what buyers say about a category or a competitor, content research,
  voice-of-customer, who is talking about my product, brand mentions, topic monitoring, and building a list of
  people to engage with before a launch.
---

# Social Listening

Input: a topic or keyword ("data enrichment", "Clay alternative", "AI SDR"). Output: a PNG with the most engaged
voices, the numbers behind it, and three short lines of findings with the themes.

## Tool dependencies

Crustdata MCP at `https://mcp.crustdata.com/mcp` (tools mode): `crustdata_credit_costs`,
`crustdata_social_post_search`, `crustdata_people_enrich_v2`. Every call puts its arguments inside `params` and
passes `format: "json"`. `crustdata_credit_costs` and `crustdata_credits_check` take no params.

- Pass `user_query` (the user's request, verbatim) on every call that accepts it.
- At the start of each run, call `crustdata_credit_costs` once (free) for this account's rates; never quote prices
  from memory. Estimates below are "rate × rows (+ premium groups)": the tool's per-result rate times the rows, plus
  any premium group the call filters on or returns, as the rate card prices them.
- `spent` is the sum of `credits.spent_this_call` from each response (or the `_credits: spent X this call` footer).
  Never a formula. Counts with `limit: 0`, aggregations and empty results are free.

A local Chrome, Chromium or Playwright for the
PNG (optional).

`FILTERS` below is `{op: "and", conditions: [...]}` of `{field: "text", type: "[.]", value: <topic>}`,
`{field: "date_posted", type: "=>", value: <today minus days, YYYY-MM-DD>}`, `{field: "post_type", type: "=",
value: "original"}` and, unless the user wants company pages too (`includeCompanies`), `{field:
"actor.actor_type", type: "=", value: "person"}`. `days` defaults to 180.

## 1 · Count first (free), then ask

`crustdata_social_post_search` with `{filters: FILTERS, limit: 0, user_query: "<the user's request>"}`. It is free.
`total_count` is `total`. The plan is `min(total, maxPosts)` posts. From `crustdata_credit_costs`, `R` is the
post-search rate per post and `E` the `crustdata_people_enrich_v2` per-profile rate. `n` is the smaller of 8 and
floor(maxCredits / 2 / E), and `A` is `E × n`. The estimate is `R × plan + A`.

Posts are billed per post, so this skill reads only the most-liked posts, not all of them. Tell the user in
one message, and wait for the answer:

> 1,899 posts mention "data enrichment" in the last 6 months. I'll read the 30 most-liked ones and look up the top
> voices: about N credits (R × 30 + A). Go ahead, or set a different number?

- If the prompt already gives a budget ("under 10 credits") or a number of posts, skip the question and use it.
- Default: 30 posts, `maxCredits` 20. Suggest 40 for a busy topic, with its estimate. Never go past 100
  posts without the user asking.
- If `total` is 0, say so and suggest a broader word or a longer window.

## 2 · Pull

**Posts, page by page.** `crustdata_social_post_search` with `filters: FILTERS`, `sorts: [{field:
"engagement.total_reactions", order: "desc"}]`, `fields: ["share_url", "text", "date_posted", "hashtags", "actor",
"engagement.total_reactions", "engagement.total_comments", "engagement.num_shares"]` and `limit` the smallest of
50, the posts still wanted, and floor((maxCredits − spent − A) / R), which keeps room for the author lookup.
Pass `next_cursor` as `cursor`; stop when there is none. If that room is 0, stop with `stopped: "credit_cap"`.

**Keep only posts really about the topic.** A post is on topic when its opening 400 characters hold none of these
noise words (internship, intern, last day, bittersweet, "thrilled to share/announce that I", "joined … as", C2C, W2,
job title, visa, we're hiring, dissertation, thesis) and at least one of these holds (all case-insensitive):

- the first 300 characters contain the whole topic phrase;
- the phrase appears twice or more anywhere;
- every key word of the topic is in the first 300 characters. Key words are the topic's words longer than 2
  letters, minus generic ones (data, tool, tools, best, software, platform, b2b, the, and, for, new), each cut to
  its stem (drop the last 3 letters, keep at least 4: "enrichment" matches as "enrich");
- a hashtag equals the topic with spaces removed.

A viral post that names the topic once deep inside a long list is not on topic. `onTopic` and `offTopic` count them.

**Rank the authors.** Group posts by `actor.crustdata_entity_id` (else the profile URL, else the name). An author's
score is the sum of reactions + 2 × comments + 3 × shares over their on-topic posts. Keep authors with at least one
on-topic post, highest score first. `bestPost` is their best on-topic post. Start each author from the post's
`actor`: `name`, `title`, `company_name`, `headline`, `professional_network_url`, `profile_picture_url`,
`location.country`.

**Top authors (`E` each), one call.** For the top `n` person authors by score, `crustdata_people_enrich_v2` on their
`actor.professional_network_url` with `fields: ["basic_profile.name", "basic_profile.profile_picture_permalink",
"assessment.authenticity.tier", "professional_network.connections", "professional_network.followers",
"experience.employment_details.current.title", "experience.employment_details.current.name",
"experience.employment_details.current.is_default",
"experience.employment_details.current.company_profile_picture_permalink",
"experience.employment_details.current.company_headcount_latest"]`. Enrich fewer if `E × n` would pass `maxCredits`.
Match rows back on the handle after `/in/`. An author not returned, or with `assessment.authenticity.tier` above 1
or under 100 `professional_network.connections`, is unverified: drop them. For each verified author take `followers`, the default current job
(`is_default`, else the first) for `title`, `company` and `logo`, and the photo; set `verified: true`.

**Words people use.** Over the on-topic posts, with links removed, count each word and each two-word phrase once per
post. Leave out words under 3 letters, the topic's own words and stop words: common English function words,
filler ("like", "make", "really", "thing", "time", "know", "think", "want", "going", "even", "still", "use") and
post noise. The full stop-word list:

```text
a about after again all also am an and any are as at be because been before being but by can could did do does doing
down during each few for from further had has have having he her here hers him his how i if in into is it its itself
just me more most my no nor not now of off on once only or other our ours out over own same she should so some such
than that the their them then there these they this those through to too under until up very was we were what when
where which while who whom why will with you your yours im ive dont youre thats its it’s don’t i’m you’re we’re
can’t let lets get got one like make way new need every much many really thing things time see know think want going
go even still use using used well people dm comment comments link post posts here’s heres today day week year years
2025 2026 ago via first two three us hey yes
```

`terms`: the top 20 two-word phrases in 2+ posts. `words`: the top 25 single words in 2+ posts. `hashtags`: the top 8. Each item
is `{term, posts}`.

## 3 · Name the themes (for the report)

Read the on-topic posts. Group them into 3 to 5 themes, each a short plain name ("Accuracy and stale records").
For each theme, count the posts that raise it and pick a 2 to 5 word line from one of them. Add them to the result
as `themes: [{name, posts, quote}]`. Every count must match posts you can point to. Never invent a theme the posts
don't show. Themes go in the chat report, not on the image.

## 4 · Render

Save the result as JSON with these keys:

- `topic`, `since`, `from` and `until` (first and last on-topic post date), `total`, `fetched`, `onTopic`,
  `offTopic`, `complete` (fetched ≥ total), `spent`, `stopped` (null if none), `reactions` and `comments` (sums over
  on-topic posts), `authorsCount` (distinct on-topic authors)
- `authors`: up to 8, each `{id, type, name, title, company, headline, url, photo, logo, country, followers,
  verified, posts, onTopic, reactions, comments, shares, bestPost: {url, date, reactions, comments, text}}`
  (`bestPost.text` cut to 200 characters). The image reads `name`, `title`, `company`, `photo` and `followers`.
- `posts`: the on-topic ones, each `{url, date, author, reactions, comments, text}` (text cut to 320 characters)
- `terms`, `words`, `hashtags`, `themes`

Then:

```bash
python3 scripts/render.py result.json social-listening.png
```

One idea per image: the biggest voices posting about the topic, up to five authors with `followers`, ranked by
followers (an author with 0 or no followers is left off; if none has any, say so and give the table instead of
the image). Each row is a face, a name, one line (title, company) and the follower count. Private people show as
first name and surname initial; pass `--full-names` only for founders and public figures shown in their public
role. Faces are inlined as base64. Without Chrome or Playwright it writes the same chart as an HTML file. Open the
PNG and check it at about 750px wide.

For a shared example image (a README or a card), check every person's title and company on the open web first and
leave off anyone you can't confirm. Note the sources in the example JSON's `notes`.

## 5 · Report

Give the image, then three lines with real numbers:

1. The volume: posts in the window, how many of the most-liked were really about it, total reactions.
2. The voices: the top three by engagement with title, company and followers.
3. The themes: the top two with their post counts.

End with `Used N credits.`, N being `spent`.

## Errors

- 403 that names a gated field: drop only that field, re-run the call once, carry on, tell the user which field was
  unavailable, and don't retry it this session.
- 403 on the endpoint itself (`not_on_plan`): skip that step, say so in one line (ask your Crustdata contact to
  enable it), and carry on with what is left.
- 402 (`out_of_credits`): stop, deliver what came back, say why in one line and give `spent`.
- 429: wait, then retry once. 5xx: retry once, then report the gap and continue.
- 403 on post search itself (`stopped: "no_access"`): post search is not on this plan. Say in one line: "Post
  search isn't on your plan. Ask your Crustdata contact to enable it." A 403 on the author lookup: skip it and say the
  voices could not be verified; report the posts and themes.
- 402 (`stopped: "out_of_credits"`): give what was read so far as a partial result and say what it spent.
- `stopped: "credit_cap"`: the cap was reached. Say how many posts were read out of the plan.
- `onTopic` under 5: say the topic is mostly mentioned in passing and suggest a sharper phrase.

## Example

`examples/data-enrichment.json` and `.png`, run live in November 2026 (posts index covers June to September):

- 1,899 posts mentioned data enrichment in 6 months. 15 of the 40 most-liked were really about it, with 2,651
  reactions.
- The biggest voices: Maja Voje (author of GTM Strategist, 90.1k followers), Brigitta Ruha (Growth Today, 21.9k),
  Katya Rozenoer (Blastra, 12.2k) and Liz Fulham (TAMI, 8.1k). Each role was checked on the web.
- Themes: which tools to stack (5 posts), AI doing the enrichment (3), accuracy and stale records (3).

The run cost 20.24 credits.
