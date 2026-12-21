"""The state FPV-PitScope reads from RotorHazard: current heat, its pilots and their channels, and the race status.

Pure: it only reads the rhapi object it is given, so it is tested without RotorHazard (tests/test_state.py).
"""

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
    name = getattr(heat, "name", "") if heat else ""
    return {"id": heat_id, "name": name or "Heat %d" % heat_id}  # RotorHazard shows unnamed heats like this


def _pilot(rhapi, pilot_id):
    if not pilot_id:
        return None
    pilot = rhapi.db.pilot_by_id(pilot_id)
    if not pilot:
        return None
    return {"id": pilot_id, "callsign": pilot.callsign or "", "name": pilot.name or ""}


def _seat(rhapi, index, node, pilot_ids):
    frequency = getattr(node, "frequency", 0) or 0
    band, channel = rhapi.utils.band_channel_for_frequency(frequency) if frequency else (None, None)
    pilot_id = pilot_ids[index] if index < len(pilot_ids) else 0
    return {"seat": index, "pilot": _pilot(rhapi, pilot_id), "frequency": frequency, "band": band, "channel": channel}


def build_state(rhapi, plugin_version):
    pilot_ids = list(rhapi.race.pilots or [])
    return {
        "format": FORMAT_VERSION,
        "plugin": plugin_version,
        "heat": _heat(rhapi),
        "status": _status(rhapi.race.status),
        "seats": [_seat(rhapi, i, node, pilot_ids) for i, node in enumerate(rhapi.interface.seats)],
    }
