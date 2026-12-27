# Miabi workspace dashboard for Homepage

A [Homepage](https://github.com/gethomepage/homepage) dashboard that shows one Miabi
workspace at a glance, using only Miabi's REST API (`/api/v1`) with a read-only key.

![Miabi workspace dashboard in the default Petals look: workspace, traffic and live application tiles](docs/look-petals.jpg)

It comes in [six looks](#looks).

## What's on it

| Group | Tile | Miabi endpoint |
|---|---|---|
| Workspace | Overview: apps, running, failed, databases | `GET /workspaces/{ws}/overview` |
| | Live usage: containers, CPU cores, memory, egress | `GET /workspaces/{ws}/usage/live` |
| | Plan & quota: plan, apps, reserved memory, storage | `GET /workspaces/{ws}/usage` |
| | Visitors now (last 5 min) | `GET /workspaces/{ws}/analytics/live` |
| Traffic | HTTP 24h: requests, visitors, error rate, egress | `GET /workspaces/{ws}/analytics/summary?range=24h` |
| | Performance 24h: p50 / p95 / p99 | same |
| | Status codes 24h: 2xx / 3xx / 4xx / 5xx | `analytics/summary` → `status` |
| | Top pages 24h | `GET /workspaces/{ws}/analytics?range=24h` |
| Applications | App status, live, failing first (click → app) | `GET /workspaces/{ws}/apps?live=true&sort=status` |
| | Recently deployed, newest release first | `GET /workspaces/{ws}/apps?sort=-last_deployed_at` |
| | Recent events (click → app) | `overview` → `recent_events[]` |
| Data | Largest databases | `GET /workspaces/{ws}/databases?sort=-size` |
| | Largest volumes | `GET /workspaces/{ws}/volumes?sort=-size` |
| | Stacks, those with failing apps first | `GET /workspaces/{ws}/stacks?sort=status` |
| Platform | Console & API docs with up/down dots, plus shortcuts | `/healthz`, `/openapi.json` |

The list tiles let Miabi do the work: `?sort=<field>` (prefix `-` for descending) orders the
list on the server, and `?live=true` adds each app's observed container state (`live.status`,
ready/desired replicas, restarts, uptime), read from the engine rather than the status stored at
deploy time. Sorting by `status` puts trouble first (failed, exited, unhealthy, no container),
then transitions (deploying, restarting), then stopped, then running, so the top of the tile is
what needs attention. Both need a Miabi release with list sorting (`?sort=` was added
alongside sorted, grouped and pinned resource lists in the console).

Every link into the console carries `?workspace=<your workspace>`, so clicking a tile or a list
row switches the console to this workspace first, even if you were last working in another one
(and after sign-in, if your session had expired). The console drops the parameter once it has
switched.

Logos load from miabi.io (`logo-gradient.svg`, `logo-white.svg`); other icons are Material
Design and Simple Icons, so nothing needs to be shipped beside the config.

![Platform shortcuts with health dots, and Miabi bookmarks](docs/dashboard-platform.png)

## 1. Create an API key

In the Miabi console, create a **workspace-scoped API key with the Viewer role**. Every
endpoint above needs only Viewer. Keep it out of Git.

## 2a. Run it on Miabi

```bash
printf '%s' 'mb_…' | miabi secrets set homepage-miabi-key --from-file -
# replace the two CHANGE-ME values in miabi.yaml (console URL, workspace), then:
miabi apply -f miabi.yaml --dry-run
miabi apply -f miabi.yaml
```

The bundle is plain `miabi.io/v1` documents:

- `Config/homepage-config` holds the four YAML files, rendered on `<< >>` so Homepage's own
  `{{HOMEPAGE_VAR_*}}` placeholders pass through untouched. They are copies of `./config`:
  see [Editing](#editing).
- `Config/homepage-look` holds the look: `custom.css` and `background.svg`, copies of
  `./looks/petals`. See [Looks](#looks) to swap it.
- `Volume/homepage-data` (1Gi) is mounted at `/app/config`. Homepage writes its default files
  and logs there, and under a restricted security profile (non-root uid) only a volume is
  writable. The dashboard files are mounted read-only on top of it, at
  `/app/config/*.yaml` and `/app/config/custom.css`. Nesting a config inside a volume needs a Miabi release that allows it.
- `Application/homepage` runs a pinned image with an HTTP health check (`/api/healthcheck`),
  rolling deploys, `noNewPrivileges` and resource limits. It is served through external access
  at `homepage.<base-domain>`, and `HOMEPAGE_ALLOWED_HOSTS` is filled in from its own public
  host at deploy time. The API key is read from the vault at each deploy, so rotating
  `homepage-miabi-key` redeploys the dashboard.

For a custom hostname, add a `Route` (`hosts: [home.example.com]`, `app: homepage`, `port: http`).
If your console's certificate comes from a private CA, add that CA as a second `Config`, mount
it into the app, and point `NODE_EXTRA_CA_CERTS` at it, so Homepage's Node runtime trusts it.

To remove it: `miabi delete -f miabi.yaml`.

## 2b. Or run it with Docker Compose

```bash
cp .env.example .env     # URL, workspace handle, API key, allowed host
docker compose up -d     # → http://localhost:3000
```

## Looks

A look changes the top bar, background and colours. The tiles and layout stay the same.

| Petals (default) | Routes |
|---|---|
| ![Petals: Miabi mark on navy with a floating glass bar](docs/look-petals.jpg) | ![Routes: traffic paths on near-black with a slim bar](docs/look-routes.jpg) |
| The Miabi mark on navy, floating glass bar | Traffic paths on near-black, slim bar that stays visible as you scroll |

| Dusk | Daylight |
|---|---|
| ![Dusk: violet hills under a moon with a large header](docs/look-dusk.jpg) | ![Daylight: lilac sunrise on white](docs/look-daylight.jpg) |
| Violet hills under a moon, large open header | Light look for bright rooms, lilac sunrise on white |

| Contrast | Classic |
|---|---|
| ![Contrast: white on pure black with large figures](docs/look-contrast.jpg) | ![Classic: plain slate](docs/look-classic.jpg) |
| Pure black, larger and bolder text, no picture. For wall screens and easier reading | Plain slate, no background image |

**On Miabi**, install `miabi.yaml` first, then apply the look you want:

```bash
miabi apply -f looks/dusk/miabi.yaml     # or petals, routes, daylight, contrast, classic
```

Every look file defines the same `Config/homepage-look`, so applying one replaces the last and
Miabi redeploys the dashboard. Two things to know:

- `miabi.yaml` includes Petals. After applying it again, re-apply your look.
- Don't use `--prune` with a look file: it names only the look, so pruning would delete the
  rest of the dashboard.

**With Docker Compose**, set `HOMEPAGE_LOOK=dusk` in `.env` and run `docker compose up -d`.

**To make your own**, copy a folder in `looks/`, change `custom.css` and `background.svg`, update
the name in the comments and description of its `miabi.yaml`, then sync as below.

### Share your look

Made one you like? Open a pull request with:

- the folder in `looks/`, synced with `scripts/sync-manifests.py`
- a 1440 × 1000 screenshot at `docs/look-<name>.jpg`, with no real workspace data in it
- a row in the table above

Check it on a phone-sized screen too, and only use images you have the right to share.

## Editing

Edit the files in `config/` and `looks/`, never the copies inside the `miabi.yaml` manifests. Then
copy your changes into the manifests (needs only Python 3):

```bash
scripts/sync-manifests.py            # update every manifest
scripts/sync-manifests.py --check    # only report what is out of date, as CI does
```

## Notes

- `HOMEPAGE_VAR_MIABI_WORKSPACE` accepts the workspace **name handle**, numeric id, or uid.
- Miabi wraps responses as `{"success": true, "data": …}`, so the mappings use
  `field: { data: … }`.
- Change the analytics window by editing `?range=24h` (`1h`, `7d`, `30d`, …).
- Error rate comes back as 0–1, and the tile scales it ×100. Plan memory and storage come back
  in MiB and are scaled to bytes.
- Multiple workspaces: duplicate the `Workspace`/`Traffic` groups and point each copy at a
  different handle (add `HOMEPAGE_VAR_MIABI_WORKSPACE_2`, etc.). One key reading several
  workspaces needs to be an account-level key.

## License

[MIT](LICENSE)
