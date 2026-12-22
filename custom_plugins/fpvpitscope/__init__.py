"""FPV-PitScope link: serves the current heat, its pilots, channels and laps, and the race status as JSON.

FPV-PitScope (https://github.com/Pwn3dP4nd4/FPV-PitScope) polls GET /fpvpitscope/state to follow the heat and to
start and stop its race monitor with RotorHazard. Read only: nothing here changes RotorHazard.
"""
import json
import logging
import os

from .state import build_state

logger = logging.getLogger(__name__)


def _version():
    with open(os.path.join(os.path.dirname(__file__), "manifest.json"), encoding="utf-8") as f:
        return json.load(f)["version"]


def initialize(rhapi):
    from flask import Blueprint, jsonify  # RotorHazard's own Flask; imported here so tests run without it

    version = _version()
    bp = Blueprint("fpvpitscope", __name__, url_prefix="/fpvpitscope")

    @bp.route("/state")
    def state():
        try:
            return jsonify(build_state(rhapi, version))
        except Exception as e:  # mid heat change the database can be in between: the client just asks again
            logger.warning("FPV-PitScope: state not available: %s", e)
            return jsonify({"error": str(e)}), 503

    rhapi.ui.blueprint_add(bp)
    logger.info("FPV-PitScope link %s: GET /fpvpitscope/state", version)
