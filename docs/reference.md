# Reference

<!-- agent-hint
covers: command options, message flow, limits, use from Python, tests
source: hivemind_whatsapp_bridge/__init__.py, hivemind_whatsapp_bridge/__main__.py, tests/
generated: none
verify: ! grep -oE -e "^ +-{2}[a-z-]+" -e "^[|] \`-{2}[a-z-]+" docs/reference.md | grep -oE -e "-{2}[a-z-]+" | grep -vxE -e "-{2}help" | grep -vxF -f <(grep -oE -e "\"-{2}[a-z-]+" hivemind_whatsapp_bridge/__main__.py | tr -d "\"") | grep .
see: setup.md, index.md
-->

This page lists the options of `hivemind-whatsapp-bridge` and what the bridge does with each message.

## Options

The output of `hivemind-whatsapp-bridge --help`:

```text
Usage: hivemind-whatsapp-bridge [OPTIONS]

  Bridge WhatsApp (Business Cloud API) to a HiveMind node.

Options:
  --whatsapp-phone-number-id TEXT
                                  WhatsApp Business phone number id (Meta
                                  developer console)  [required]
  --whatsapp-access-token TEXT    WhatsApp Cloud API access token  [required]
  --whatsapp-verify-token TEXT    arbitrary string, must match the value set
                                  as 'Verify Token' in the Meta webhook
                                  configuration  [required]
  --whatsapp-app-secret TEXT      App Secret of the Meta app (App settings >
                                  Basic), checks the signature of each webhook
                                  request  [required]
  --web-host TEXT                 address to bind the webhook server to
  --web-port INTEGER              port to bind the webhook server to
  --access-key TEXT               HiveMind access key (default: from identity
                                  file)
  --password TEXT                 HiveMind password (default: from identity
                                  file)
  --host TEXT                     HiveMind host, e.g. ws://127.0.0.1 (default:
                                  from identity file)
  --hivemind-port INTEGER         HiveMind port (default: 5678)
  --site-id TEXT                  this bridge's HiveMind site id
  --self-signed                   accept self-signed SSL certificates
  --lang TEXT                     utterance language
  --help                          Show this message and exit.
```

| Option | Default |
| :--- | :--- |
| `--web-host` | `0.0.0.0` |
| `--web-port` | `8080` |
| `--site-id` | `whatsapp` |
| `--lang` | `en-us` |

A `--host` without `ws://` or `wss://` gets `ws://`. `--self-signed` accepts a self-signed certificate on a `wss://` server.

## Identity

The bridge uses the identity of the application `whatsapp-bridge`, in `~/.config/hivemind/whatsapp-bridge/`. `hivemind-client --app whatsapp-bridge set-identity` writes it. When that application has no identity file and `~/.config/hivemind/_identity.json` exists, the bridge reads the shared file and logs a warning.

## Message flow

For each text message, the bridge sends one `recognizer_loop:utterance` message:

| Field | Value |
| :--- | :--- |
| `data.utterances` | the text |
| `data.lang` | the value of `--lang` |
| `context.session.session_id` | `whatsapp-<sender number>` |
| `context.platform`, `context.source` | the name of the bridge |
| `context.destination` | `HiveMind` |
| `context.from_number`, `context.user.phone_number` | the sender number |

It sends the `utterance` of each `speak` reply, without changes, to the number in `context.from_number` of the reply. It ignores a reply without that field. A send that fails goes to the log, and the bridge does not send it again.

The code also has a fixed reply, `I don't know how to answer that`, for the topic `hive.complete_intent_failure`. Nothing sends that topic ([issue 12](https://github.com/JarbasHiveMind/hivemind-whatsapp-bridge/issues/12)).

## Limits

- The bridge forwards messages of type `text` only. It ignores images, reactions and status updates.
- It has no list of allowed senders.
- `GET /webhook` answers 403 when the mode is not `subscribe` or the verify token is wrong.
- `POST /webhook` answers 403 to a request that Meta did not sign with the App secret. It does not parse the body of that request.
- `POST /webhook` answers 200 for a signed Cloud API payload. A signed body that is not JSON gets 500.
- When the connection to hivemind-core is down, a signed text message makes `POST /webhook` answer 500.
- It drops a message that arrives before the first connection to hivemind-core is complete.
- It sends replies to the Graph API `v19.0`. The code fixes this version. The end date that Meta publishes for `v19.0` is past: see the [Graph API changelog](https://developers.facebook.com/docs/graph-api/changelog).

## Use from Python

`HiveMindWhatsappBridge` is in the module `hivemind_whatsapp_bridge`. Its parameters are:

| Parameter | Default |
| :--- | :--- |
| `phone_number_id`, `access_token` | none, required without a `session` |
| `verify_token` | none |
| `app_secret` | none, required |
| `key`, `password`, `host` | from the identity file |
| `port` | `5678` |
| `self_signed` | `False` |
| `lang` | `en-us` |
| `site_id` | `whatsapp` |
| `handshake_max_retries` | `10` |

`app_secret` is keyword-only. Without it, the class raises `ValueError`. Three more parameters are keyword-only. `client` takes a `HiveMessageBusClient` that you made. `identity` takes a `NodeIdentity` in place of the identity of `whatsapp-bridge`. `session` takes a `requests.Session` for the Graph API.

Give a `verify_token`. Call `connect_hivemind()`, then serve the FastAPI application `app` of the object with an ASGI server such as uvicorn. `stop()` closes the connection to hivemind-core.

## Why the Cloud API

The bridge uses only the official Business Cloud API. A gateway that pairs with a personal number by QR code (`whatsmeow`, Baileys) uses the private protocol of WhatsApp. That is against the WhatsApp Terms of Service and can get the number banned. The bridge does not support it. To use one, you must change the webhook handler and `send_message()`.

## Tests

Run the tests from a checkout:

```bash
git clone https://github.com/JarbasHiveMind/hivemind-whatsapp-bridge
cd hivemind-whatsapp-bridge
uv venv
source .venv/bin/activate
uv pip install --prerelease=allow -e ".[test]"
pytest tests/
```

`tests/test_bridge.py` uses mocks for the Graph API session and for `HiveMessageBusClient`. `tests/test_identity.py` connects the bridge to a hivemind-core on a loopback port. `tests/e2e/test_webhook_signature.py` sends signed and unsigned requests to a bridge that is connected to a hivemind-core in the same process. No test calls Meta.

---

[← Prev](setup.md) · [Home](index.md)
