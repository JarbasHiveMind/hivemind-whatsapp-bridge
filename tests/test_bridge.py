"""Unit tests: construct the bridge offline and drive it with mocks.

No live WhatsApp Cloud API call or HiveMind connection is made. A
pre-built mock requests.Session and a pre-built mock
HiveMessageBusClient are injected so the bridge never touches the
network.
"""
import hashlib
import hmac
import json
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient

APP_SECRET = "meta-app-secret"


def _post(bridge, event):
    """Send ``event`` with the signature that Meta adds."""
    body = json.dumps(event).encode()
    digest = hmac.new(APP_SECRET.encode(), body, hashlib.sha256).hexdigest()
    return TestClient(bridge.app).post(
        "/webhook", content=body, headers={"X-Hub-Signature-256": f"sha256={digest}"})


def _make_bridge(**kwargs):
    from hivemind_whatsapp_bridge import HiveMindWhatsappBridge

    fake_client = MagicMock(name="HiveMessageBusClient")
    fake_session = MagicMock(name="requests.Session")
    fake_resp = MagicMock()
    fake_resp.raise_for_status = MagicMock()
    fake_session.post.return_value = fake_resp

    bridge = HiveMindWhatsappBridge(client=fake_client, session=fake_session,
                                    verify_token="secret", app_secret=APP_SECRET, **kwargs)
    return bridge, fake_client, fake_session


def _cloud_api_payload(text="turn on the lights", sender="15551234567", msg_type="text"):
    message = {"from": sender, "type": msg_type}
    if msg_type == "text":
        message["text"] = {"body": text}
    return {
        "entry": [{
            "changes": [{
                "value": {"messages": [message]},
            }],
        }],
    }


def test_import_package_and_version():
    import hivemind_whatsapp_bridge
    from hivemind_whatsapp_bridge.version import __version__

    assert isinstance(__version__, str)
    assert __version__
    assert hivemind_whatsapp_bridge.platform.startswith("HiveMindWhatsappBridge")


def test_construct_bridge_without_connecting():
    bridge, fake_client, fake_session = _make_bridge()
    assert bridge._connected is False
    fake_client.connect.assert_not_called()


def test_credentials_required_without_injected_session():
    from hivemind_whatsapp_bridge import HiveMindWhatsappBridge

    with pytest.raises(ValueError, match="phone_number_id"):
        HiveMindWhatsappBridge(app_secret=APP_SECRET, client=MagicMock())


@pytest.mark.parametrize("app_secret", [None, ""])
def test_app_secret_is_always_required(app_secret):
    """Without it no signature can be checked."""
    from hivemind_whatsapp_bridge import HiveMindWhatsappBridge

    with pytest.raises(ValueError, match="app_secret"):
        HiveMindWhatsappBridge(app_secret=app_secret, client=MagicMock(),
                               session=MagicMock())


# printf '{"entry": []}' | openssl dgst -sha256 -hmac meta-app-secret
OPENSSL_DIGEST = "4492d9c25a74890aff84fe2340fd69f133de7f2146e4dec3bac5bcd85be90ed2"


@pytest.mark.parametrize("signature, status", [
    (f"sha256={OPENSSL_DIGEST}", 200),
    (OPENSSL_DIGEST, 403),
    (f"sha1={OPENSSL_DIGEST}", 403),
    (f"sha256={OPENSSL_DIGEST[:-1]}", 403),
    ("sha256=", 403),
    ("", 403),
    ("sha256=é".encode(), 403),
])
def test_signature_header(signature, status):
    bridge, _, _ = _make_bridge()
    resp = TestClient(bridge.app).post("/webhook", content=b'{"entry": []}',
                                       headers={"X-Hub-Signature-256": signature})
    assert resp.status_code == status


def test_the_signature_covers_the_bytes_that_were_sent():
    """`json.dumps` of this body adds a space, and then the digest is different."""
    # printf '{"entry":[]}' | openssl dgst -sha256 -hmac meta-app-secret
    digest = "afd29cf60a0538787bef1d5c82c0253e6f8782f3957bbb07b00698376010f8d7"
    bridge, _, _ = _make_bridge()
    resp = TestClient(bridge.app).post("/webhook", content=b'{"entry":[]}',
                                       headers={"X-Hub-Signature-256": f"sha256={digest}"})
    assert resp.status_code == 200


def test_an_unsigned_body_is_not_parsed():
    bridge, _, _ = _make_bridge()
    resp = TestClient(bridge.app).post("/webhook", content=b"not json")
    assert resp.status_code == 403


def _run_command(monkeypatch, *options):
    from click.testing import CliRunner

    from hivemind_whatsapp_bridge import __main__ as cli

    served = []
    monkeypatch.setattr("hivemind_whatsapp_bridge.HiveMessageBusClient", MagicMock())
    monkeypatch.setattr(cli.uvicorn, "run", lambda app, **kwargs: served.append(app))
    result = CliRunner().invoke(cli.main, [
        "--whatsapp-phone-number-id", "1", "--whatsapp-access-token", "token",
        "--whatsapp-verify-token", "verify", *options])
    return result, served


def test_command_line_app_secret_reaches_the_signature_check(monkeypatch):
    result, served = _run_command(monkeypatch, "--whatsapp-app-secret", APP_SECRET)

    assert result.exit_code == 0, result.output
    resp = TestClient(served[0]).post(
        "/webhook", content=b'{"entry": []}',
        headers={"X-Hub-Signature-256": f"sha256={OPENSSL_DIGEST}"})
    assert resp.status_code == 200


def test_command_line_does_not_start_without_the_app_secret(monkeypatch):
    result, served = _run_command(monkeypatch)

    assert result.exit_code == 2
    assert "--whatsapp-app-secret" in result.output
    assert served == []


def test_connect_hivemind_calls_connect_once_and_registers_handlers():
    """connect_hivemind() must call connect() exactly once, never run_forever()."""
    bridge, fake_client, fake_session = _make_bridge()
    bridge.connect_hivemind()

    fake_client.connect.assert_called_once_with(site_id="whatsapp",
                                                 handshake_max_retries=10)
    fake_client.run_forever.assert_not_called()
    assert bridge._connected is True
    registered = {call.args[0] for call in fake_client.on_mycroft.call_args_list}
    assert registered == {"speak", "hive.complete_intent_failure"}


def test_connect_hivemind_bounds_handshake_retries_so_it_cannot_hang():
    """A stalled/unreachable hub must not block connect() forever.

    hivemind-bus-client's own default (handshake_max_retries=None) retries
    indefinitely; the bridge must always pass a finite bound.
    """
    from hivemind_whatsapp_bridge import DEFAULT_HANDSHAKE_MAX_RETRIES

    bridge, fake_client, fake_session = _make_bridge()
    bridge.connect_hivemind()

    _, kwargs = fake_client.connect.call_args
    assert kwargs.get("handshake_max_retries") is not None
    assert kwargs["handshake_max_retries"] == DEFAULT_HANDSHAKE_MAX_RETRIES


def test_webhook_verification_echoes_challenge_on_matching_token():
    bridge, fake_client, fake_session = _make_bridge()
    client = TestClient(bridge.app)

    resp = client.get("/webhook", params={
        "hub.mode": "subscribe", "hub.verify_token": "secret",
        "hub.challenge": "12345",
    })
    assert resp.status_code == 200
    assert resp.text == "12345"


def test_webhook_verification_rejects_mismatched_token():
    bridge, fake_client, fake_session = _make_bridge()
    client = TestClient(bridge.app)

    resp = client.get("/webhook", params={
        "hub.mode": "subscribe", "hub.verify_token": "wrong",
        "hub.challenge": "12345",
    })
    assert resp.status_code == 403


def test_inbound_text_message_forwarded_to_hivemind_after_connect():
    from hivemind_bus_client import HiveMessage, HiveMessageType

    bridge, fake_client, fake_session = _make_bridge()
    bridge.connect_hivemind()

    resp = _post(bridge, _cloud_api_payload(
        text="turn on the lights", sender="15551234567"))

    assert resp.status_code == 200
    fake_client.emit.assert_called_once()
    sent = fake_client.emit.call_args[0][0]
    assert isinstance(sent, HiveMessage)
    assert sent.msg_type == HiveMessageType.BUS
    payload = sent.payload
    assert payload.msg_type == "recognizer_loop:utterance"
    assert payload.data["utterances"] == ["turn on the lights"]
    assert payload.context["from_number"] == "15551234567"
    assert payload.context["session"]["session_id"] == "whatsapp-15551234567"


def test_no_forward_before_hivemind_connected():
    bridge, fake_client, fake_session = _make_bridge()
    # deliberately not calling bridge.connect_hivemind()

    resp = _post(bridge, _cloud_api_payload())

    assert resp.status_code == 200
    fake_client.emit.assert_not_called()


def test_non_text_message_is_ignored():
    bridge, fake_client, fake_session = _make_bridge()
    bridge.connect_hivemind()

    resp = _post(bridge, _cloud_api_payload(msg_type="image"))

    assert resp.status_code == 200
    fake_client.emit.assert_not_called()


def test_speak_sends_message_to_originating_number():
    from ovos_bus_client.message import Message

    bridge, fake_client, fake_session = _make_bridge()
    msg = Message("speak", {"utterance": "hi there"}, {"from_number": "15551234567"})
    bridge.handle_speak(msg)

    fake_session.post.assert_called_once()
    args, kwargs = fake_session.post.call_args
    assert kwargs["json"]["to"] == "15551234567"
    assert kwargs["json"]["text"]["body"] == "hi there"


def test_speak_with_no_from_number_is_ignored():
    from ovos_bus_client.message import Message

    bridge, fake_client, fake_session = _make_bridge()
    msg = Message("speak", {"utterance": "hi"}, {})
    bridge.handle_speak(msg)
    fake_session.post.assert_not_called()


def test_intent_failure_sends_fallback_message():
    from ovos_bus_client.message import Message

    bridge, fake_client, fake_session = _make_bridge()
    msg = Message("hive.complete_intent_failure", {}, {"from_number": "15551234567"})
    bridge.handle_intent_failure(msg)

    fake_session.post.assert_called_once()
    _, kwargs = fake_session.post.call_args
    assert kwargs["json"]["to"] == "15551234567"
    assert "don't know" in kwargs["json"]["text"]["body"]


def test_send_message_http_error_is_caught():
    bridge, fake_client, fake_session = _make_bridge()
    fake_session.post.side_effect = RuntimeError("network error")

    bridge.send_message("hello", "15551234567")  # must not raise
