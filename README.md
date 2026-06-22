# WebExplor Reproduction

This repository contains a compact, runnable reproduction of the core algorithm
from `Automatic Web Testing Using Curiosity-Driven Reinforcement Learning`
(`2103.06018v1.pdf`).

It implements the paper's main ideas:

- Algorithm 1: online web testing loop
- Algorithm 2: preprocessing with URL plus tag-sequence state abstraction
- Curiosity reward: `1 / sqrt(N(s, a, s'))`
- Q-learning policy with Gumbel action selection
- Algorithm 3: DFA-guided trace selection for escaping local optima

The implementation intentionally keeps browser automation behind a small
environment interface. The included demo uses a deterministic toy web
environment, so the algorithm can be tested without installing Selenium,
Playwright, or a browser driver.

## Quick Start On A New Machine

This repo is self-contained for a portable 5-seed smoke experiment. It does not
require the original local benchmark websites, Chrome, Selenium, or Docker.

```powershell
git clone https://github.com/Harryfutcoder/webexplor-implement.git
cd webexplor-implement
python -m pip install -e .
python .\scripts\run_5seed_experiment.py --site toy-demo
```

The script writes WebTest-compatible canonical snapshots under:

```text
webtest_output/result/toy-demo-webexplor-1agent-webexplor-seed*/output_data/
```

It also writes:

```text
webtest_output/summary_5seed.csv
```

On Windows you can also run:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\run_5seed_experiment.ps1
```

## Benchmark Site Configuration

The repository includes a portable 10-site target map in
`configs/sites.example.json`.

- `github` and `odoo` are remote targets and do not need local Docker.
- `4gaboards`, `agilefant`, `gadael`, `nextcloud`, `petclinic`,
  `realworld`, `splittypie`, and `timeoff` are expected to be started with
  Docker on localhost.

See `docs/docker-sites.md` for the configured URLs, ports, and the 3-window
manual run grouping. After starting the Docker containers on a new machine, you
can check the configured ports without launching any WebExplor run:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\check_site_ports.ps1
```

## Run The Demo

```powershell
python -m webexplor --demo --steps 160 --seed 7
```

Expected output is a summary of discovered states, DFA transitions, and any
failure traces.

## Run Tests

```powershell
python -m pytest
```

## Project Layout

- `webexplor/types.py`: shared data types
- `webexplor/preprocess.py`: HTML tag abstraction and valid action extraction
- `webexplor/policy.py`: curiosity model and Q-learning policy
- `webexplor/dfa.py`: DFA construction and curiosity-guided trace selection
- `webexplor/canonical_recorder.py`: side-channel WebTest metric recorder
- `webexplor/core.py`: WebExplor main loop
- `webexplor/envs.py`: demo environment
- `configs/sites.example.json`: portable 10-site target map
- `docs/docker-sites.md`: Docker and remote target notes
- `scripts/check_site_ports.ps1`: localhost port checker for Docker sites
- `scripts/run_5seed_experiment.py`: portable 5-seed runner
- `tests/`: focused tests for the reproduced algorithm

## Notes

The original paper reports a production implementation with more than 5,000
lines of code. This version is a faithful core reproduction rather than a full
browser-testing product. To test a real dynamic web app, implement the
`WebEnvironment` protocol in `webexplor/core.py` with Selenium, Playwright, or
another browser automation backend.

## Canonical Main-table Recorder

The optional `CanonicalMainTableRecorder` writes WebTest-compatible metric
snapshots without feeding canonical state IDs, action counts, graph coverage,
or novelty values back into the algorithm:

```python
from webexplor import CanonicalMainTableRecorder, WebExplor

recorder = CanonicalMainTableRecorder(
    site="petclinic",
    algorithm="webexplor",
    seed="seed1",
    profile="webexplor",
    run_dir="webtest_output/result/petclinic-webexplor-seed1",
)
explorer = WebExplor(env, recorder=recorder)
explorer.run()
```

The recorder writes `output_data/newest.json` during the run and a timestamped
`*-finish.json` file at normal completion. Main-table metrics are computed as:

- `unique_states = len(state_list)`
- `unique_actions = action_list entries with count > 0 excluding RestartAction`

## Real Web Sites

The bundled `toy-demo` environment is for portable reproduction when the target
machine has no benchmark websites configured. To run real sites, implement the
`WebEnvironment` protocol in `webexplor/core.py` with Selenium, Playwright, or
your own browser controller, then pass that environment into `WebExplor`. The
site config files provide target URLs and Docker port expectations; they do not
modify the native WebExplor algorithm or inject canonical recorder state back
into the exploration loop.

The recorder remains a side channel: it observes URL/action/action-result data
and never feeds canonical state IDs, action counts, graph coverage, or novelty
signals back into WebExplor.
