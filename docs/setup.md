# Setup

<!-- agent-hint
covers: registration, identity, Meta console, webhook, signature check, Docker, troubleshooting
source: hivemind_whatsapp_bridge/__init__.py, hivemind_whatsapp_bridge/__main__.py, Dockerfile, docker-compose.yml
generated: none
verify: ! grep -oE -e "^ +-{2}[a-z-]+" -e "^[|] \`-{2}[a-z-]+" docs/setup.md | grep -oE -e "-{2}[a-z-]+" | grep -vxE -e "-{2}help" | grep -vxF -f <(grep -oE -e "\"-{2}[a-z-]+" hivemind_whatsapp_bridge/__main__.py | tr -d "\"") | grep .
see: reference.md, index.md
-->

This page takes you from nothing to a reply on your WhatsApp conversation.

## Example

These commands run on the machine of the bridge. Step 1 gives the access key and the password. Step 3 gives the Meta values.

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

## 1. Register the bridge on hivemind-core

Do this step on the machine of hivemind-core. If the bridge runs on the same machine, use a different directory and a different terminal for the bridge. Each program gets its own `.venv`, and `hivemind-core listen` does not return. If the machine has no server, install one. The server needs Python 3.11 or later.

```bash
uv venv
source .venv/bin/activate
uv pip install --prerelease=allow hivemind-core
```

Install the prerelease. The stable 4.0.0 does not start with `bitstring` 5 or later.

The server needs an agent. Without an agent, a message gets no reply. The default agent is an OpenVoiceOS message bus at `127.0.0.1:8181`. Start OpenVoiceOS, or set another agent: see [Install and run a server](https://github.com/JarbasHiveMind/HiveMind-core/blob/dev/docs/install-and-run.md).

Register the bridge, give it its permission and start the server:

```bash
hivemind-core add-client --name whatsapp
hivemind-core allow-msg recognizer_loop:utterance <node-id>
hivemind-core listen
```

`add-client` prints `Node ID`, `Access Key` and `Password`. A client that you add has no allowed message type:

```text
Allowed Message Types: (none — the client is DENIED on every message)
```

The bridge sends one type, `recognizer_loop:utterance`. `allow-msg` answers:

```text
Allowed 'recognizer_loop:utterance' for whatsapp
```

The replies need no `allow-msg`.

## 2. Install the bridge and store the identity

Do this step on the machine of the bridge. Python 3.11 or later is necessary.

```bash
uv venv
source .venv/bin/activate
uv pip install --prerelease=allow hivemind-whatsapp-bridge
hivemind-client --app whatsapp-bridge set-identity --key <access-key> --password <password> --host ws://127.0.0.1
```

The last line of the output is `identity saved: .../.config/hivemind/whatsapp-bridge/_identity.json`.

The bridge uses the identity of the application `whatsapp-bridge`, in `~/.config/hivemind/whatsapp-bridge/`. When that application has no identity file, the bridge reads the shared `~/.config/hivemind/_identity.json`, if it exists, and logs a warning. You can also give `--access-key`, `--password` and `--host` to the bridge and not store them.

All bridges of one user share the identity of `whatsapp-bridge`. To run two bridges on one machine, give each one its own `XDG_CONFIG_HOME`, for `set-identity` and for the bridge. `--site-id` does not separate identities.

## 3. Get Cloud API credentials

These steps are in the Meta developer console. Meta can change them.

1. Make a developer account at [developers.facebook.com](https://developers.facebook.com).
2. Make an app of type "Business" and add the WhatsApp product.
3. In WhatsApp, API Setup, copy the access token and the phone number ID. Meta gives a test number for development.
4. The token from that page is temporary. It expires after 24 hours. For a permanent token, make a system user in Business Settings and give its token the `whatsapp_business_messaging` permission.
5. While you use the test number, add each recipient to its list of allowed numbers.
6. In App settings, Basic, show and copy the App secret.

Do not mix these three values:

| Value | Source | Use |
| :--- | :--- | :--- |
| Access token | WhatsApp, API Setup, or a system user | The bridge sends replies with it |
| App secret | App settings, Basic | The bridge checks with it that a message comes from Meta |
| Verify token | A string that you choose | Meta sends it when you save the webhook |

Treat the access token and the App secret like a password.

## 4. Run the bridge

```bash
hivemind-whatsapp-bridge \
  --whatsapp-phone-number-id <phone-number-id> \
  --whatsapp-access-token <access-token> \
  --whatsapp-verify-token <string-you-choose> \
  --whatsapp-app-secret <app-secret>
```

The bridge connects to hivemind-core, then serves the webhook. The log shows `== connected to HiveMind`. A warning about `allow-msg` follows. It also names `speak`, but the replies need no `allow-msg`.

`--access-key`, `--password` and `--host` replace the stored values. `--hivemind-port` defaults to 5678. It replaces the stored port, also when you do not give it.

## 5. Point the webhook at the bridge

The bridge serves `GET /webhook` and `POST /webhook` on `0.0.0.0:8080`. `--web-host` and `--web-port` change the address. Meta needs a public HTTPS URL, so put a reverse proxy or a tunnel in front of the bridge. For a local test, a tunnel such as `ngrok http 8080` gives that URL.

1. Keep the bridge running.
2. In the app dashboard, open WhatsApp, Configuration, Webhook.
3. Set the callback URL to `https://<your-host>/webhook`.
4. Set the verify token to the value of `--whatsapp-verify-token`.
5. Subscribe to the `messages` field.

Then send a message. The reply of the assistant arrives on the same WhatsApp conversation.

### Signature check

Meta signs each message event with the App secret of your app. The bridge checks the `X-Hub-Signature-256` header and answers 403 to a request with a wrong signature or none. The text of a refused request does not reach the assistant.

Meta sends a refused message again for up to 7 days. After you correct a wrong App secret, the assistant can get these old messages and do what they say.

The App secret is required, as `--whatsapp-app-secret` or as `WHATSAPP_APP_SECRET` in Docker. The bridge does not start without it.

When you reset the App secret in the Meta dashboard, give the new one to the bridge and start the bridge again. With Compose, change the variable and run `docker compose up -d`. With `docker run`, do steps 2, 3 and 6 to 9 of [Update the container](#update-the-container) with the new App secret. Both make a new container. If the old container has no volume, add one and do step 6 of the same list before you start the new container. `docker compose restart` and `docker restart` keep the old value.

The signature does not cover the URL, so a proxy or a tunnel needs no setting. It must send the body of the request without changes. The verify token does not protect messages.

The signature shows that a message came through WhatsApp. It does not limit who can write: each person who sends a WhatsApp message to your number can give commands to the assistant.

### Update a bridge that has no App secret

A version without the option `--whatsapp-app-secret` accepts every request. To test your bridge, keep it running and send a request without a signature. Do this on the machine of the bridge, and use your `--web-port` or the port that Docker publishes:

```bash
curl -s -o /dev/null -w '%{http_code}\n' -d '{}' http://127.0.0.1:8080/webhook
```

`403` means that the bridge checks the signature. `200` means that it accepts every request. `000` means that no bridge answers at that port. If the answer is `200`, update the bridge. For Docker, do the steps in [Update the container](#update-the-container). For a virtual environment, do these steps:

1. In the Meta dashboard, open the app that has the webhook. Copy the App secret from App settings, Basic.
2. Stop the bridge.
3. In the directory of its `.venv`, run `source .venv/bin/activate`, then `uv pip install --upgrade --prerelease=allow hivemind-whatsapp-bridge`. With Python 3.10 this command keeps the old bridge and gives no error. If `python --version` shows 3.10 or earlier, run `uv venv --clear --python 3.12`, which replaces the `.venv`, then do this step again. The stored identity is not in the `.venv`, so it stays.
4. Start the bridge with your usual command and `--whatsapp-app-secret <app-secret>`. If the answer is `No such option`, the old bridge is still installed.
5. In a different terminal, send the test request again. The answer must be `403`. If it is `000`, wait some seconds and send it again.
6. Send a WhatsApp message. A wrong App secret also gives `403`, so only a reply shows that the App secret is correct.

## Test the webhook without Meta

You can test the HiveMind side and the incoming webhook without a Meta account. The commands use `curl` and `openssl`. Do step 1 and step 2 first. Then start the bridge with placeholder values:

```bash
hivemind-whatsapp-bridge --whatsapp-phone-number-id test --whatsapp-access-token test --whatsapp-verify-token sesame --whatsapp-app-secret pepper --web-host 127.0.0.1 --web-port 18481
```

In a different terminal, send the two requests that Meta sends, and then the message without its signature. `hub.mode`, `hub.verify_token` and `hub.challenge` are parameter names of Meta. `openssl` makes the signature with the App secret `pepper`, as Meta does. If you change the text, make the signature again.

```bash
BODY='{"entry":[{"changes":[{"value":{"messages":[{"type":"text","from":"15551230000","text":{"body":"hello from whatsapp"}}]}}]}]}'
SIGNATURE=$(printf '%s' "$BODY" | openssl dgst -sha256 -hmac pepper -r | cut -d ' ' -f 1)
curl -s -w ' [%{http_code}]\n' 'http://127.0.0.1:18481/webhook?hub.mode=subscribe&hub.verify_token=sesame&hub.challenge=1234'
curl -s -w ' [%{http_code}]\n' -H 'Content-Type: application/json' -H "X-Hub-Signature-256: sha256=$SIGNATURE" -d "$BODY" http://127.0.0.1:18481/webhook
curl -s -w ' [%{http_code}]\n' -H 'Content-Type: application/json' -d "$BODY" http://127.0.0.1:18481/webhook
```

```text
1234 [200]
 [200]
 [403]
```

The signed utterance reaches the agent of hivemind-core. When the agent answers, the send to Meta fails, because the values are not real. The log then says `failed to send WhatsApp message to 15551230000`.

## Run with Docker

The bridge makes a key for its connection at the first start, and hivemind-core keeps that key for the client. Keep the key in a volume. Without a volume, each container that you create has a different key, and the server refuses it.

```bash
git clone https://github.com/JarbasHiveMind/hivemind-whatsapp-bridge
cd hivemind-whatsapp-bridge
docker build -t hivemind-whatsapp-bridge .
docker run --rm -p 8080:8080 -v hivemind-whatsapp-bridge:/root/.config/hivemind \
  -e WHATSAPP_PHONE_NUMBER_ID=<phone-number-id> \
  -e WHATSAPP_ACCESS_TOKEN=<access-token> \
  -e WHATSAPP_VERIFY_TOKEN=<string-you-choose> \
  -e WHATSAPP_APP_SECRET=<app-secret> \
  -e HIVEMIND_ACCESS_KEY=<access-key> \
  -e HIVEMIND_PASSWORD=<password> \
  -e HIVEMIND_HOST=ws://<server-address> \
  hivemind-whatsapp-bridge
```

Set `HIVEMIND_HOST`. The image default is `ws://127.0.0.1`, which is the container itself. The image also reads these variables: `HIVEMIND_PORT` (5678), `HIVEMIND_SITE_ID`, `HIVEMIND_LANG`, `WEB_HOST`, `WEB_PORT` and `EXTRA_ARGS` (more options).

`docker-compose.yml` sets the `WHATSAPP_` and `HIVEMIND_` variables from your environment. Its default server address is `ws://hivemind-core`. It has no volume. Add one before you use it. Put the first `volumes:` and its line directly below the line `- "8080:8080"` of the service, and the last three lines at the end of the file:

```yaml
services:
  hivemind-whatsapp-bridge:
    volumes:
      - hivemind-whatsapp-bridge:/root/.config/hivemind

volumes:
  hivemind-whatsapp-bridge:
    name: hivemind-whatsapp-bridge
```

### Update the container

First [test your bridge](#update-a-bridge-that-has-no-app-secret). If it answers `200`, it accepts every request, so update it immediately. Do these steps in the checkout, in this order:

1. In the Meta dashboard, open the app that has the webhook. Copy the App secret from App settings, Basic.
2. If you started the container with `docker run`, copy the values of its variables, its name, ports, volume, network and restart policy. `docker inspect <container>` shows them. Use them again in step 7.
3. Stop the old container with `docker compose stop` or `docker stop <container>`. If you used `docker run` without `--rm`, also run `docker rm <container>`.
4. Run `git pull --autostash`. It applies your changes to `docker-compose.yml` again after the update. If git reports a conflict, see below this list. If your `docker-compose.yml` is a copy in a different directory, add the line `WHATSAPP_APP_SECRET: "${WHATSAPP_APP_SECRET}"` to its `environment` section.
5. With Compose, set `WHATSAPP_APP_SECRET` in your environment, or put the line `WHATSAPP_APP_SECRET=<app-secret>` in the file `.env` beside `docker-compose.yml`. If the container has no volume, add one as shown above.
6. If the old container had no volume, the new one makes a new key. On the server, run `hivemind-core reset-noise-pin <node-id>` one time. Stop the old container first. If it connects again after this command, the server stores its old key. `hivemind-core list-clients` shows the node ID.
7. Start the new container. With Compose, run `docker compose up -d --build`. Without Compose, run the `docker build` and `docker run` commands above with the App secret and the values from step 2. In `-v`, use the volume of the old container, because it holds the key of the bridge. With a restart policy, leave out `--rm`.
8. Send the test request again. The answer must be `403`. If it is `000`, wait some seconds and send it again. If it stays `000`, read the log of the container and [Troubleshooting](#troubleshooting).
9. Send a WhatsApp message. Only a reply shows that the App secret is correct.

If git reports a conflict in `docker-compose.yml`, your lines are between `=======` and `>>>>>>>`. Keep them. Of the lines between `<<<<<<<` and `=======`, keep only `WHATSAPP_APP_SECRET`. Delete the three marker lines, then run `git add docker-compose.yml` and `git stash drop`.

If you committed your changes, use `git pull --no-rebase` in step 4. In a conflict, your lines are then between `<<<<<<<` and `=======`. Run `git commit` in place of `git stash drop`.

## Troubleshooting

**No reply to any message.** Read the log of hivemind-core.

| The log contains | Cause | Fix |
| :--- | :--- | :--- |
| `policy denied 'recognizer_loop:utterance'` | the client has no permission | run `allow-msg`, see [step 1](#1-register-the-bridge-on-hivemind-core) |
| `client Noise static key contradicts the pinned key` | the bridge has a new key, for example in a container without a volume | see "The server refuses the key of the bridge" below |
| `the agent bus is unreachable` | the agent does not run | start the agent, or set another one |

If the bridge log says `failed to send WhatsApp message to`, the send to Meta failed. Examine the access token and the phone number ID. A temporary token expires. With the test number, the recipient must be in the list of allowed numbers.

If the bridge log says `refused a webhook request`, the App secret is wrong, a proxy changed the body, or the request did not come from Meta. Compare the App secret with App settings, Basic, of the app that has the webhook. The test request without a signature writes the same line. `docker compose logs` or `docker logs <container>` shows the log.

**No reply to one message.** When the agent sends no `speak`, the sender gets nothing ([issue 12](https://github.com/JarbasHiveMind/hivemind-whatsapp-bridge/issues/12)).

**`ValueError: app_secret is required to check the signature of the webhook requests`.** The App secret is empty. With Compose, the container starts again and again with this error. Set `WHATSAPP_APP_SECRET` in your environment or in the file `.env` beside `docker-compose.yml`, then run `docker compose up -d`. With `docker run`, make the container again as in [Update the container](#update-the-container).

**`RuntimeError: NodeIdentity not set`.** The bridge has no access key or no password. [Store the identity](#2-install-the-bridge-and-store-the-identity), or give `--access-key` and `--password`.

**`ConnectionRefusedError: HiveMind refused this identity: invalid api key`.** The server does not know the access key. Compare it with the output of `hivemind-core list-clients` on the server.

**`ConnectionRefusedError: the password is wrong: the server rejected the Noise PSK derived from it`.** Store the password that `add-client` printed.

**`RuntimeError: timed out waiting for handshake`.** The server does not answer. Examine the host, the port and the password. The bridge tries the handshake 10 more times and stops.

**The server key changed.** The bridge stores the key of hivemind-core at the first connection. A server that was installed again has a different key, and the bridge refuses it:

```text
ConnectionRefusedError: HiveMind refused this identity: the server Noise static key for 127.0.0.1:5678 does not match the pinned key. Another machine may be answering at this address. Run 'hivemind-client --app whatsapp-bridge forget-server' only if the master was reinstalled or replaced
```

If you installed the server again, remove the stored key. Give `--host` and `--port` to this command if the identity file does not hold them:

```bash
hivemind-client --app whatsapp-bridge forget-server
```

```text
forgot pinned key for 127.0.0.1:5678
the next connection will trust and pin the key it sees
```

If you did not change the server, find out which machine answers at that address.

**The server refuses the key of the bridge.** The log of hivemind-core says `client Noise static key contradicts the pinned key`. The bridge has a different key than at its first connection. This happens when you delete the key file (`*_noise.key`). It also happens when a bridge that used the shared identity file gets its own identity file. For a container, first add a volume, or the next container has a different key again. Stop the bridge and run `hivemind-core reset-noise-pin <node-id>` on the server. Keep the bridge stopped for one minute, then start it. If you start it earlier, the server can refuse it with `too many failed handshakes`.

**`too many failed handshakes`.** hivemind-core refuses a client for one minute after five failed connections. Find the first error above this line in the bridge log and correct its cause, for example the password or the key. Keep the bridge stopped for one minute, then start it.

---

[Home](index.md) · [Next →](reference.md)
