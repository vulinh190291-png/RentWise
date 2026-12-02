"""Offline tests of the acceptance criteria, without reporting telemetry or starting services."""
import unittest

from verify import C, G, L, P, chain_refs, check_privacy


def span(role, segment, sid, kind, parent=-1, ref=None):
    return {"serviceCode": role, "segmentId": segment, "spanId": sid, "parentSpanId": parent,
            "type": kind, "traceId": "fixture", "serviceInstanceName": "this-run", "component": kind,
            "tags": [], "logs": [], "refs": [] if ref is None else [
                {"type": ref[0], "traceId": "fixture", "parentSegmentId": ref[1], "parentSpanId": ref[2]}]}


class TraceEvidenceTest(unittest.TestCase):
    def setUp(self):
        self.spans = [
            span(G, "gw", 0, "Entry"),
            span(G, "reactor", 0, "Local", ref=("CROSS_THREAD", "gw", 0)),
            span(G, "reactor", 1, "Exit", 0),
            span(L, "learn", 0, "Entry", ref=("CROSS_PROCESS", "reactor", 1)),
            span(L, "learn", 1, "Exit", 0),
            span(P, "profile", 0, "Entry", ref=("CROSS_PROCESS", "learn", 1)),
        ]

    def result(self):
        return chain_refs(self.spans, self.spans[-1], self.spans[0], (G, L, P))

    def test_exact_cross_process_parents_across_reactive_continuation(self):
        edges = self.result()
        self.assertEqual([(e["caller"], e["callee"], e["exit"]) for e in edges],
                         [(G, L, ("reactor", 1)), (L, P, ("learn", 1))])

    def test_separate_profile_trace(self):
        self.spans[-1]["traceId"] = "another"
        self.assertFalse(self.result())

    def test_unrelated_spans_in_same_trace(self):
        self.spans[4]["parentSpanId"] = -1
        self.assertFalse(self.result())

    def test_wrong_parent_type_or_instance(self):
        self.spans[4]["type"] = "Local"
        self.assertFalse(self.result())
        self.spans[4].update(type="Exit", serviceInstanceName="previous-run")
        self.assertFalse(self.result())

    def test_wrong_reference_kind(self):
        self.spans[-1]["refs"][0]["type"] = "CROSS_THREAD"
        self.assertFalse(self.result())

    def test_direct_content_edge(self):
        root = span(G, "g", 0, "Entry")
        caller = span(G, "g", 1, "Exit", 0)
        city = span(C, "c", 0, "Entry", ref=("CROSS_PROCESS", "g", 1))
        self.assertEqual(len(chain_refs([root, caller, city], city, root, (G, C))), 1)

    def test_privacy_gate(self):
        s = self.spans[0]
        check_privacy([s], ["fixture-secret"])
        for key, value in [("url", "contains-fixture-secret"), ("Authorization", "opaque"),
                           ("db.sql.parameters", "opaque"), ("http.body", "opaque")]:
            s["tags"] = [{"key": key, "value": value}]
            with self.assertRaises(RuntimeError):
                check_privacy([s], ["fixture-secret"])
        s["tags"] = [{"key": "custom", "value": 'quoted"fixture'}]
        with self.assertRaises(RuntimeError):
            check_privacy([s], ['quoted"fixture'])
        s.update(tags=[], logs=[{"data": []}])
        with self.assertRaises(RuntimeError):
            check_privacy([s], [])


if __name__ == "__main__":
    unittest.main()
