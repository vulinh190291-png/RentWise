"""Pure F3–F6/F8 checks with synthetic telemetry, no server or credentials."""
import unittest
from unittest.mock import patch

import verify_defense_demo as demo


def span(role, index, kind, path, status=None, parent=-1, previous=None):
    return {
        "serviceCode": role, "serviceInstanceName": "run", "traceId": "abc.123.456",
        "segmentId": role, "spanId": index, "type": kind, "endpointName": path, "isError": status == 404,
        "startTime": 110 + index, "endTime": 125, "component": "Tomcat", "parentSpanId": parent,
        "tags": [{"key": "http.status_code", "value": str(status)}] if status else [],
        "logs": [], "refs": [] if not previous else [
            {"traceId": "abc.123.456", "type": "CROSS_PROCESS", "parentSegmentId": previous, "parentSpanId": 1}],
    }


class DemoTests(unittest.TestCase):
    def test_time_matched_access_evidence_ignores_other_requests_and_rejects_extra_fields(self):
        log = ["999 GET 404", "1010 GET 404", "1015 POST 404", "1031 GET 404", "1007 GET 200"]
        self.assertEqual(demo.access_match(log, 1000, 1030, 404), 1010)
        for lines in ([], log[1:2]*2, ["1010 GET 404 private"]):
            with self.assertRaises(RuntimeError):
                demo.access_match(lines, 1000, 1030, 404)

    def setUp(self):
        g, l, p = demo.traces.G, demo.traces.L, demo.traces.P
        self.sample = demo.Sample('/api/profile/me', '/internal/profiles/11', 404, (g, l, p), 100, 140)
        self.spans = [
            span(g, 0, 'Entry', '/api/profile/me'), span(g, 1, 'Exit', '/api/profile/me', parent=0),
            span(l, 0, 'Entry', '/api/profile/me', 404, previous=g),
            span(l, 1, 'Exit', '/internal/profiles/11', 404, parent=0),
            span(p, 0, 'Entry', '/internal/profiles/11', 404, previous=l),
        ]

    def match(self):
        return demo.linked(self.sample, 'abc.123.456', 'run', self.spans, ['never-log-this-value'])

    def test_http_404_origin_and_linked_spans(self):
        result = self.match()
        self.assertEqual(result['downstreamHttp'], 404)
        self.assertEqual(len(result['edges']), 2)
        self.assertEqual(result['firstNonSuccess'], demo.traces.P)
        self.assertEqual(len(result['spans']), 5)
        self.assertNotIn('/internal/profiles/11', str(result))

    def test_unrelated_trace_or_window_is_rejected(self):
        for key, value in [('traceId', 'independent'), ('startTime', 60), ('serviceInstanceName', 'old')]:
            with self.subTest(key=key):
                old = self.spans[0][key]
                self.spans[0][key] = value
                self.assertIsNone(self.match())
                self.spans[0][key] = old
        self.spans[-1]['refs'][0]['type'] = 'CROSS_THREAD'
        self.assertIsNone(self.match())

    def test_incorrect_or_sensitive_downstream_never_accepted(self):
        self.spans[-1]['tags'][0]['value'] = '200'
        self.assertIsNone(self.match())
        self.spans[-1]['tags'].append({'key': 'x', 'value': 'never-log-this-value'})
        with self.assertRaisesRegex(RuntimeError, 'Sensitive'):
            self.match()

    def test_compare_chain(self):
        g, c = demo.traces.G, demo.traces.C
        path = '/api/content/compare'
        self.sample = demo.Sample(path, path, 200, (g, c), 100, 140)
        self.spans = [span(g, 0, 'Entry', path), span(g, 1, 'Exit', path, parent=0),
                      span(c, 0, 'Entry', path, 200, previous=g)]
        self.assertIsNone(self.match()['firstNonSuccess'])
        self.spans[-1]['endpointName'] = '/api/content/cities'
        self.assertIsNone(self.match())

    def test_rate_limiter_requires_sentinel_envelope(self):
        with patch.object(demo, 'get', return_value=(429, {}, {})):
            with self.assertRaisesRegex(RuntimeError, 'Sentinel'):
                demo.city(1234)

    def test_reject_unrelated_run_before_any_probe(self):
        with patch.object(demo, 'check_target', return_value={'run': 'other'}), patch.object(demo, 'get') as caller:
            with self.assertRaises(RuntimeError):
                demo.ensure_run({'run': 'wrong', 'mode': 'demo'}, {})
            caller.assert_not_called()


if __name__ == '__main__':
    unittest.main()
