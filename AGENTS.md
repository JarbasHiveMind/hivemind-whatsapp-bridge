# AGENTS.md: hivemind-whatsapp-bridge

Connects WhatsApp to a HiveMind mesh through Meta's WhatsApp Business Cloud API. A text message goes to [hivemind-core](https://github.com/JarbasHiveMind/HiveMind-core) as an utterance. The spoken reply goes back to the sender.

## Map

- `hivemind_whatsapp_bridge/__init__.py`: the `HiveMindWhatsappBridge` class.
- `hivemind_whatsapp_bridge/__main__.py`: the command line.
- `tests/test_bridge.py`: the bridge with mocks on both sides.
- `tests/test_identity.py`: the identity, against a hivemind-core on a loopback port.
- `tests/e2e/test_webhook_signature.py`: signed and unsigned requests, against a hivemind-core in the same process.
- `tests/test_version_file.py`: the version block that the release workflow reads.
- `docs/`: [index](docs/index.md), setup, reference.
- `Dockerfile`, `docker-compose.yml`: the container. `.dockerignore` keeps the files that can hold credentials out of the image.

## Setup and test

```bash
uv venv
uv pip install -p .venv/bin/python --prerelease=allow -e ".[test]"
.venv/bin/python -m pytest tests/ -q
```

No test calls Meta, so the tests do not prove delivery to WhatsApp.

## Rules

- `HiveMindWhatsappBridge.__init__` builds the client and does not connect. `connect_hivemind()` calls `connect()` one time. Do not call `run_forever()`: `connect()` starts the reconnect thread.
- `connect()` gets a finite `handshake_max_retries`. The client default retries without end.
- The client gets the identity of the application `whatsapp-bridge`. hivemind-core pins the key of a client, so a change of identity location breaks an installation.
- `handle_webhook()` checks the raw body with `is_signed()` before it parses the body, and answers 403 to an unsigned request. The signature covers the bytes that Meta sent. Do not check a body that was parsed and serialized again.
- Drop input that arrives before the connection is complete.
- Send the text of a `speak` reply without changes.
- hivemind-core owns the permissions of the client. Do not work around a denial.
- Reply handlers run on the thread of the HiveMind client and send with a blocking call. A change to an async client needs `asyncio.run_coroutine_threadsafe`.

## Contributions

- Open a draft pull request into `dev`. Do not push to `dev` or `master`. Do not merge release pull requests.
- Use conventional commits. `feat:` is only for a change that a user sees.
- Do not edit `version.py` or `CHANGELOG.md`.
- A regression test fails without the fix.
- Use floor pins and no lockfile. Do not add a GPL or AGPL dependency.
