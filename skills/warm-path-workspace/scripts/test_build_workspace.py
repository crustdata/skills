"""Self-check for the route logic in build_workspace.py. Run: python3 scripts/test_build_workspace.py"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_workspace as b

assert b.seniority_rank("Vice President, Technology Strategy") == 4
assert b.seniority_rank("President") == 5
assert b.seniority_rank("Global Solutions Engineering Leader") == 3
assert b.func_of("Global Field CTO") == "Exec"
assert b._fmt_window("2021-03-01", "2022-12-01", "2020-01-01", "2023-05-01") == "2021-03 to 2022-12"

stk = [{"id": "s1", "career": [{"company": "Snowflake", "start": "2024-01-01", "end": None},
                               {"company": "Observe, Inc.", "start": "2022-01-01", "end": "2026-02-01"}]}]
conn = [{"company": "Snowflake", "start": "2026-02-01", "end": None},
        {"company": "Observe Inc", "crustdata_company_id": 9, "start": "2022-09-01", "end": "2024-04-01"},
        {"company": "Observe Inc", "crustdata_company_id": 9, "start": "2024-04-01", "end": "2025-09-01"}]
tie, _ = b.find_shared_history(conn, stk, ["Snowflake"])
assert tie and tie["company"].startswith("Observe") and tie["window"] == "2022-09 to 2025-09", tie
# both at the account now is not shared history
assert b.find_shared_history(conn[:1], stk, ["Snowflake"]) == (None, [])
# no substring employer matches
cisco = [{"id": "s", "career": [{"company": "Cisco", "start": "2021-01-01", "end": None}]}]
assert b.find_shared_history([{"company": "SnapAttack is now part of Cisco", "start": "2020-01-01",
                               "end": "2023-01-01"}], cisco, ["Cisco"]) == (None, [])
# different company ids with the same name are different employers
acme = [{"id": "x", "career": [{"company": "Acme", "crustdata_company_id": 1, "start": "2020-01-01", "end": None}]}]
assert b.find_shared_history([{"company": "Acme", "crustdata_company_id": 2, "start": "2020-01-01",
                               "end": None}], acme, ["Other"]) == (None, [])

# Separate stints must not bridge an employment gap, on either side.
stints = [{"company": "Acme", "crustdata_company_id": 1, "start": "2010-01-01", "end": "2012-01-01"},
          {"company": "Acme", "crustdata_company_id": 1, "start": "2020-01-01", "end": "2022-01-01"}]
gap = [{"company": "Acme", "crustdata_company_id": 1, "start": "2015-01-01", "end": "2017-01-01"}]
assert b.find_shared_history(stints, [{"id": "s", "career": gap}])[0] is None
assert b.find_shared_history(gap, [{"id": "s", "career": stints}])[0] is None
tie, dead = b.find_shared_history(stints, [{"id": "s", "career": [stints[1]]}])
assert tie["window"] == "2020-01 to 2022-01" and not dead, (tie, dead)

# A reused company name must not hide the matching ID in a later stint.
different_ids = [stints[0], dict(stints[1], crustdata_company_id=2)]
tie, _ = b.find_shared_history(different_ids, [{"id": "s", "career": [different_ids[1]]}])
assert tie and tie["window"] == "2020-01 to 2022-01", tie

# Same ID across renamed employers still merges adjoining roles.
renamed = [stints[0], dict(stints[0], company="Acme New", start="2012-01-01", end="2014-01-01")]
tie, _ = b.find_shared_history(renamed, [{"id": "s", "career": [dict(stints[0], start="2011-01-01", end="2013-01-01")]}])
assert tie and tie["window"] == "2011-01 to 2013-01", tie
print("ok")
