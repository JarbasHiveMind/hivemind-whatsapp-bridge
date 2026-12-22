# HiveMind WhatsApp Bridge

<!-- agent-hint
covers: what the bridge does, install, quickstart
source: hivemind_whatsapp_bridge/__init__.py, hivemind_whatsapp_bridge/__main__.py
generated: none
verify: ! grep -oE -e "^ +-{2}[a-z-]+" -e "^[|] \`-{2}[a-z-]+" readme.md | grep -oE -e "-{2}[a-z-]+" | grep -vxE -e "-{2}help" | grep -vxF -f <(grep -oE -e "\"-{2}[a-z-]+" hivemind_whatsapp_bridge/__main__.py | tr -d "\"") | grep .
see: docs/index.md, docs/setup.md, docs/reference.md
-->

Connects WhatsApp to a HiveMind mesh through Meta's WhatsApp Business Cloud API. A text message goes to [hivemind-core](https://github.com/JarbasHiveMind/HiveMind-core) as an utterance. The spoken reply goes back to the sender.

> **Warning:** the bridge does not check the `X-Hub-Signature-256` header ([issue 14](https://github.com/JarbasHiveMind/hivemind-whatsapp-bridge/issues/14)). A person who knows the webhook URL can give commands to your assistant and make your account send messages. Keep the URL secret, or check the signature in a reverse proxy.

## Install

Install from a checkout. The PyPI release `0.1.0` of `hivemind-whatsapp-bridge` is older than this code and can wait without end for a server that does not answer ([issue 13](https://github.com/JarbasHiveMind/hivemind-whatsapp-bridge/issues/13)). Python 3.10 or later is necessary.

```bash
git clone https://github.com/JarbasHiveMind/hivemind-whatsapp-bridge
cd hivemind-whatsapp-bridge
uv venv
source .venv/bin/activate
uv pip install --prerelease=allow .
```

## Quickstart

You need a running hivemind-core and a Meta developer app with a WhatsApp Business number, and a public HTTPS URL.

On the machine of hivemind-core, register the bridge. `add-client` prints the node ID, the access key and the password:

```bash
hivemind-core add-client --name whatsapp
hivemind-core allow-msg recognizer_loop:utterance <node-id>
```

On the machine of the bridge, store the credentials and start the bridge:

```bash
hivemind-client --shared set-identity --key <access-key> --password <password> --host ws://127.0.0.1
hivemind-whatsapp-bridge \
  --whatsapp-phone-number-id <phone-number-id> \
  --whatsapp-access-token <access-token> \
  --whatsapp-verify-token <string-you-choose> \
  --host ws://127.0.0.1 \
  --hivemind-port 5678
```

Use `--shared` as shown: the bridge reads only the shared identity file and does not start without it ([issue 11](https://github.com/JarbasHiveMind/hivemind-whatsapp-bridge/issues/11)).

## Documentation

| Page | Contents |
| :--- | :--- |
| [Setup](docs/setup.md) | Whatsapp conversation side, registration, identity, Docker, troubleshooting |
| [Reference](docs/reference.md) | Options, message flow, limits |

Apache-2.0, see [LICENSE](LICENSE).
