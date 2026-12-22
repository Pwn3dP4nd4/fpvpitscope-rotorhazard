"""The state FPV-PitScope reads from RotorHazard: current heat, its pilots, their channels and laps, and the race status.

Pure: it only reads the rhapi object it is given, so it is tested without RotorHazard (tests/test_state.py).
"""
import json
from time import monotonic

# Bump when a field changes meaning or goes away (adding fields does not): FPV-PitScope warns on a mismatch.
FORMAT_VERSION = 1

# RotorHazard's RaceStatus (RHRace.py): READY=0, RACING=1, DONE=2, STAGING=3
_STATUS_BY_VALUE = {0: "ready", 1: "racing", 2: "done", 3: "staging"}

# StartBehavior.FIRST_LAP (RHRace.py): the first pass ends lap 1. In the others it is the holeshot, lap 0
_FIRST_PASS_IS_LAP_1 = 1


def _status(status):
    name = getattr(status, "name", None)
    if name:
        return name.lower()
    return _STATUS_BY_VALUE.get(status, "unknown")


def _heat(rhapi):
    heat_id = rhapi.race.heat
    if not heat_id:
        return None  # practice mode
    heat = rhapi.db.heat_by_id(heat_id)
    name = getattr(heat, "display_name", None) or getattr(heat, "name", None) if heat else None
    return {"id": heat_id, "name": name or "Heat %d" % heat_id}  # RotorHazard shows unnamed heats like this


def _pilot(rhapi, pilot_id):
    if not pilot_id:
        return None
    pilot = rhapi.db.pilot_by_id(pilot_id)
    if not pilot:
        return None
    return {"id": pilot_id, "callsign": pilot.callsign or "", "name": pilot.name or ""}


def _frequencies(rhapi):
    """Band, channel and frequency per seat, from the current frequency set, as RotorHazard's own pages show them.

    RotorHazard 4.5 returns the set itself from race.frequencyset (its docs say the id): both are accepted.
    """
    fset = rhapi.race.frequencyset
    if isinstance(fset, int):
        fset = rhapi.db.frequencyset_by_id(fset)
    raw = getattr(fset, "frequencies", None) if fset else None
    freqs = json.loads(raw) if isinstance(raw, str) else (raw or {})
    return freqs.get("b") or [], freqs.get("c") or [], freqs.get("f") or []


def _at(values, index):
    return values[index] if index < len(values) else None


def _laps(rhapi):
    """The passes that count (not the deleted or late ones) per seat, numbered as RotorHazard's pages show them.

    None if this RotorHazard does not give them to plugins: the heat and the status are still served.
    """
    seats = getattr(rhapi.race, "laps_active_raw", None)
    if seats is None:
        return None
    first = 1 if getattr(rhapi.race.raceformat, "start_behavior", None) == _FIRST_PASS_IS_LAP_1 else 0
    return [[{"number": p["lap_number"] + first, "at_ms": round(p["lap_time_stamp"]), "time_ms": round(p["lap_time"])}
             for p in seat] for seat in seats]


def _elapsed_ms(rhapi, status, laps, now):
    """The race clock, for the client to place the passes on its own. None without a race or without laps to place."""
    if laps is None or status not in ("racing", "done"):
        return None
    return round((now - rhapi.race.start_time_internal) * 1000)


def _seat(rhapi, index, pilot_ids, freqs, laps):
    bands, channels, frequencies = freqs
    pilot_id = pilot_ids.get(index, 0) if isinstance(pilot_ids, dict) else _at(pilot_ids, index)
    band, channel = _at(bands, index), _at(channels, index)
    return {"seat": index, "pilot": _pilot(rhapi, pilot_id), "frequency": _at(frequencies, index) or 0,
            "band": band or None, "channel": channel if band else None, "laps": _at(laps, index) or []}


def build_state(rhapi, plugin_version, now=None):
    """now: RotorHazard's clock (time.monotonic, the one of race.start_time_internal); given only by the tests."""
    pilot_ids = rhapi.race.pilots or {}  # RotorHazard 4.5: a dict by seat; its docs: a list by seat
    freqs = _frequencies(rhapi)
    laps = _laps(rhapi)
    status = _status(rhapi.race.status)
    return {
        "format": FORMAT_VERSION,
        "plugin": plugin_version,
        "heat": _heat(rhapi),
        "status": status,
        "elapsed_ms": _elapsed_ms(rhapi, status, laps, monotonic() if now is None else now),
        "seats": [_seat(rhapi, i, pilot_ids, freqs, laps or []) for i in range(len(rhapi.interface.seats))],
    }
