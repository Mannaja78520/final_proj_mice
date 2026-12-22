# MICE All-Jao Games Launcher

Bridges the local All-Jao-Games web server (:4173) into MICE Hub and forwards game win events to the prize machine.

## Run Modes (Standalone / Hub)

- **Via Hub:** `http://127.0.0.1:8642/app/all-jao/` (proxies local partner :4173)

## Connected Apps & Integration

| App | Direction | What is shared |
| --- | --- | --- |
| `Kittifirst/All-Jao-Games` (:4173) | Partner | Runs the local café games |
| `apps/gacha` | Downstream | `link.js` posts `alljao:win` to `/api/gacha/game` with `defaultPerson: "@face"` |
| `apps/faces` | Indirect | Hub resolves `@face` to the current player alias |

## Reuse & Modding

- Configuration lives in `config/` (`config/partners.json`, `config/all-jao.json` if present) rather than hardcoded URLs.
- See [apps/README.md](../README.md) for the full MICE ecosystem map.
