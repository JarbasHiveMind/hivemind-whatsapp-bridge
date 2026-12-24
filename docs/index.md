# HiveMind WhatsApp Bridge

<!-- agent-hint
covers: reading order
source: hivemind_whatsapp_bridge/__init__.py, hivemind_whatsapp_bridge/__main__.py
generated: none
verify: ! grep -oE -e "^ +-{2}[a-z-]+" -e "^[|] \`-{2}[a-z-]+" docs/index.md | grep -oE -e "-{2}[a-z-]+" | grep -vxE -e "-{2}help" | grep -vxF -f <(grep -oE -e "\"-{2}[a-z-]+" hivemind_whatsapp_bridge/__main__.py | tr -d "\"") | grep .
see: setup.md, reference.md, ../readme.md
-->

Talk to your HiveMind assistant by WhatsApp message.

```mermaid
flowchart LR
    user[WhatsApp conversation] <--> meta[Meta Cloud API]
    meta <--> bridge[hivemind-whatsapp-bridge]
    bridge <--> core[hivemind-core]
    core <--> agent[agent, for example OpenVoiceOS]
```

## Quickstart

First [register the bridge on hivemind-core](setup.md#1-register-the-bridge-on-hivemind-core). Then run these commands on the machine of the bridge:

```bash
uv venv
source .venv/bin/activate
uv pip install --prerelease=allow hivemind-whatsapp-bridge
hivemind-client --app whatsapp-bridge set-identity --key <access-key> --password <password> --host ws://127.0.0.1
hivemind-whatsapp-bridge \
  --whatsapp-phone-number-id <phone-number-id> \
  --whatsapp-access-token <access-token> \
  --whatsapp-verify-token <string-you-choose> \
  --whatsapp-app-secret <app-secret>
```

[Setup](setup.md) gives each step.

## Pages

| Page | What you get |
| :--- | :--- |
| [Setup](setup.md) | A running bridge, and the fix for each usual error |
| [Reference](reference.md) | Each option, what the bridge sends, what it ignores |
