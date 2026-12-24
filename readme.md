# HiveMind WhatsApp Bridge

<!-- agent-hint
covers: what the bridge does, install, quickstart
source: hivemind_whatsapp_bridge/__init__.py, hivemind_whatsapp_bridge/__main__.py, pyproject.toml
generated: none
verify: ! grep -oE -e "^ +-{2}[a-z-]+" -e "^[|] \`-{2}[a-z-]+" readme.md | grep -oE -e "-{2}[a-z-]+" | grep -vxE -e "-{2}help" | grep -vxF -f <(grep -oE -e "\"-{2}[a-z-]+" hivemind_whatsapp_bridge/__main__.py | tr -d "\"") | grep .
see: docs/index.md, docs/setup.md, docs/reference.md
-->

Connects WhatsApp to a HiveMind mesh through Meta's WhatsApp Business Cloud API. A text message goes to [hivemind-core](https://github.com/JarbasHiveMind/HiveMind-core) as an utterance. The spoken reply goes back to the sender.

Meta signs each message event with the App secret of your Meta app. The bridge refuses an event with a wrong signature or none. Each person who sends a WhatsApp message to your number can give commands. See [Signature check](docs/setup.md#signature-check).

> **Warning:** a version without the option `--whatsapp-app-secret` does not check the signature. A person who knows its webhook URL can give commands to your assistant and make your account send messages. [Update it](docs/setup.md#update-a-bridge-that-has-no-app-secret).

## Install

Python 3.11 or later is necessary.

```bash
uv venv
source .venv/bin/activate
uv pip install --prerelease=allow hivemind-whatsapp-bridge
```

Install the prerelease. The stable release `0.1.0` on PyPI does not read the identity that the quickstart stores. It can also wait without end for a server that does not answer ([issue 13](https://github.com/JarbasHiveMind/hivemind-whatsapp-bridge/issues/13)).

## Quickstart

You need a Meta developer app with a WhatsApp Business number, and a public HTTPS URL. You also need a hivemind-core with an agent. Without an agent, a message gets no reply.

On the machine of hivemind-core, install the server, register the bridge and start the server. If the bridge runs on the same machine, use a second terminal and a different directory for these commands. Each program gets its own `.venv`, and `hivemind-core listen` does not return. The server needs Python 3.11 or later. `add-client` prints the node ID, the access key and the password:

```bash
uv venv
source .venv/bin/activate
uv pip install --prerelease=allow hivemind-core
hivemind-core add-client --name whatsapp
hivemind-core allow-msg recognizer_loop:utterance <node-id>
hivemind-core listen
```

The default agent of the server is an OpenVoiceOS message bus at `127.0.0.1:8181`. To set another agent, see [Install and run a server](https://github.com/JarbasHiveMind/HiveMind-core/blob/dev/docs/install-and-run.md).

On the machine of the bridge, store the credentials and start the bridge:

```bash
hivemind-client --app whatsapp-bridge set-identity --key <access-key> --password <password> --host ws://127.0.0.1
hivemind-whatsapp-bridge \
  --whatsapp-phone-number-id <phone-number-id> \
  --whatsapp-access-token <access-token> \
  --whatsapp-verify-token <string-you-choose> \
  --whatsapp-app-secret <app-secret>
```

[Get Cloud API credentials](docs/setup.md#3-get-cloud-api-credentials) tells you where to find each Meta value. The bridge does not start without the App secret.

`ws://127.0.0.1` is correct when the server and the bridge run on one machine. For two machines, use the address of the server.

Then [point the Meta webhook at the bridge](docs/setup.md#5-point-the-webhook-at-the-bridge).

## Documentation

| Page | Contents |
| :--- | :--- |
| [Setup](docs/setup.md) | Registration, identity, Meta console, webhook, signature check, Docker, troubleshooting |
| [Reference](docs/reference.md) | Options, message flow, limits, Python class |

Apache-2.0, see [LICENSE](LICENSE).
