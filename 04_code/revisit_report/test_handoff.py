"""Hardware-free tests of the route review boundary."""
import hashlib
import json
import unittest

if __package__:
    from . import handoff as h
else:
    import handoff as h


def selection(raw, index=0, width=2000, n=10, limit=20, policy="subset"):
    d = h.catalog(raw, width)
    uid = d["rows"][index]["uuid"]
    digest = hashlib.sha256(h.review_key(uid, n, limit, policy).encode()).hexdigest()
    return dict(schema=h.SCHEMA, source_sha256=d["source_sha256"], route_uuid=uid,
                timepoints=n, maximum_s=limit, coverage=policy, confirmation_sha256=digest)


class HandoffTests(unittest.TestCase):
    def setUp(self):
        self.row = dict(scope="All", frames=25, m=5, axis="Y", time=18.8, period=18.8,
                        fields=1, qualified=1, ids=[1], legs=[[0, 5, 0, 250, 0, -250, 100]])
        self.raw = json.dumps(dict(field=[0, 1], rank=[0, 1], center=[0, 0], limits=[10, 20],
                                   points=[[0, 0], [0, 1]], framePeriod=.02004,
                                   rows=[self.row])).encode()

    def test_native_y_parameters(self):
        plan = h.resolve(self.raw, 2000, selection(self.raw))
        speed = dict(slow_steps_s=2222, fast_steps_s=3875, measured_um_s=100)
        spec = h.treadmill_schedule(plan, **speed)
        self.assertEqual(spec["lanes"], [[250, -250]])
        self.assertTrue(spec["reverse_y"])
        self.assertEqual(spec["cycles"], 10)
        with self.assertRaises(ValueError):
            h.treadmill_schedule(plan, **dict(speed, measured_um_s=50))
        plan["route"]["m"] = 7
        with self.assertRaises(ValueError):
            h.treadmill_schedule(plan, **speed)

    def test_resolve(self):
        p = h.resolve(self.raw, 2000, selection(self.raw))
        self.assertEqual(self.row["legs"], p["route"]["legs"])
        self.assertFalse(p["hardware_authorized"])
        self.assertEqual(p["field_ids_one_based"], [2])

    def test_stale(self):
        review = selection(self.raw)
        for raw, width in [(self.raw+b" ", 2000), (self.raw, 2001)]:
            with self.assertRaises(ValueError):
                h.resolve(raw, width, review)

    def test_mutations(self):
        for mutation in [dict(timepoints=2), dict(legs=[]), dict(route_uuid="bad")]:
            with self.assertRaises(ValueError):
                h.resolve(self.raw, 2000, selection(self.raw) | mutation)

    def test_constraints(self):
        for args in [dict(n=11), dict(n=0), dict(policy="all"), dict(limit=10), dict(limit=15)]:
            with self.assertRaises(ValueError):
                h.resolve(self.raw, 2000, selection(self.raw, **args))

    def test_bounds(self):
        with self.assertRaises(ValueError):
            h.resolve(self.raw, 100, selection(self.raw, width=100))
