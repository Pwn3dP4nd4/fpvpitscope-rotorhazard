"""What the plugin publishes at /fpvpitscope/state, built from a fake rhapi (no RotorHazard needed)."""
import os
import sys
import unittest
from enum import Enum
from types import SimpleNamespace as NS

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "custom_plugins"))
from fpvpitscope.state import FORMAT_VERSION, build_state  # noqa: E402


class RaceStatus(Enum):  # RotorHazard 4.5 uses plain ints (RHRace.RaceStatus); an Enum is accepted too
    READY = 0
    RACING = 1
    DONE = 2
    STAGING = 3


# like RotorHazard 4.5.2: race.pilots is a dict by seat, race.frequencyset the profile with its frequencies as JSON
PROFILE = '{"b": ["R", "R", "R", null], "c": [1, 3, 6, null], "f": [5658, 5732, 5843, 0]}'


def fake_rhapi(heat_id=3, status=RaceStatus.READY.value, pilots=None, profile=PROFILE, seats=4, heat=None):
    pilot_rows = {5: NS(callsign="Ana", name="Ana P"), 7: NS(callsign="Bea", name="")}  # 9 was deleted
    heats = {3: heat or NS(id=3, name="", display_name="Heat 3")}
    return NS(
        race=NS(heat=heat_id, status=status, pilots={0: 5, 1: 0, 2: 7, 3: 9} if pilots is None else pilots,
                frequencyset=NS(frequencies=profile)),
        db=NS(pilot_by_id=pilot_rows.get, heat_by_id=heats.get),
        interface=NS(seats=[NS(index=i, frequency=0) for i in range(seats)]),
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
            self.assertEqual(build_state(fake_rhapi(status=st.value), "0.1.0")["status"], text)
            self.assertEqual(build_state(fake_rhapi(status=st), "0.1.0")["status"], text)

    def test_practice_mode_and_unnamed_heat(self):
        s = build_state(fake_rhapi(heat_id=None), "0.1.0")
        self.assertIsNone(s["heat"])
        self.assertEqual(len(s["seats"]), 4)
        final = NS(id=3, name="Final", display_name="Final")
        self.assertEqual(build_state(fake_rhapi(heat=final), "0.1.0")["heat"], {"id": 3, "name": "Final"})
        older = NS(id=3, name="")  # without display_name
        self.assertEqual(build_state(fake_rhapi(heat=older), "0.1.0")["heat"], {"id": 3, "name": "Heat 3"})

    def test_one_seat_per_receiver_node(self):
        self.assertEqual(len(build_state(fake_rhapi(pilots={0: 5}), "0.1.0")["seats"]), 4)
        self.assertEqual(len(build_state(fake_rhapi(seats=1), "0.1.0")["seats"]), 1)
        six = build_state(fake_rhapi(seats=6), "0.1.0")["seats"]  # more nodes than frequencies in the set
        self.assertEqual((six[5]["frequency"], six[5]["band"], six[5]["channel"]), (0, None, None))

    def test_pilots_as_a_list(self):  # the RHAPI docs describe race.pilots as a list by seat
        self.assertEqual(build_state(fake_rhapi(pilots=[0, 5]), "0.1.0")["seats"][1]["pilot"]["callsign"], "Ana")

    def test_frequency_without_band(self):  # a custom frequency: no band and channel in the set
        p = '{"b": [null], "c": [null], "f": [5800]}'
        seat = build_state(fake_rhapi(profile=p, seats=1), "0.1.0")["seats"][0]
        self.assertEqual((seat["frequency"], seat["band"], seat["channel"]), (5800, None, None))


if __name__ == "__main__":
    unittest.main()
