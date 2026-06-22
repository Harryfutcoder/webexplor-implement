# Docker Site Targets

Use `configs/sites.example.json` as the portable target map for the 10-site
benchmark set. The split is:

- Remote only: `github`, `odoo`
- Docker on localhost: `4gaboards`, `agilefant`, `gadael`, `nextcloud`,
  `petclinic`, `realworld`, `splittypie`, `timeoff`

This repository records the ports and URLs that WebExplor/QExplore should
target. It does not vendor the third-party benchmark application source trees
or Docker images. On a new machine, start equivalent Docker containers so the
listed localhost ports respond, then run your 5-seed experiments against those
URLs.

## Target Table

| Site | Docker | URL | Notes |
| --- | --- | --- | --- |
| `4gaboards` | Yes | `http://localhost:3000` | Local app container |
| `agilefant` | Yes | `http://localhost:8084/agilefant` | Login path: `/agilefant/login` |
| `gadael` | Yes | `http://localhost:3001` | Login path uses hash route: `/#/login` |
| `github` | No | `https://github.com` | Public remote target |
| `nextcloud` | Yes | `http://localhost:8082/apps/files/` | Default local test account: `admin` / `admin123` |
| `odoo` | No | `https://runbot.odoo.com/` | Remote runbot target |
| `petclinic` | Yes | `http://localhost:8081` | Local app container |
| `realworld` | Yes | `http://localhost:4203` | Local Docker target for portable runs |
| `splittypie` | Yes | `http://localhost:4200` | Local app container |
| `timeoff` | Yes | `http://localhost:3002` | Login path: `/login` |

## Quick Port Check

After the Docker containers are up, check only the configured localhost ports:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\check_site_ports.ps1
```

The script skips `github` and `odoo` because they are remote targets. A failing
port check means the corresponding Docker container is not listening on the
expected host port yet.

## Run Grouping

The example config keeps the earlier 3-window split:

- `window-1`: `4gaboards`, `petclinic`, `agilefant`
- `window-2`: `splittypie`, `realworld`, `nextcloud`
- `window-3`: `gadael`, `timeoff`, `github`, `odoo`

The grouping is metadata only. It is meant to help you manually split terminal
windows; it does not change WebExplor state abstraction, action selection,
reward, Q-table, DFA, or exploration logic.
