"""Offline negative controls for the report verifier; no live service required."""
import http.client
import unittest
from copy import deepcopy
from verify_report_archive import require_events, require_sql, validate_report, profile_relay
from verify_learning_replay import TOPICS


class ArchiveVerifierTest(unittest.TestCase):
    def events(self, commit, n):
        rows = [dict(event="BEGIN")]
        for role, index in zip(("learning", "profile"), range(n)):
            branch = str(index + 1) * 16
            rows.append(dict(event="REGISTER", branchHash=branch, role=role))
        for index in range(n):
            rows.append(dict(event="COMMIT_BRANCH" if commit else "ROLLBACK_BRANCH",
                             branchHash=str(index + 1) * 16))
        rows.append(dict(event="COMMITTED" if commit else "ROLLED_BACK"))
        return [dict(row, xidHash="a"*16) for row in rows]

    def test_tc_terminal_and_exact_participating_branches_required(self):
        for case in ("G1", "G2", "G3", "G4"):
            rows = self.events(case in ("G1", "G2"), 1 if case == "G3" else 2)
            require_events(case, rows, "a"*16)
            for i in range(len(rows)):
                with self.assertRaises(RuntimeError):
                    require_events(case, rows[:i] + rows[i+1:], "a"*16)
            for col, val in [("branchHash", "b"*16), ("xidHash","c"*16), ("role","other")]:
                bad = deepcopy(rows)
                bad[1][col] = val
                with self.assertRaises(RuntimeError):
                    require_events(case, bad, "a"*16)
            with self.assertRaises(RuntimeError):
                require_events(case, rows + [dict(event="ROLLED_BACK", xidHash="a"*16)], "a"*16)
        with self.assertRaises(RuntimeError):
            require_events("G4", self.events(False,1), "a"*16)

    def test_sql_comparison_rejects_one_sided_or_changed_facts(self):
        # rows, owner+version matches, confirmed / valid five topics, undo; facts follow.
        state = dict(learning=[1,1,1,0], profile=[1,1,1,0], facts=16)
        require_sql(state, 16, saved=True)
        for key in ("learning", "profile"):
            for i in range(4):
                bad = deepcopy(state)
                bad[key][i] ^= 1
                with self.assertRaises(RuntimeError):
                    require_sql(bad, 16, saved=True)
        empty = dict(learning=[0]*4,profile=[0]*4,facts=21)
        require_sql(empty,21,saved=False)
        with self.assertRaises(RuntimeError):
            require_sql(empty,22,saved=False)
        with self.assertRaises(RuntimeError):
            require_sql(state,16,saved=False)

    def test_five_original_topics_match_historical_revision(self):
        topics = [dict(topic=t,masteryScore=53) for t in sorted(TOPICS)]
        payload = dict(sessionId=3,profileRevision=16,topics=topics)
        validate_report(payload,3,16,topics)
        for bad in (dict(sessionId=2),dict(profileRevision=17),dict(topics=topics[:-1]),
                    dict(topics=[{**topics[0],"masteryScore":54},*topics[1:]])):
            with self.assertRaises(RuntimeError):
                validate_report({**payload, **bad},3,16,topics)

    def test_relay_denies_unknown_routes_and_never_exposes_test_switch(self):
        with profile_relay(dict(RW_DB_SUFFIX="test", INTERNAL_API_KEY="unit-only")) as relay:
            for method,path,headers in [("GET","/internal/profiles/8",{}),
                                        ("GET","/internal/profiles/8?unsafe=1",{"X-Internal-Key":"unit-only"}),
                                        ("POST","/toggle",{"X-Internal-Key":"unit-only"}),
                                        ("POST","/internal/profiles/8/assessments/3/snapshot?revision=1",
                                         {"X-Internal-Key":"unit-only"})]:
                conn = http.client.HTTPConnection("127.0.0.1", relay.port, timeout=3)
                try:
                    conn.request(method,path,headers=headers)
                    self.assertEqual(conn.getresponse().status,403)
                finally:
                    conn.close()
