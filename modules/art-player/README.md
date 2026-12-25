# A.R.T. Player (Home Assistant custom integration)

Turns each phone, tablet or watch that has a voice button into a Home Assistant device, so its voice requests carry
their own `device_id`. When the device runs a player app with the small HTTP API below, it also gets:

- **«<device> · Voz»** (media_player): plays answers (`tts.speak`), stored clips (`media_content_id: clip:<id>[:<lang>]`),
  stop and volume.
- **«<device> · Reacción»** (switch): the app's on-screen reaction setting.

Leave the address and token empty for a device that only asks (a watch or a web app): you get the device, no entities.

## Install

```sh
HA_CONFIG=/path/to/ha/config ./setup.sh
```

Restart Home Assistant, then **Settings › Devices & services › Add integration › A.R.T. Player**:
name, the device's IP and whether it plays answers. With an IP, HA pairs: the device shows «Allow Home Assistant?»
with a 4-digit code that HA also shows; tap **Allow** and the token comes back to HA only (nobody types or sees it).
**Reconfigure** changes the IP and pairs again; the `device_id` stays the same.
The token is stored only in Home Assistant's config entry.

**Dual-boot PCs:** each OS's app pairs with its own token. HA keeps the one in use and the previous one; on a 401 it
tries the other and swaps if that works, so switching OS raises no repair. A repair (re-pair) shows only when both
tokens are rejected.

**Service `art_player.react`:** `entity_id` (the «· Voz» players) and `state` (`thinking`, `answering` or `off`)
drive the app's on-screen reaction.

## Device API (port 8733)

Every call carries `Authorization: Bearer <token>` (401 otherwise) and `X-HA-Base: <HA internal URL>`, so the app can
resolve `/local/...` paths from a clips manifest without storing an address.

| Call | Body / reply |
|---|---|
| `POST /ha/play` | `{"url": "<absolute URL>"}` |
| `POST /ha/clip` | `{"id": "...", "lang": "es"}` (lang optional) |
| `POST /ha/stop` | `{}` |
| `POST /ha/volume` | `{"level": 0.0–1.0}` |
| `POST /ha/reaction` | `{"on": true}` |
| `GET /ha/state` | `{"playing", "volume", "reaction", "url"?, "clips_version"?}` (polled every 10 s) |
| `GET /ha/clips` | `{"version", "ids"}` |
| `POST /ha/pair` | `{"nonce", "code", "name", "ha_base"}` → `{"token", "nonce"}` after Allow (no Bearer) |
| `POST /ha/react` | `{"state": "thinking"\|"answering"\|"off"}` |

An unreachable device shows as unavailable and comes back on its own.
