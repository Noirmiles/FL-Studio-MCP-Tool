import socket

import pytest

from app.fl_client import FLClient, FLClientError, PluginInfo, ParamInfo
from tests.mock_fl_server import MockFLServer


def _client_for(server: MockFLServer) -> FLClient:
    return FLClient(host="127.0.0.1", port=server.port, timeout_s=2.0)


def test_get_selected_plugin_returns_loaded_plugin():
    def handler(req):
        assert req == {"op": "get_selected_plugin"}
        return {
            "status": "ok",
            "track": 3,
            "slot": 1,
            "plugin_name": "FabFilter Pro-Q 3",
            "params": [
                {"index": 0, "name": "Band 1 Freq", "value": 0.234},
                {"index": 1, "name": "Band 1 Gain", "value": 0.500},
            ],
        }

    with MockFLServer(handler) as server:
        client = _client_for(server)
        info = client.get_selected_plugin()

    assert info.plugin_name == "FabFilter Pro-Q 3"
    assert info.track == 3
    assert info.slot == 1
    assert info.params == [
        ParamInfo(index=0, name="Band 1 Freq", value=0.234),
        ParamInfo(index=1, name="Band 1 Gain", value=0.500),
    ]


def test_get_selected_plugin_returns_empty_when_no_plugin():
    def handler(req):
        return {"status": "ok", "track": 0, "slot": 0, "plugin_name": None, "params": []}

    with MockFLServer(handler) as server:
        client = _client_for(server)
        info = client.get_selected_plugin()

    assert info.plugin_name is None
    assert info.params == []


def test_error_status_raises():
    def handler(req):
        return {"status": "error", "message": "no FL session"}

    with MockFLServer(handler) as server:
        client = _client_for(server)
        with pytest.raises(FLClientError) as exc:
            client.get_selected_plugin()

    assert "no FL session" in str(exc.value)


def test_connection_refused_raises():
    # Pick a port nothing is listening on
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()

    client = FLClient(host="127.0.0.1", port=port, timeout_s=1.0)
    with pytest.raises(FLClientError):
        client.get_selected_plugin()


def test_timeout_raises():
    # Handler sleeps longer than the client's timeout
    import time

    def slow(req):
        time.sleep(2.0)
        return {"status": "ok", "plugin_name": None, "params": []}

    with MockFLServer(slow) as server:
        client = FLClient(host="127.0.0.1", port=server.port, timeout_s=0.5)
        with pytest.raises(FLClientError):
            client.get_selected_plugin()
