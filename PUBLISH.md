# Publish And Run

## Push From This Machine

```powershell
cd "C:\Users\SUST\Documents\New project"
git -c safe.directory="C:/Users/SUST/Documents/New project" add .gitignore README.md PUBLISH.md pyproject.toml configs docs scripts tests webexplor
git -c safe.directory="C:/Users/SUST/Documents/New project" commit -m "Add portable WebExplor reproduction"
git -c safe.directory="C:/Users/SUST/Documents/New project" branch -M main
git -c safe.directory="C:/Users/SUST/Documents/New project" remote add origin https://github.com/Harryfutcoder/webexplor-implement.git
git -c safe.directory="C:/Users/SUST/Documents/New project" push -u origin main
```

If `origin` already exists, replace the `remote add` line with:

```powershell
git -c safe.directory="C:/Users/SUST/Documents/New project" remote set-url origin https://github.com/Harryfutcoder/webexplor-implement.git
```

## Run On Another Machine

```powershell
git clone https://github.com/Harryfutcoder/webexplor-implement.git
cd webexplor-implement
powershell -ExecutionPolicy Bypass -File .\scripts\bootstrap_and_run_5seed.ps1
```

Results are written to:

```text
webtest_output/result/toy-demo-webexplor-1agent-webexplor-seed*/output_data/
webtest_output/summary_5seed.csv
```

## Configure Real Benchmark Sites

The repository now includes `configs/sites.example.json` and
`docs/docker-sites.md`.

- `github` and `odoo` are remote targets.
- Every other benchmark site in the config should be provided by Docker on the
  listed localhost port.

After starting the Docker containers on the other machine, check the configured
ports with:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\check_site_ports.ps1
```
