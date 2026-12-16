"""Hardware-free tests of the route review boundary."""
import hashlib
import json
import tempfile
import unittest
from pathlib import Path

if __package__:
    from . import handoff as h
    from . import render
else:
    import handoff as h
    import render


def selection(raw, index=0, width=2000, n=10, limit=20, policy="subset"):
    d = h.catalog(raw, width)
    uid = d["rows"][index]["uuid"]
    digest = hashlib.sha256(h.review_key(uid, n, limit, policy).encode()).hexdigest()
    return dict(schema=h.SCHEMA, source_sha256=d["source_sha256"], route_uuid=uid,
                timepoints=n, maximum_s=limit, coverage=policy, confirmation_sha256=digest)


def hybrid_raw(rows):
    return json.dumps(dict(field=[0, 1], rank=[0, 1], center=[0, 0], limits=[10, 20],
                           points=[[0, 0], [0, 1]], framePeriod=.02004, slow=100,
                           floor=4.0, rows=rows)).encode()


def hybrid_row(**changes):
    row = dict(scope="All", frames=25, m=8, axis="XY", limit=20, period=1.6,
               time=1.6, base=0, qualified=1, fields=1, hours=.49,
               minVisits=100, maxVisits=101, ids=[1],
               legs=[[0, .501, 0, 0, 0, 0, 0],
                     [1.5, 1.6, 0, 1, 0, 2, 10]])
    row.update(changes)
    return row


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

    def test_hybrid_resolve_and_schedule(self):
        raw = hybrid_raw([hybrid_row()])
        plan = h.resolve(raw, 2000, selection(raw))
        self.assertEqual(plan["schema"], "ix83.revisit-plan/v1")
        self.assertEqual(plan["observation"], "hybrid_landing_and_treadmill")
        self.assertEqual(plan["route"]["m"], 8)
        self.assertEqual(plan["field_ids_one_based"], [2])
        self.assertFalse(plan["hardware_authorized"])
        schedule = h.hybrid_schedule(plan)
        self.assertEqual(schedule["schema"], "ix83.hybrid-revisit-schedule/v1")
        self.assertEqual(schedule["state"], "reviewed_pending_binding")
        self.assertFalse(schedule["hardware_authorized"])
        self.assertEqual(schedule["cycles"], 10)
        self.assertEqual(schedule["loop_time_s"], 1.6)
        self.assertEqual(schedule["period_s"], 1.6)
        self.assertEqual(schedule["limit_s"], 20)
        self.assertEqual(schedule["frames"], 25)
        self.assertEqual(schedule["units"], {"x": "um", "y": "um", "time": "s", "speed": "um/s"})
        self.assertAlmostEqual(schedule["observation_s"], .501)
        self.assertEqual(len(schedule["segments"]), 2)
        self.assertEqual([item["kind"] for item in schedule["segments"]], ["landing", "treadmill"])
        landing, treadmill = schedule["segments"]
        self.assertEqual(landing["x_um"], 0)
        self.assertEqual(landing["y_um"], 0)
        self.assertAlmostEqual(landing["dwell_s"], .501)
        self.assertEqual(treadmill["axis"], "Y")
        self.assertEqual(treadmill["speed_um_s"], 10)
        self.assertEqual(treadmill["legs"], [[1.5, 1.6, 0, 1, 0, 2, 10]])
        self.assertEqual(schedule["landing_stops"], [landing])
        self.assertEqual(schedule["treadmill_groups"], [treadmill])
        self.assertEqual(schedule["route_uuid"], plan["route"]["uuid"])
        self.assertEqual(schedule["source_sha256"], plan["review"]["source_sha256"])

    def test_hybrid_schedule_groups_contiguous_same_axis_legs(self):
        row = hybrid_row(
            ids=[0, 1], qualified=2, fields=2, time=6.0, period=6.0,
            legs=[
                [0, .501, 0, 0, 0, 0, 0],
                [1.0, 2.0, 0, 0, 0, 10, 10],
                [2.5, 3.001, 10, 0, 10, 0, 0],
                [3.5, 4.5, 10, 0, 20, 0, 10],
                [4.6, 5.0, 20, 0, 22, 0, 5],
            ])
        raw = hybrid_raw([row])
        plan = h.resolve(raw, 2000, selection(raw))
        schedule = h.hybrid_schedule(plan)
        self.assertEqual([item["kind"] for item in schedule["segments"]],
                         ["landing", "treadmill", "landing", "treadmill"])
        self.assertEqual(len(schedule["landing_stops"]), 2)
        self.assertEqual(len(schedule["treadmill_groups"]), 2)
        first, second = schedule["treadmill_groups"]
        self.assertEqual(first["axis"], "Y")
        self.assertEqual(first["speed_um_s"], 10)
        self.assertEqual(len(first["legs"]), 1)
        self.assertEqual(second["axis"], "X")
        self.assertIsNone(second["speed_um_s"])
        self.assertEqual(len(second["legs"]), 2)
        self.assertAlmostEqual(second["duration_s"], 1.5)
        self.assertEqual(second["start_s"], 3.5)
        self.assertEqual(second["end_s"], 5.0)

    def test_hybrid_schedule_rejects_other_plans(self):
        raw = hybrid_raw([hybrid_row()])
        plan = h.resolve(raw, 2000, selection(raw))
        bad = dict(plan, observation="continuous_window")
        with self.assertRaises(ValueError):
            h.hybrid_schedule(bad)
        bad = dict(plan, hardware_authorized=True)
        with self.assertRaises(ValueError):
            h.hybrid_schedule(bad)
        bad = dict(plan, state="executed")
        with self.assertRaises(ValueError):
            h.hybrid_schedule(bad)
        bad = dict(plan, route=dict(plan["route"], m=7, axis="XY"))
        with self.assertRaises(ValueError):
            h.hybrid_schedule(bad)
        bad = dict(plan, review=dict(plan["review"], timepoints=1))
        with self.assertRaises(ValueError):
            h.hybrid_schedule(bad)
        bad = dict(plan, review=dict(plan["review"], maximum_s=1.0))
        with self.assertRaises(ValueError):
            h.hybrid_schedule(bad)

    def test_hybrid_leg_validation(self):
        def rejected(**changes):
            raw = hybrid_raw([hybrid_row(**changes)])
            with self.assertRaises(ValueError):
                h.resolve(raw, 2000, selection(raw))

        rejected(legs=[[1.5, 1.6, 0, 1, 0, 2, 10]])  # no landing leg
        rejected(legs=[[0, .501, 0, 0, 0, 0, 0]])  # no moving leg
        rejected(legs=[[0, .501, 0, 0, 0, 0, 0],
                       [1.5, 1.6, 0, 1, 1, 2, 10]])  # diagonal lane
        rejected(legs=[[0, .501, 0, 0, 1, 0, 0],
                       [1.5, 1.6, 0, 1, 0, 2, 10]])  # stationary moves
        rejected(legs=[[0, .501, 0, 0, 0, 0, 0],
                       [.4, 1.6, 0, 1, 0, 2, 10]])  # overlap
        rejected(legs=[[0, .501, 0, 0, 0, 0, 0],
                       [1.5, 2.0, 0, 1, 0, 2, 10]])  # past time
        rejected(legs=[[0, .2, 0, 0, 0, 0, 0],
                       [1.5, 1.6, 0, 1, 0, 2, 10]])  # short landing burst
        rejected(legs=[[0, .501, 0, 0, 0, 0, 0],
                       [1.5, 1.6, 0, 1, 0, 1, 10]])  # zero-length moving leg
        rejected(legs=[[0, .501, 0, 0, 0, 0, 0],
                       [1.5, 1.6, 0, 1, 0, 2, 10]], axis="Y")
        rejected(legs=[[0, .501, 0, 0, 0, 0, 0],
                       [1.5, 1.6, 0, 1, 0, 2, -10]])
        rejected(legs=[[0, .501, 0, 0, 0, 0, 0],
                       [1.5, 1.6, 0, 1, 0, 2, 10]], frames=0)
        rejected(legs=[[0, .501, 0, 0, 0, 0, 0],
                       [1.5, 1.6, 0, 1, 0, 2, 10]], time=1.0, period=1.0)
        # A plain method 5 route is not a method 8 plan.
        plan = h.resolve(self.raw, 2000, selection(self.raw))
        with self.assertRaises(ValueError):
            h.hybrid_schedule(plan)

    def test_validate_route_legs_helper(self):
        row = hybrid_row()
        h.validate_route_legs(row, [0, 0], 2000, .02004)
        with self.assertRaises(ValueError):
            h.validate_route_legs(dict(row, axis="X"), [0, 0], 2000, .02004)
        with self.assertRaises(ValueError):
            h.validate_route_legs(dict(row, legs=[[0, .501, 0, 0, 0, 0, 0]]),
                                  [0, 0], 2000, .02004)
        with self.assertRaises(ValueError):
            h.validate_route_legs(dict(row, m=9), [0, 0], 2000, .02004)
        with self.assertRaises(ValueError):
            h.validate_route_legs(dict(row, legs=[[0, .501, 0, 0, 0, 0, 0],
                                                  [1.5, 1.6, float("nan"), 1, 0, 2, 10]]),
                                  [0, 0], 2000, .02004)

    def test_render_accepts_method_8_and_rejects_invalid_mixed_rows(self):
        png = (b"\x89PNG\r\n\x1a\n" + b"\x00" * 8
               + (2).to_bytes(4, "big") + (2).to_bytes(4, "big") + b"\x00" * 8)
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            image = root / "map.png"
            image.write_bytes(png)
            source = root / "routes.json"
            source.write_bytes(hybrid_raw([hybrid_row()]))
            output = root / "out.html"
            render.render(source, image, output, "Hybrid test", 2000, "Offline test")
            html = output.read_text(encoding="utf8")
            self.assertIn("Hybrid landing + treadmill", html)
            self.assertIn("mixed landing + treadmill", html)
            bad = hybrid_raw([hybrid_row(legs=[[0, .501, 0, 0, 0, 0, 0]])])
            source.write_bytes(bad)
            with self.assertRaises(ValueError):
                render.render(source, image, output, "Hybrid test", 2000, "Offline test")
