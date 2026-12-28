"""Which tools an AI app gets to read, and how the others are reached.

An app sends the whole list to the AI with every message, so it holds the tools most
requests need. The rest are named in more_tools, which gives their details when asked,
and run_reading_tool and run_tool run them. Set FLTUNE_ALL_TOOLS to 1 to list everything.
"""
import json
import os
from types import SimpleNamespace
from typing import Any, Optional

from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import CallToolResult, Tool
from pydantic import ValidationError

ALL_TOOLS = "FLTUNE_ALL_TOOLS"
EVERYDAY = (
    "fl_status", "get_project", "get_mixer", "get_track", "get_channels", "get_plugin_params", "set_plugin_params",
    "find_plugins", "add_effect", "add_instrument", "remove_effect", "set_track", "set_channel", "set_send", "sidechain",
    "shape_sound", "get_notes", "write_notes", "set_steps", "get_playlist", "edit_playlist", "automate", "transport",
    "watch_levels", "analyze_audio", "export_song", "search_mix_notes", "import_research", "undo_last", "run_plan",
    "more_tools", "run_reading_tool", "run_tool",
)
MORE = {
    "Mixer and effects": ("set_tracks", "group_tracks", "set_track_eq", "set_effect_enabled", "set_effect_mix", "list_choices",
                          "choose_preset", "list_presets", "find_presets", "add_preset", "check_project", "engineer_gear"),
    "Channels and patterns": ("get_patterns", "select_pattern", "clone_pattern", "edit_pattern", "get_steps", "set_step_details",
                              "remove_channel", "clone_channel", "rename", "play_note"),
    "Music": ("edit_notes", "compose", "import_midi", "export_midi", "audio_to_notes", "find_key_and_tempo"),
    "Samples": ("find_samples", "add_sample", "place_audio", "chop_sample", "flip_sample"),
    "Arrangement": ("edit_clips", "insert_bars", "remove_bars", "loop_bars", "get_markers", "add_marker", "set_playlist_track",
                    "get_automation", "edit_automation"),
    "Playback": ("set_tempo", "set_swing", "set_time_signature", "set_playback", "record"),
    "Checking a mix": ("compare_reference", "check_masking", "review_export", "export_status", "export_project"),
    "FL Studio itself": ("look_at_fl", "show_in_fl", "recent_changes", "fl_history", "allow_changes", "get_error_report",
                         "fl_api_read", "fl_api_call"),
}


def _short(schema: Any) -> Any:
    """The same schema without what an AI can do without: "or null" for what may be left out anyway."""
    if isinstance(schema, list):
        return [_short(s) for s in schema]
    if not isinstance(schema, dict):
        return schema
    out = {k: _short(v) for k, v in schema.items() if not (k == "default" and v is None)}
    kinds = out.get("anyOf")
    if isinstance(kinds, list) and {"type": "null"} in kinds:
        left = [k for k in kinds if k != {"type": "null"}]
        del out["anyOf"]
        out = {**out, **left[0]} if len(left) == 1 else {**out, "anyOf": left}
    return out


def _details(tool: Any) -> dict[str, Any]:
    return {"tool": tool.name, "does": tool.description, "arguments": _short(tool.parameters)}


def register(s: SimpleNamespace) -> None:
    server, manager = s.server, s.server._tool_manager
    everything = os.environ.get(ALL_TOOLS, "").strip().lower() in ("1", "true", "yes", "on")

    def checked(name: str, arguments: dict[str, Any], reading: bool) -> None:
        known = manager.get_tool(name)
        if known is None or name in ("run_plan", "run_tool", "run_reading_tool", "more_tools"):
            raise ToolError(f"There is no tool {name} to run. more_tools has the names")
        if reading and not (known.annotations and known.annotations.read_only_hint):
            raise ToolError(f"{name} changes something, so use run_tool for it")
        extra = set(arguments) - set(known.parameters.get("properties", {}))
        wrong = f"it has no {', '.join(sorted(extra))}" if extra else ""
        try:
            if not wrong:
                known.fn_metadata.arg_model.model_validate(arguments)
        except ValidationError as exc:
            wrong = "; ".join(f"{'.'.join(map(str, e['loc']))}: {e['msg']}" for e in exc.errors()[:3])
        if wrong:
            raise ToolError(f"{name}: {wrong}. Its arguments: {json.dumps(_short(known.parameters), ensure_ascii=False)}")

    async def run(name: str, arguments: Optional[dict[str, Any]], reading: bool) -> CallToolResult:
        checked(name, arguments or {}, reading)
        return await server.call_tool(name, arguments or {})

    def more_tools(names: list[str]) -> dict[str, Any]:
        known = {t.name: t for t in manager.list_tools()}
        wanted = [n for name in names for n in MORE.get(name, (name,))]
        missing = [n for n in wanted if n not in known]
        if missing or not wanted:
            raise ToolError(f"There is no tool {', '.join(missing) or 'named'}. Pass names from this tool's description")
        return {"tools": [_details(known[n]) for n in dict.fromkeys(wanted)]}

    more_tools.__doc__ = ("What other tools do and which arguments they take. Pass their names, or a group's name. Then use "
                          "run_reading_tool for a tool that only reads, run_tool for the others, or run_plan for several.\n\n"
                          + "\n".join(f"{group}: {', '.join(names)}" for group, names in MORE.items()))
    server.tool(annotations=s.READ)(more_tools)

    @server.tool(annotations=s.READ)
    async def run_reading_tool(tool: str, arguments: Optional[dict[str, Any]] = None) -> CallToolResult:
        """Run one of the tools named in more_tools that only reads."""
        return await run(tool, arguments, True)

    @server.tool(annotations=s.DELETE)
    async def run_tool(tool: str, arguments: Optional[dict[str, Any]] = None) -> CallToolResult:
        """Run one of the tools named in more_tools. With wrong arguments, nothing runs and it says which it takes."""
        return await run(tool, arguments, False)

    async def list_tools() -> list[Tool]:
        listed = {t.name: t for t in manager.list_tools()}
        names = listed if everything else [n for n in EVERYDAY if n in listed]
        return [Tool(name=n, description=listed[n].description, input_schema=_short(listed[n].parameters),
                     annotations=listed[n].annotations) for n in names]
    server.list_tools = list_tools
