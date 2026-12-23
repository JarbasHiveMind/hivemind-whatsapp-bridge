"""Only a request that Meta signed reaches the assistant.

The bridge runs its real HiveMind client against a real hivemind-core on a
loopback port. Only the outbound client of Meta is a mock.
"""
import hashlib
import hmac
import json
from queue import Queue
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient
from hivemind_bus_client.message import HiveMessageType
from hivescope import Link, TopologyBuilder

from hivemind_whatsapp_bridge import HiveMindWhatsappBridge

ACCESS_KEY = "bridge-access-key"
PASSWORD = "pinned-horse-battery-staple-92"
APP_SECRET = "meta-app-secret"
ALLOWED = ["recognizer_loop:utterance"]


@pytest.fixture
def topology(tmp_path, monkeypatch):
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))
    topology = TopologyBuilder()
    yield topology
    topology.stop_all()


@pytest.fixture
def server(topology):
    server = topology.add_master("M0", use_loopback=True)
    server.register_satellite(ACCESS_KEY, password=PASSWORD, allowed_types=ALLOWED)
    return server


@pytest.fixture
def other_satellite(topology, server):
    satellite = topology.add_satellite("S1", server, link=Link(), allowed_types=ALLOWED)
    topology.start_all()
    return satellite


@pytest.fixture
def utterances(server):
    """Each utterance that reaches the OVOS bus."""
    received = Queue()
    server.agent_protocol.bus.on("recognizer_loop:utterance", received.put)
    return received


@pytest.fixture
def bridge(server, other_satellite):
    port = int(server.network_protocol.url.rstrip("/").rsplit(":", 1)[1])
    bridge = HiveMindWhatsappBridge(session=MagicMock(),
                                    key=ACCESS_KEY, password=PASSWORD,
                                    host="ws://127.0.0.1", port=port)
    bridge.connect_hivemind()
    yield bridge
    bridge.stop()


def _sign(body, app_secret=APP_SECRET):
    """The algorithm of https://developers.facebook.com/docs/graph-api/webhooks/getting-started"""
    digest = hmac.new(app_secret.encode(), body, hashlib.sha256).hexdigest()
    return {"X-Hub-Signature-256": f"sha256={digest}"}


def _event(text, sender="15550001111"):
    message = {"from": sender, "type": "text", "text": {"body": text}}
    return json.dumps({"entry": [{"changes": [{"value": {"messages": [message]}}]}]}).encode()


@pytest.mark.xfail(strict=True, raises=AssertionError, reason="hivemind-whatsapp-bridge#14")
def test_a_request_that_meta_did_not_sign_is_refused(bridge, utterances):
    web = TestClient(bridge.app)
    unsigned = web.post("/webhook", content=_event("no signature"))
    wrong = web.post("/webhook", content=_event("wrong secret"),
                     headers=_sign(_event("wrong secret"), app_secret="guess"))
    changed = web.post("/webhook", content=_event("changed text"),
                       headers=_sign(_event("signed text")))
    web.post("/webhook", content=_event("signed"), headers=_sign(_event("signed")))

    # one connection keeps the order, so a refused text would arrive first
    assert utterances.get(timeout=30).data["utterances"] == ["signed"]
    assert utterances.empty()
    assert [r.status_code for r in (unsigned, wrong, changed)] == [403, 403, 403]


def test_a_signed_request_is_answered_to_its_sender_only(bridge, server, other_satellite,
                                                         utterances):
    event = _event("what time is it")
    response = TestClient(bridge.app).post("/webhook", content=event, headers=_sign(event))

    assert response.status_code == 200
    utterance = utterances.get(timeout=30)
    assert utterance.data["utterances"] == ["what time is it"]

    replied = Queue()
    bridge.session.post.side_effect = lambda url, **sent: replied.put(sent["json"])
    server.emit_on_bus(utterance.reply("speak", {"utterance": "noon"}))
    reply = replied.get(timeout=30)
    assert (reply["to"], reply["text"]["body"]) == ("15550001111", "noon")
    other_satellite.recorder.assert_not_received(HiveMessageType.BUS.value)
