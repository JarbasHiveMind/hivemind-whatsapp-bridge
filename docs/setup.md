# Setup

<!-- agent-hint
covers: registration, identity, platform side, Docker, troubleshooting
source: hivemind_whatsapp_bridge/__init__.py, hivemind_whatsapp_bridge/__main__.py, Dockerfile, docker-compose.yml
generated: none
verify: ! grep -oE -e "^ +-{2}[a-z-]+" -e "^[|] \`-{2}[a-z-]+" docs/setup.md | grep -oE -e "-{2}[a-z-]+" | grep -vxE -e "-{2}help" | grep -vxF -f <(grep -oE -e "\"-{2}[a-z-]+" hivemind_whatsapp_bridge/__main__.py | tr -d "\"") | grep .
see: reference.md, index.md
-->

This page takes you from nothing to a reply on your WhatsApp conversation.

## Start

```bash
git clone https://github.com/JarbasHiveMind/hivemind-whatsapp-bridge
cd hivemind-whatsapp-bridge
uv venv
source .venv/bin/activate
uv pip install --prerelease=allow .
hivemind-whatsapp-bridge \
  --whatsapp-phone-number-id <phone-number-id> \
  --whatsapp-access-token <access-token> \
  --whatsapp-verify-token <string-you-choose> \
  --host ws://127.0.0.1 \
  --hivemind-port 5678
```

The command needs the identity file of step 2.

## Get Cloud API credentials

These steps are in the Meta developer console. Meta can change them.

1. Make a developer account at [developers.facebook.com](https://developers.facebook.com).
2. Make an app of type "Business" and add the WhatsApp product.
3. In WhatsApp, API Setup, copy the access token and the phone number ID. Meta gives a test number for development.
4. The token from that page is temporary. For a permanent token, make a system user in Business Settings and give its token the `whatsapp_business_messaging` permission.
5. While you use the test number, add each recipient to its list of allowed numbers.

Keep the access token secret, like a password.

## Point the webhook at the bridge

The bridge serves `GET /webhook` and `POST /webhook` on `0.0.0.0:8080`. `--web-host` and `--web-port` change the address. Meta needs a public HTTPS URL, so put a reverse proxy or a tunnel in front of it.

1. Start the bridge.
2. In the app dashboard, open WhatsApp, Configuration, Webhook.
3. Set the callback URL to `https://<your-host>/webhook`.
4. Set the verify token to the value of `--whatsapp-verify-token`.
5. Subscribe to the `messages` field.

## 1. Register the bridge on hivemind-core

On the machine of hivemind-core:

```bash
hivemind-core add-client --name whatsapp
hivemind-core allow-msg recognizer_loop:utterance <node-id>
```

`add-client` prints `Node ID`, `Access Key` and `Password`. A new client has no allowed message type:

```text
Allowed Message Types: (none — the client is DENIED on every message)
```

The bridge sends one type, `recognizer_loop:utterance`. `allow-msg` answers:

```text
Allowed 'recognizer_loop:utterance' for whatsapp
```

The replies need no `allow-msg`.

## 2. Store the identity

On the machine of the bridge:

```bash
hivemind-client --shared set-identity --key <access-key> --password <password> --host ws://127.0.0.1
```

The command ends with `identity saved: .../.config/hivemind/_identity.json`.

The `--shared` option is necessary. The bridge reads only `~/.config/hivemind/_identity.json`, not an identity of an application made with `--app` ([issue 11](https://github.com/JarbasHiveMind/hivemind-whatsapp-bridge/issues/11)). Without that file it stops, also when you give the credentials as options:

```text
ValueError: refusing to pin a server key in the shared .../.config/hivemind/_identity.json: HIVEMIND-CRYPTO-1 §2 forbids an identity location shared by every application of this user. ...
```

Each program that reads this file uses the same node keys. To run two bridges on one machine, give each one its own `XDG_CONFIG_HOME`, for `set-identity` and for the bridge. `--site-id` does not separate identities.

## 3. Run the bridge

```bash
hivemind-whatsapp-bridge \
  --whatsapp-phone-number-id <phone-number-id> \
  --whatsapp-access-token <access-token> \
  --whatsapp-verify-token <string-you-choose> \
  --host ws://127.0.0.1 \
  --hivemind-port 5678
```

`--access-key`, `--password` and `--host` replace the stored values. `--hivemind-port` defaults to 5678 and replaces the stored port also when you do not give it. Then send a message. The reply of the assistant arrives on the same WhatsApp conversation.

## Test the webhook without Meta

The HiveMind side and the incoming webhook work without a Meta account. Start the bridge with placeholder credentials and `--web-host 127.0.0.1 --web-port 18481 --whatsapp-verify-token sesame`. The log shows:

```text
== connected to HiveMind
INFO:     Uvicorn running on http://127.0.0.1:18481 (Press CTRL+C to quit)
```

Then send the two requests that Meta sends:

```bash
curl -s -w ' [%{http_code}]\n' 'http://127.0.0.1:18481/webhook?hub.mode=subscribe&hub.verify_token=sesame&hub.challenge=1234'
curl -s -w ' [%{http_code}]\n' -H 'Content-Type: application/json' -d '{"entry":[{"changes":[{"value":{"messages":[{"type":"text","from":"15551230000","text":{"body":"hello from whatsapp"}}]}}]}]}' http://127.0.0.1:18481/webhook
```

```text
1234 [200]
 [200]
```

The utterance reaches the agent of hivemind-core. The reply fails with `failed to send WhatsApp message to 15551230000`, because the credentials are not real. `hub.mode` and `hub.verify_token` are parameter names of Meta.

## Run with Docker

The image has no identity file, so the container needs a volume with one. Build the image, write the identity to a volume, then start the bridge with the same volume:

```bash
docker build -t hivemind-whatsapp-bridge .
docker run --rm -v hivemind-whatsapp-bridge:/root/.config/hivemind --entrypoint hivemind-client hivemind-whatsapp-bridge --shared set-identity --key <access-key> --password <password> --host ws://hivemind-core
docker run --rm -p 8080:8080 -v hivemind-whatsapp-bridge:/root/.config/hivemind \
  -e WHATSAPP_PHONE_NUMBER_ID=<phone-number-id> \
  -e WHATSAPP_ACCESS_TOKEN=<access-token> \
  -e WHATSAPP_VERIFY_TOKEN=<string-you-choose> \
  -e HIVEMIND_HOST=ws://hivemind-core \
  hivemind-whatsapp-bridge
```

Set `HIVEMIND_HOST`, because the image default is `ws://127.0.0.1`. The image also reads these variables: `HIVEMIND_ACCESS_KEY`, `HIVEMIND_PASSWORD`, `HIVEMIND_PORT` (5678), `HIVEMIND_SITE_ID`, `HIVEMIND_LANG`, `WEB_HOST`, `WEB_PORT`, `EXTRA_ARGS` (more options).

`docker-compose.yml` sets the same variables and has no volume. Add the volume to the service before you use it:

```yaml
    volumes:
      - hivemind-whatsapp-bridge:/root/.config/hivemind
```

Declare `hivemind-whatsapp-bridge` under the top-level `volumes:` key, with `name: hivemind-whatsapp-bridge`, so that Compose uses the volume from the commands above.

## Troubleshooting

**No reply to any message.** Make sure that `allow-msg recognizer_loop:utterance` was run for this node ID. Without it, hivemind-core answers `hive.policy.denied`, and the bridge sends nothing to the WhatsApp conversation.

**No reply to one message.** When no skill answers, the sender gets nothing ([issue 12](https://github.com/JarbasHiveMind/hivemind-whatsapp-bridge/issues/12)).

**`RuntimeError: timed out waiting for handshake`.** The server does not answer, or the password is wrong. The bridge tries the handshake 10 more times and stops.

**The server key changed.** The bridge stores the key of hivemind-core at the first connection. A server that was installed again has a different key, and the bridge refuses it:

```text
ConnectionRefusedError: HiveMind refused this identity: the server Noise static key for 127.0.0.1:18472 does not match the pinned key. Run 'hivemind-client forget-server' if the master was reinstalled or replaced
```

If you installed the server again, remove the stored key. Give `--host` and `--port` to this command if they differ from the values in the identity file:

```bash
hivemind-client forget-server
```

```text
forgot pinned key for 127.0.0.1:18472
the next connection will trust and pin the key it sees
```

If you did not change the server, find out which machine answers at that address.

**The identity file of the bridge was deleted.** hivemind-core keeps the old key of the client. Run `hivemind-core reset-noise-pin <node-id>` on the server.

---

[Home](index.md) · [Next →](reference.md)
