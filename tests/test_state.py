"""What the plugin publishes at /fpvpitscope/state, built from a fake rhapi (no RotorHazard needed)."""
import os
import sys
import unittest
from enum import Enum
from types import SimpleNamespace as NS

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "custom_plugins"))
from fpvpitscope.state import FORMAT_VERSION, build_state  # noqa: E402


class RaceStatus(Enum):  # like RotorHazard's RHRace.RaceStatus
    READY = 0
    RACING = 1
    DONE = 2
    STAGING = 3


BANDS = {5658: ("R", 1), 5732: ("R", 3), 5843: ("R", 6), 5917: ("R", 8)}


def fake_rhapi(heat_id=3, status=RaceStatus.READY, pilots=(5, 0, 7, 9), freqs=(5658, 5732, 5843, 0), heat_name="Heat 3"):
    pilot_rows = {5: NS(callsign="Ana", name="Ana P"), 7: NS(callsign="Bea", name="")}  # 9 was deleted
    heats = {3: NS(id=3, name=heat_name)}
    return NS(
        race=NS(heat=heat_id, status=status, pilots=list(pilots)),
        db=NS(pilot_by_id=pilot_rows.get, heat_by_id=heats.get),
        interface=NS(seats=[NS(frequency=f) for f in freqs]),
        utils=NS(band_channel_for_frequency=lambda f: BANDS.get(f, (None, None))),
    )


class StateTest(unittest.TestCase):
    def test_heat_status_and_seats(self):
        s = build_state(fake_rhapi(), plugin_version="0.1.0")
        self.assertEqual(s["format"], FORMAT_VERSION)
        self.assertEqual(s["plugin"], "0.1.0")
        self.assertEqual(s["heat"], {"id": 3, "name": "Heat 3"})
        self.assertEqual(s["status"], "ready")
        self.assertEqual(s["seats"][0], {"seat": 0, "pilot": {"id": 5, "callsign": "Ana", "name": "Ana P"},
                                         "frequency": 5658, "band": "R", "channel": 1})

    def test_empty_seat_deleted_pilot_and_seat_off(self):
        seats = build_state(fake_rhapi(), "0.1.0")["seats"]
        self.assertIsNone(seats[1]["pilot"])  # pilot id 0: nobody in that seat
        self.assertEqual(seats[2]["pilot"], {"id": 7, "callsign": "Bea", "name": ""})
        self.assertIsNone(seats[3]["pilot"])  # deleted pilot
        self.assertEqual((seats[3]["frequency"], seats[3]["band"], seats[3]["channel"]), (0, None, None))

    def test_every_status(self):
        for st, text in ((RaceStatus.READY, "ready"), (RaceStatus.STAGING, "staging"),
                         (RaceStatus.RACING, "racing"), (RaceStatus.DONE, "done")):
            self.assertEqual(build_state(fake_rhapi(status=st), "0.1.0")["status"], text)
            self.assertEqual(build_state(fake_rhapi(status=st.value), "0.1.0")["status"], text)  # a plain int

    def test_practice_mode_and_unnamed_heat(self):
        s = build_state(fake_rhapi(heat_id=None), "0.1.0")
        self.assertIsNone(s["heat"])
        self.assertEqual(len(s["seats"]), 4)
        self.assertEqual(build_state(fake_rhapi(heat_name=""), "0.1.0")["heat"], {"id": 3, "name": "Heat 3"})
        self.assertEqual(build_state(fake_rhapi(heat_name="Final"), "0.1.0")["heat"], {"id": 3, "name": "Final"})

    def test_one_seat_per_receiver_node(self):
        self.assertEqual(len(build_state(fake_rhapi(pilots=(5,)), "0.1.0")["seats"]), 4)
        self.assertEqual(len(build_state(fake_rhapi(freqs=(5658,)), "0.1.0")["seats"]), 1)


if __name__ == "__main__":
    unittest.main()
