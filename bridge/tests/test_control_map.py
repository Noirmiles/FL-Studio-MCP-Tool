"""The control map in docs must match the tools, and its totals its rows."""
import re

from tests.test_mcp_server import TOOLS
from tools import control_map

TEXT = control_map.MAP.read_text(encoding="utf-8")
ROWS = [row for rows in control_map.areas(TEXT).values() for row in rows]
# not about controlling FL Studio
OTHER = {"fl_status", "get_error_report", "search_mix_notes", "import_research", "chop_sample", "flip_sample", "run_plan", "allow_changes", "look_at_fl", "show_in_fl",
         "fl_api_read", "fl_api_call"}


def test_totals_and_badge_are_current():
    text, badge = control_map.update(TEXT)
    assert text == TEXT and badge == control_map.BADGE.read_text(encoding="utf-8"), "run tools/control_map.py"


def test_working_controls_name_a_tool_we_have():
    for name, status, how in ROWS:
        if status != "no":
            assert set(re.findall(r"`(\w+)`", how)) & TOOLS, name


def test_every_tool_is_on_the_map():
    used = {t for _, status, how in ROWS if status != "no" for t in re.findall(r"`(\w+)`", how)}
    assert used <= TOOLS
    assert TOOLS - used == OTHER


def test_percent_rounds_down():
    row = ("x", "yes", "")
    assert control_map.percent([row] * 199 + [("y", "partly", "")]) == 99
    assert control_map.percent([row]) == 100
