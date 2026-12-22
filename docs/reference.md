# Reference

<!-- agent-hint
covers: command options, message flow, limits, use from Python
source: hivemind_whatsapp_bridge/__init__.py, hivemind_whatsapp_bridge/__main__.py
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

`--site-id` defaults to `whatsapp` and `--lang` to `en-us`. A `--host` without `ws://` or `wss://` gets `ws://`. `--self-signed` accepts a self-signed certificate on a `wss://` server.

## Message flow

For each message, the bridge sends one `recognizer_loop:utterance` message:

| Field | Value |
| :--- | :--- |
| `data.utterances` | the text |
| `data.lang` | the value of `--lang` |
| `context.session.session_id` | `whatsapp-<sender number>` |
| `context.platform`, `context.source` | the name of the bridge |
| more context | `from_number`, `user.phone_number` |

It sends the `utterance` of each `speak` reply, without changes, to the WhatsApp conversation in the context of the reply.

The code also has a fixed reply, `I don't know how to answer that`, for the topic `hive.complete_intent_failure`. Nothing sends that topic ([issue 12](https://github.com/JarbasHiveMind/hivemind-whatsapp-bridge/issues/12)).

## Limits

- It forwards messages of type `text` only. Images, reactions and status updates are ignored.
- `GET /webhook` answers 403 when the verify token is wrong. `POST /webhook` answers 200.
- It sends replies to the Graph API `v19.0`.
- It has no list of allowed senders.
- A message that arrives before the connection to hivemind-core is complete is dropped.

## Use from Python

`HiveMindWhatsappBridge` in `hivemind_whatsapp_bridge` takes the same settings as the command. `handshake_max_retries` (default 10) is only a parameter of the class. You can pass your own `client`, a `HiveMessageBusClient`.

## Why the Cloud API

The bridge uses only the official Business Cloud API. A gateway that pairs with a personal number by QR code (`whatsmeow`, Baileys) uses the private protocol of WhatsApp. That is against the WhatsApp Terms of Service and can get the number banned. The bridge does not support it. To use one, you must change the webhook handler and `send_message()`.

## Tests

```bash
uv pip install --prerelease=allow -e ".[test]"
pytest tests/
```

The tests replace the outbound client of the service and `HiveMessageBusClient` with mocks. They do not exercise WhatsApp or a running hivemind-core.

---

[← Prev](setup.md) · [Home](index.md)
