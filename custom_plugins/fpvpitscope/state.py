"""The state FPV-PitScope reads from RotorHazard: current heat, its pilots and their channels, and the race status.

Pure: it only reads the rhapi object it is given, so it is tested without RotorHazard (tests/test_state.py).
"""
import json

# Bump when a field changes meaning or goes away (adding fields does not): FPV-PitScope warns on a mismatch.
FORMAT_VERSION = 1

# RotorHazard's RaceStatus (RHRace.py): READY=0, RACING=1, DONE=2, STAGING=3
_STATUS_BY_VALUE = {0: "ready", 1: "racing", 2: "done", 3: "staging"}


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


def _seat(rhapi, index, pilot_ids, freqs):
    bands, channels, frequencies = freqs
    pilot_id = pilot_ids.get(index, 0) if isinstance(pilot_ids, dict) else _at(pilot_ids, index)
    band, channel = _at(bands, index), _at(channels, index)
    return {"seat": index, "pilot": _pilot(rhapi, pilot_id), "frequency": _at(frequencies, index) or 0,
            "band": band or None, "channel": channel if band else None}


def build_state(rhapi, plugin_version):
    pilot_ids = rhapi.race.pilots or {}  # RotorHazard 4.5: a dict by seat; its docs: a list by seat
    freqs = _frequencies(rhapi)
    return {
        "format": FORMAT_VERSION,
        "plugin": plugin_version,
        "heat": _heat(rhapi),
        "status": _status(rhapi.race.status),
        "seats": [_seat(rhapi, i, pilot_ids, freqs) for i in range(len(rhapi.interface.seats))],
    }
