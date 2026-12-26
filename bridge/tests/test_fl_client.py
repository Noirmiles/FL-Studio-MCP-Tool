from pathlib import Path

import pytest

from fltune.fl_client import FLClient, FLClientError, ParamInfo, PluginInfo
from fltune.fl_client import TrackInfo, SlotInfo, RoutingInfo, MixerState
from tests.fake_fl_filesystem import FakeFLFilesystem


def _client(tmp_path, timeout_s=2.0):
    return FLClient(bridge_dir=tmp_path, timeout_s=timeout_s, poll_interval_s=0.005)


def test_get_selected_plugin_returns_loaded_plugin(tmp_path):
    def handler(req):
        assert req["op"] == "get_selected_plugin"
        assert "id" in req
        return {
            "status": "ok",
            "track": 3,
            "slot": 1,
            "track_name": "Vocals",
            "plugin_name": "FabFilter Pro-Q 3",
            "params": [
                {"index": 0, "name": "Band 1 Freq", "value": 0.234, "display": "63 Hz"},
                {"index": 1, "name": "Band 1 Gain", "value": 0.500, "display": "0.0 dB"},
            ],
        }

    with FakeFLFilesystem(tmp_path, handler):
        info = _client(tmp_path).get_selected_plugin()

    assert info.plugin_name == "FabFilter Pro-Q 3"
    assert info.track == 3
    assert info.slot == 1
    assert info.track_name == "Vocals"
    assert info.params == [
        ParamInfo(index=0, name="Band 1 Freq", value=0.234, display="63 Hz"),
        ParamInfo(index=1, name="Band 1 Gain", value=0.500, display="0.0 dB"),
    ]


def test_get_selected_plugin_includes_track_name(tmp_path):
    def handler(req):
        return {
            "status": "ok",
            "track": 3,
            "slot": 1,
            "track_name": "Main Vocals",
            "plugin_name": "FabFilter Pro-Q 3",
            "params": [],
        }

    with FakeFLFilesystem(tmp_path, handler):
        info = _client(tmp_path).get_selected_plugin()

    assert info.track_name == "Main Vocals"


def test_get_selected_plugin_track_name_defaults_empty_when_omitted(tmp_path):
    """Back-compat: older FL bridge responses without track_name should not crash."""
    def handler(req):
        return {
            "status": "ok",
            "track": 0, "slot": 0,
            "plugin_name": None, "params": [],
        }

    with FakeFLFilesystem(tmp_path, handler):
        info = _client(tmp_path).get_selected_plugin()

    assert info.track_name == ""


def test_get_selected_plugin_back_compat_when_display_field_omitted(tmp_path):
    def handler(req):
        return {
            "status": "ok",
            "track": 0, "slot": 0,
            "plugin_name": "Old",
            "params": [{"index": 0, "name": "Knob", "value": 0.5}],  # no display
        }

    with FakeFLFilesystem(tmp_path, handler):
        info = _client(tmp_path).get_selected_plugin()

    assert info.params[0].display == ""


def test_get_selected_plugin_returns_empty_when_no_plugin(tmp_path):
    def handler(req):
        return {"status": "ok", "track": 0, "slot": 0, "plugin_name": None, "params": []}

    with FakeFLFilesystem(tmp_path, handler):
        info = _client(tmp_path).get_selected_plugin()

    assert info.plugin_name is None
    assert info.params == []


def test_error_status_raises(tmp_path):
    def handler(req):
        return {"status": "error", "message": "no FL session"}

    with FakeFLFilesystem(tmp_path, handler):
        with pytest.raises(FLClientError) as exc:
            _client(tmp_path).get_selected_plugin()

    assert "no FL session" in str(exc.value)


def test_bridge_dir_missing_raises(tmp_path):
    missing = tmp_path / "does-not-exist"
    client = FLClient(bridge_dir=missing, timeout_s=1.0)
    with pytest.raises(FLClientError) as exc:
        client.get_selected_plugin()
    assert "does not exist" in str(exc.value) or "not exist" in str(exc.value)


def test_timeout_raises_when_no_responder(tmp_path):
    # Bridge dir exists, but no FakeFLFilesystem is running to answer.
    client = FLClient(bridge_dir=tmp_path, timeout_s=0.3, poll_interval_s=0.01)
    with pytest.raises(FLClientError) as exc:
        client.get_selected_plugin()
    assert "Timed out" in str(exc.value) or "timed out" in str(exc.value).lower()


def test_malformed_params_raises_client_error(tmp_path):
    def handler(req):
        return {
            "status": "ok",
            "track": 1, "slot": 0, "plugin_name": "Bad",
            "params": [{"index": 0}],  # missing 'name' and 'value'
        }

    with FakeFLFilesystem(tmp_path, handler):
        with pytest.raises(FLClientError) as exc:
            _client(tmp_path).get_selected_plugin()

    assert "unexpected response shape" in str(exc.value)


def test_set_param_succeeds(tmp_path):
    received = []
    def handler(req):
        received.append(req)
        return {"status": "ok"}

    with FakeFLFilesystem(tmp_path, handler):
        _client(tmp_path).set_param(5, 0.732)

    assert len(received) == 1
    assert received[0]["op"] == "set_param"
    assert received[0]["param_index"] == 5
    assert received[0]["value"] == 0.732


def test_set_param_out_of_range_raises_value_error(tmp_path):
    # Local validation — must NOT contact FL
    client = FLClient(bridge_dir=tmp_path, timeout_s=1.0)
    with pytest.raises(ValueError) as exc:
        client.set_param(0, 1.5)
    assert "0.0" in str(exc.value) or "[0.0, 1.0]" in str(exc.value)


def test_set_param_error_response_raises_client_error(tmp_path):
    def handler(req):
        return {"status": "error", "message": "param 5 not found"}

    with FakeFLFilesystem(tmp_path, handler):
        with pytest.raises(FLClientError) as exc:
            _client(tmp_path).set_param(5, 0.5)
    assert "param 5 not found" in str(exc.value)


def test_get_selected_plugin_with_explicit_track_slot(tmp_path):
    received = []
    def handler(req):
        received.append(req)
        return {"status": "ok", "track": 5, "slot": 2,
                "plugin_name": "Test", "params": []}

    with FakeFLFilesystem(tmp_path, handler):
        _client(tmp_path).get_selected_plugin(track=5, slot=2)

    assert received[0]["track"] == 5
    assert received[0]["slot"] == 2


def test_get_selected_plugin_without_args_omits_them(tmp_path):
    received = []
    def handler(req):
        received.append(req)
        return {"status": "ok", "track": 0, "slot": 0,
                "plugin_name": None, "params": []}

    with FakeFLFilesystem(tmp_path, handler):
        _client(tmp_path).get_selected_plugin()

    assert "track" not in received[0]
    assert "slot" not in received[0]


def test_set_param_with_explicit_track_slot(tmp_path):
    received = []
    def handler(req):
        received.append(req)
        return {"status": "ok"}

    with FakeFLFilesystem(tmp_path, handler):
        _client(tmp_path).set_param(3, 0.5, track=7, slot=2)

    assert received[0]["track"] == 7
    assert received[0]["slot"] == 2
    assert received[0]["param_index"] == 3
    assert received[0]["value"] == 0.5


def test_dataclass_shapes_exist():
    t = TrackInfo(idx=3, name="Vocals", volume=0.8, pan=0.5, muted=False, soloed=False)
    s = SlotInfo(slot=1, plugin_name="Pro-Q 3", param_count=24)
    r = RoutingInfo(src=3, dst=125, level=1.0)
    m = MixerState(
        focused_track=3,
        is_playing=False,
        tempo=140.0,
        tracks=[t],
        master_chain=[s],
        routing=[r],
    )
    assert m.tracks[0].name == "Vocals"
    assert m.master_chain[0].plugin_name == "Pro-Q 3"
    assert m.routing[0].dst == 125


def test_get_all_tracks(tmp_path):
    def handler(req):
        assert req["op"] == "get_all_tracks"
        return {
            "status": "ok",
            "tracks": [
                {"idx": 0, "name": "Master", "volume": 0.78, "pan": 0.5, "muted": False, "soloed": False},
                {"idx": 1, "name": "Kick",   "volume": 0.65, "pan": 0.5, "muted": False, "soloed": False},
                {"idx": 2, "name": "Bass",   "volume": 0.70, "pan": 0.5, "muted": False, "soloed": False},
            ],
        }

    with FakeFLFilesystem(tmp_path, handler):
        tracks = _client(tmp_path).get_all_tracks()

    assert len(tracks) == 3
    assert tracks[0].idx == 0
    assert tracks[0].name == "Master"
    assert tracks[1].name == "Kick"
    assert tracks[2].volume == 0.70


def test_get_track_chain(tmp_path):
    def handler(req):
        assert req["op"] == "get_track_chain"
        assert req["track"] == 3
        return {
            "status": "ok",
            "track": 3,
            "slots": [
                {"slot": 0, "plugin_name": "Pro-Q 3",  "param_count": 24},
                {"slot": 2, "plugin_name": "bx_glue",  "param_count": 12},
            ],
        }

    with FakeFLFilesystem(tmp_path, handler):
        chain = _client(tmp_path).get_track_chain(3)

    assert len(chain) == 2
    assert chain[0].slot == 0
    assert chain[0].plugin_name == "Pro-Q 3"
    assert chain[1].slot == 2
    assert chain[1].param_count == 12


def test_get_routing(tmp_path):
    def handler(req):
        assert req["op"] == "get_routing"
        assert req["track"] == 3
        return {
            "status": "ok",
            "track": 3,
            "sends": [
                {"src": 3, "dst": 125, "level": 1.0},
                {"src": 3, "dst": 10,  "level": 0.5},
            ],
        }

    with FakeFLFilesystem(tmp_path, handler):
        sends = _client(tmp_path).get_routing(3)

    assert len(sends) == 2
    assert sends[0].dst == 125
    assert sends[1].level == 0.5


def test_get_tempo(tmp_path):
    def handler(req):
        assert req["op"] == "get_tempo"
        return {"status": "ok", "tempo": 140.0}

    with FakeFLFilesystem(tmp_path, handler):
        bpm = _client(tmp_path).get_tempo()

    assert bpm == 140.0


def test_step_param_request_and_response(tmp_path):
    def handler(req):
        assert req["op"] == "step_param"
        assert req["param_index"] == 3
        assert req["direction"] == 1
        return {
            "status": "ok",
            "value": 0.55,
            "display": "SOFT",
            "changed": True,
        }
    with FakeFLFilesystem(tmp_path, handler):
        value, display, changed = _client(tmp_path).step_param(3, 1)
    assert value == 0.55
    assert display == "SOFT"
    assert changed is True


def test_step_param_rejects_bad_direction(tmp_path):
    with pytest.raises(ValueError):
        _client(tmp_path).step_param(3, 0)


def test_step_param_with_explicit_track_slot(tmp_path):
    received = []
    def handler(req):
        received.append(req)
        return {"status": "ok", "value": 0.4, "display": "HARD", "changed": False}

    with FakeFLFilesystem(tmp_path, handler):
        _client(tmp_path).step_param(0, -1, track=0, slot=9)

    assert received[0]["track"] == 0
    assert received[0]["slot"] == 9
    assert received[0]["direction"] == -1


def test_get_mixer_state(tmp_path):
    def handler(req):
        assert req["op"] == "get_mixer_state"
        return {
            "status": "ok",
            "focused_track": 3,
            "is_playing": True,
            "tempo": 140.0,
            "tracks": [
                {"idx": 0, "name": "Master", "volume": 0.78, "pan": 0.5, "muted": False, "soloed": False},
                {"idx": 3, "name": "Vocals", "volume": 0.70, "pan": 0.5, "muted": False, "soloed": False},
            ],
            "master_chain": [
                {"slot": 0, "plugin_name": "Pro-L 2", "param_count": 18},
            ],
            "routing": [
                {"src": 3, "dst": 0, "level": 1.0},
            ],
        }

    with FakeFLFilesystem(tmp_path, handler):
        state = _client(tmp_path).get_mixer_state()

    assert state.focused_track == 3
    assert state.is_playing is True
    assert state.tempo == 140.0
    assert len(state.tracks) == 2
    assert state.master_chain[0].plugin_name == "Pro-L 2"
    assert state.routing[0].src == 3


# ---- Mixer + transport write ops (Phase 3, Task 5) ---------------------

def test_set_track_volume(tmp_path):
    received = []
    def handler(req):
        received.append(req)
        return {"status": "ok"}
    with FakeFLFilesystem(tmp_path, handler):
        _client(tmp_path).set_track_volume(3, 0.75)
    assert received[0]["op"] == "set_track_volume"
    assert received[0]["track"] == 3
    assert received[0]["value"] == 0.75


def test_set_track_volume_rejects_out_of_range(tmp_path):
    with pytest.raises(ValueError):
        _client(tmp_path).set_track_volume(3, 1.5)


def test_set_track_pan(tmp_path):
    received = []
    def handler(req):
        received.append(req)
        return {"status": "ok"}
    with FakeFLFilesystem(tmp_path, handler):
        _client(tmp_path).set_track_pan(2, 0.3)
    assert received[0]["op"] == "set_track_pan"
    assert received[0]["track"] == 2
    assert received[0]["value"] == 0.3


def test_set_track_pan_rejects_out_of_range(tmp_path):
    with pytest.raises(ValueError):
        _client(tmp_path).set_track_pan(2, -0.1)


def test_mute_track(tmp_path):
    received = []
    def handler(req):
        received.append(req)
        return {"status": "ok"}
    with FakeFLFilesystem(tmp_path, handler):
        _client(tmp_path).mute_track(5, True)
        _client(tmp_path).mute_track(5, False)
    assert received[0]["op"] == "mute_track"
    assert received[0]["track"] == 5
    assert received[0]["on"] == 1
    assert received[1]["on"] == 0


def test_solo_track(tmp_path):
    received = []
    def handler(req):
        received.append(req)
        return {"status": "ok"}
    with FakeFLFilesystem(tmp_path, handler):
        _client(tmp_path).solo_track(7, True)
    assert received[0]["op"] == "solo_track"
    assert received[0]["track"] == 7
    assert received[0]["on"] == 1


def test_route_track(tmp_path):
    received = []
    def handler(req):
        received.append(req)
        return {"status": "ok"}
    with FakeFLFilesystem(tmp_path, handler):
        _client(tmp_path).route_track(1, 4, True)
        _client(tmp_path).route_track(1, 4, False)
    assert received[0]["op"] == "route_track"
    assert received[0]["src"] == 1
    assert received[0]["dst"] == 4
    assert received[0]["on"] == 1
    assert received[1]["on"] == 0


def test_set_route_send_level(tmp_path):
    received = []
    def handler(req):
        received.append(req)
        return {"status": "ok"}
    with FakeFLFilesystem(tmp_path, handler):
        _client(tmp_path).set_route_send_level(1, 4, 0.5)
    assert received[0]["op"] == "set_route_send_level"
    assert received[0]["src"] == 1
    assert received[0]["dst"] == 4
    assert received[0]["value"] == 0.5


def test_set_route_send_level_rejects_out_of_range(tmp_path):
    with pytest.raises(ValueError):
        _client(tmp_path).set_route_send_level(1, 4, 2.0)


def test_transport_play(tmp_path):
    received = []
    def handler(req):
        received.append(req)
        return {"status": "ok"}
    with FakeFLFilesystem(tmp_path, handler):
        _client(tmp_path).transport_play()
    assert received[0]["op"] == "transport_play"


def test_transport_stop(tmp_path):
    received = []
    def handler(req):
        received.append(req)
        return {"status": "ok"}
    with FakeFLFilesystem(tmp_path, handler):
        _client(tmp_path).transport_stop()
    assert received[0]["op"] == "transport_stop"


def test_transport_record(tmp_path):
    received = []
    def handler(req):
        received.append(req)
        return {"status": "ok"}
    with FakeFLFilesystem(tmp_path, handler):
        _client(tmp_path).transport_record(True)
        _client(tmp_path).transport_record(False)
    assert received[0]["op"] == "transport_record"
    assert received[0]["on"] == 1
    assert received[1]["on"] == 0


class _FakeMidoPorts:
    def __init__(self, names):
        self._names = names

    def get_output_names(self):
        return list(self._names)


def test_find_wake_port_is_case_insensitive(tmp_path):
    # Older setup docs told users to name the loopMIDI port "FLTune-MIDI"; the
    # default prefix is "FLTune-Midi". Both must resolve.
    client = _client(tmp_path)
    mido = _FakeMidoPorts(["Microsoft GS Wavetable Synth 0", "FLTune-MIDI 1"])
    assert client._find_wake_port(mido) == "FLTune-MIDI 1"


def test_find_wake_port_returns_none_and_warns_when_missing(tmp_path, caplog):
    client = _client(tmp_path)
    mido = _FakeMidoPorts(["Microsoft GS Wavetable Synth 0"])
    with caplog.at_level("WARNING", logger="fltune.fl_client"):
        assert client._find_wake_port(mido) is None
    assert "FLTune-Midi" in caplog.text


# ---- set_params batch ---------------------------------------------------

def test_set_params_sends_one_request_and_parses_results(tmp_path):
    received = []
    def handler(req):
        received.append(req)
        return {"status": "ok", "track": 3, "slot": 0, "results": [
            {"param_index": 1, "status": "ok", "value": 0.25, "display": "1.2 kHz"},
            {"param_index": 4, "status": "error", "message": "value must be 0.0..1.0"},
        ]}

    with FakeFLFilesystem(tmp_path, handler):
        results = _client(tmp_path).set_params([(1, 0.25), (4, 1.5)], track=3, slot=0).results

    assert len(received) == 1
    assert received[0]["op"] == "set_params"
    assert (received[0]["track"], received[0]["slot"]) == (3, 0)
    assert received[0]["writes"] == [
        {"param_index": 1, "value": 0.25},
        {"param_index": 4, "value": 1.5},
    ]
    assert results[0].ok and results[0].value == 0.25 and results[0].display == "1.2 kHz"
    assert not results[1].ok and "0.0..1.0" in results[1].error


def test_set_params_omits_track_slot_when_not_given(tmp_path):
    received = []
    def handler(req):
        received.append(req)
        return {"status": "ok", "results": [{"param_index": 0, "status": "ok", "value": 0.5}]}

    with FakeFLFilesystem(tmp_path, handler):
        _client(tmp_path).set_params([(0, 0.5)])

    assert "track" not in received[0] and "slot" not in received[0]


def test_set_params_empty_raises_value_error(tmp_path):
    # Local validation — must NOT contact FL
    with pytest.raises(ValueError):
        FLClient(bridge_dir=tmp_path, timeout_s=1.0).set_params([])


def test_set_params_result_count_mismatch_raises(tmp_path):
    def handler(req):
        return {"status": "ok", "results": [{"param_index": 0, "status": "ok", "value": 0.5}]}

    with FakeFLFilesystem(tmp_path, handler):
        with pytest.raises(FLClientError) as exc:
            _client(tmp_path).set_params([(0, 0.5), (1, 0.5)])
    assert "1 results for 2 writes" in str(exc.value)


def test_set_params_malformed_results_raise_client_error(tmp_path):
    def handler(req):
        return {"status": "ok", "results": [{"status": "ok"}]}  # no param_index

    with FakeFLFilesystem(tmp_path, handler):
        with pytest.raises(FLClientError) as exc:
            _client(tmp_path).set_params([(0, 0.5)])
    assert "unexpected set_params shape" in str(exc.value)


def _lock_responses(monkeypatch, times):
    """Refuse the first `times` reads of a response, as Windows does while it is written."""
    real, refused = Path.read_text, []

    def read_text(self, *args, **kwargs):
        if self.name.startswith("response.") and len(refused) < times:
            refused.append(self)
            raise PermissionError(13, "Permission denied", str(self))
        return real(self, *args, **kwargs)

    monkeypatch.setattr(Path, "read_text", read_text)


def test_a_briefly_locked_response_is_read_again(tmp_path, monkeypatch):
    _lock_responses(monkeypatch, 3)
    with FakeFLFilesystem(tmp_path, lambda req: {"status": "ok", "api_version": 40}):
        assert _client(tmp_path).get_info()["api_version"] == 40


def test_a_response_that_stays_locked_is_an_error(tmp_path, monkeypatch):
    _lock_responses(monkeypatch, 10_000)
    with FakeFLFilesystem(tmp_path, lambda req: {"status": "ok", "api_version": 40}):
        with pytest.raises(FLClientError, match="Could not read response file"):
            _client(tmp_path).get_info()
