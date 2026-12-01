# strength, score, tiers

## strength, assigned by the gather agent

- **strong**: comments on 2+ of the target's posts, one showing a personal tie, or one
  the target replied to by name; the target commented on their post; tagged in 2+
  posts; reacted 2+ times; direct co-author or co-inventor; named co-panelist; same
  small team + same function + overlapping window; (exec targets) leadership peer or
  board co-member in an overlapping window.
- **medium**: same company + same function + overlapping window at a larger org; same
  lab, cohort, or advisor; a single comment or reaction; tagged once in a post naming 5
  people or fewer.
- **weak**: same company + overlapping window, different function; same school and
  years, nothing else; tagged in a post naming more than 5 people.

## score, computed by merge.py

Points: strong 4, medium 2, weak 1. Identical evidence (same text + strength) counts
once; each angle contributes only its best two items.

## tiers

    A   first-party engagement AND at least one strong item
        OR score >= 8
        OR 2+ strong items
    B   exactly one strong item, OR score >= 5
    C   score >= 3, OR any medium item
    D   everything else

Ties sort by score, then number of angles, then evidence count.

## sanity check after merging

The top of tier A should be people found by 3-4 independent angles. If it is mostly
single-angle rows, tighten the over-claiming agent's rubric before shipping. Drop a
profile that copies the target's career history under another name (several angles
flag it for the target's unique titles).
