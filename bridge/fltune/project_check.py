"""Looks through a project for what usually goes wrong in a mix, without playing it."""
from __future__ import annotations

import math
import re
from collections import defaultdict
from typing import Callable, Optional

from fltune.fl_client import ChannelStrip, RoutingInfo, SlotInfo, TrackInfo

EQ = "Fruity Parametric EQ 2"
GROUPS = {
    "drums": re.compile(r"\b(drums?|kicks?|snares?|claps?|hats?|hi-?hats?|hihats?|percs?|percussion|toms?|cymbals?|crash|ride|shakers?|rims?|breaks?)\b", re.I),
    "vocals": re.compile(r"\b(vocals?|vox|voice|lead vox|ad-?libs?|harmon(y|ies)|backing vocals?|bgvs?|choir)\b", re.I),
    "bass": re.compile(r"\b(bass(line)?|808s?|sub)\b", re.I),
}
UNNAMED = re.compile(r"(?:(?:Insert|Track) \d+|Current|)")        # FL gives no name to the "current" track


def group_of(name: str) -> Optional[str]:
    return next((g for g, pattern in GROUPS.items() if pattern.search(name)), None)


def feeds(routes: dict[int, list[RoutingInfo]]) -> dict[int, set[int]]:
    into: dict[int, set[int]] = defaultdict(set)
    for src, sends in routes.items():
        for r in sends:
            into[r.dst].add(src)
    return into


def check(tracks: list[TrackInfo], rack: list[ChannelStrip], chains: dict[int, list[SlotInfo]],
          routes: dict[int, list[RoutingInfo]], boosts: Callable[[int], list[tuple[float, float]]]) -> list[dict]:
    """`boosts` gives (Hz, dB) for each band turned up in a track's Parametric EQ 2."""
    found: list[dict] = []

    def add(problem: str, why: str, tool: str = "", **arguments) -> None:
        found.append({"problem": problem, "why": why, **({"fix": {"tool": tool, "arguments": arguments}} if tool else {})})
    names = {t.idx: t.name for t in tracks}
    into = feeds(routes)
    playing = defaultdict(list)
    for c in rack:
        if c.mixer_track is not None:
            playing[c.mixer_track].append(c)
    straight = [c for c in playing[0] if c.plugin_name or c.volume]
    if len(straight) > 1:
        first = max([0, *(t for t in playing), *(i for i, n in names.items() if i and not UNNAMED.fullmatch(n))]) + 1
        add(f"{len(straight)} channels go straight to the master: {', '.join(c.name.strip() for c in straight[:8])}",
            "They can't be mixed or given effects on their own.", "set_channel",
            channel=straight[0].index + 1, name=straight[0].name, mixer_track=first)
    for track, channels in sorted(playing.items()):
        if track and len(channels) > 1 and len({group_of(c.name) for c in channels}) > 1:
            add(f"Track {track} ({names.get(track, '')}) is shared by {', '.join(c.name.strip() for c in channels[:6])}",
                "Different kinds of sounds on one track get the same EQ and compression.")
    for t in tracks:
        effects = [s.plugin_name for s in chains.get(t.idx, []) if s.plugin_name]
        if t.idx and effects and not playing[t.idx] and not into[t.idx]:
            add(f"Track {t.idx} ({t.name}) has {', '.join(effects[:3])}, but no channel or track plays into it",
                "It costs processing power for nothing, unless it records an input.")
        if t.soloed and t.idx:
            add(f"{t.name} is soloed", "Everything else is silent.", "set_track", track=t.idx, soloed=False)
        elif t.muted and t.idx and (playing[t.idx] or into[t.idx]):
            add(f"{t.name} is muted", "Check that this is wanted before exporting.", "set_track", track=t.idx, muted=False)
        if t.volume_db is not None and t.volume_db > 3:
            add(f"{t.name}'s fader is at +{t.volume_db:.1f} dB", "The sound may be too quiet before the fader. "
                "Raise the channel or the plugin's output instead, and there is room to mix again.")
        if t.idx and routes.get(t.idx) is not None and not routes[t.idx] and playing[t.idx]:
            add(f"{t.name} isn't sent anywhere", "It can't be heard.", "set_send", from_track=t.idx, to_track=0)
    for group, pattern in GROUPS.items():
        members = [t.idx for t in tracks if t.idx and pattern.search(t.name) and playing[t.idx]]
        buses = [{r.dst for r in routes.get(i, []) if r.dst} for i in members]
        if len(members) >= 3 and not set.intersection(*buses):
            add(f"{len(members)} {group} tracks have no group: {', '.join(names[i] for i in members)}",
                "One group track sets their level and glue together.", "group_tracks", tracks=members, name=group.capitalize())
    raised = [(t.idx, hz, db) for t in tracks if any(s.plugin_name == EQ for s in chains.get(t.idx, [])) for hz, db in boosts(t.idx)]
    for i, (a, hz, db) in enumerate(raised):
        for b, other_hz, other_db in raised[i + 1:]:
            if a != b and a and b and abs(math.log2(hz / other_hz)) < 1 / 3 and min(db, other_db) >= 2:
                add(f"{names[a]} and {names[b]} are both turned up around {round((hz * other_hz) ** 0.5)} Hz",
                    "They fight for the same place. Turn one of them down there.")
    return found
