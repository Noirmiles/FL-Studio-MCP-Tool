"""The short list of tools, and reaching the others through it."""
import json

import anyio
import pytest
from mcp import Client

from fltune import mcp_server, tool_list
from fltune.fl_client import FLClient
from tests.test_mcp_server import TOOLS, call, fl  # noqa: F401

HELPERS = {"more_tools", "run_reading_tool", "run_tool"}


def listed(server):
    async def go():
        async with Client(server) as c:
            return (await c.list_tools()).tools
    return anyio.run(go)


def test_every_tool_is_listed_or_named_once(call):  # noqa: F811
    more = [n for names in tool_list.MORE.values() for n in names]
    assert len(more) == len(set(more)) and not set(more) & set(tool_list.EVERYDAY)
    assert set(more) | set(tool_list.EVERYDAY) == TOOLS | HELPERS
    assert {t.name for t in call.server._tool_manager.list_tools()} == TOOLS | HELPERS
    about = next(t for t in listed(call.server) if t.name == "more_tools").description
    assert all(n in about for n in more)


def test_the_list_stays_small(call):  # noqa: F811
    size = len(json.dumps([t.model_dump(by_alias=True, exclude_none=True) for t in listed(call.server)]))
    assert size < 31_000        # about 7,500 tokens; everything at once was 75,000 characters


def test_a_setting_lists_everything(tmp_path, monkeypatch):
    monkeypatch.setenv(tool_list.ALL_TOOLS, "1")
    server = mcp_server.build_server(FLClient(bridge_dir=tmp_path), require_wake=False)
    assert {t.name for t in listed(server)} == TOOLS | HELPERS


def test_details_on_request(call):  # noqa: F811
    told = call("more_tools", names=["Playback", "edit_clips"])["tools"]
    assert [t["tool"] for t in told] == [*tool_list.MORE["Playback"], "edit_clips"]
    assert told[0]["arguments"]["required"] == ["bpm"]
    assert "no tool bananas" in call.error("more_tools", names=["bananas"])


def test_running_an_unlisted_tool(call):  # noqa: F811
    assert call("run_tool", tool="set_tempo", arguments={"bpm": 98}) and call("get_mixer")["tempo"] == 98
    assert call("undo_last")["ok"]
    assert call("run_reading_tool", tool="get_patterns") == call("get_patterns")


def test_wrong_use_changes_nothing_and_says_what_is_right(call):  # noqa: F811
    assert "changes something" in call.error("run_reading_tool", tool="set_tempo", arguments={"bpm": 98})
    wrong = call.error("run_tool", tool="set_tempo", arguments={"speed": 98})
    assert "has no speed" in wrong and '"bpm"' in wrong
    for name in ("run_plan", "run_tool", "nothing"):
        assert "There is no tool" in call.error("run_tool", tool=name)
    assert "track 999" in call.error("run_reading_tool", tool="get_track", arguments={"track": 999})


def test_advice_only_holds_for_unlisted_tools_too(call):  # noqa: F811
    call("run_reading_tool", tool="allow_changes", arguments={"allowed": False})
    assert "switched off" in call.error("run_tool", tool="set_tempo", arguments={"bpm": 98})
    assert call("run_reading_tool", tool="allow_changes", arguments={"allowed": True})["changes_allowed"]


def test_a_shorter_schema_still_says_the_same():
    long = {"properties": {"a": {"anyOf": [{"type": "integer", "minimum": 0}, {"type": "null"}], "default": None, "description": "x"},
                           "b": {"anyOf": [{"type": "integer"}, {"type": "string"}, {"type": "null"}], "default": None},
                           "c": {"type": "boolean", "default": False}}, "required": [], "type": "object"}
    assert tool_list._short(long)["properties"] == {
        "a": {"type": "integer", "minimum": 0, "description": "x"}, "b": {"anyOf": [{"type": "integer"}, {"type": "string"}]},
        "c": {"type": "boolean", "default": False}}


@pytest.mark.parametrize("name", ["mix it", "what's this"])
def test_names_are_checked(call, name):  # noqa: F811
    assert "There is no tool" in call.error("run_reading_tool", tool=name)
