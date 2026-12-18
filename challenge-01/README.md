# The Pneumatic Letter Tube

[Challenge 01](https://github.com/diagrid-labs/advent-of-workflow/issues/8) uses one Python workflow and three sequential Dapr activities. `extract_wishes` iterates the catalogue once so reverse ordering and repeated keywords in the letter do not affect the result. `check_nice_list` carries those wishes forward and adds the score. `assign_gift` uses that score and keeps the zeroes in the letter ID.

## Reproduce

Use Python 3.12 with a virtual environment, a local Dapr 1.19 installation with an actor state store, Placement and Scheduler, and the [Dapr Dev Dashboard](https://github.com/diagridio/dev-dashboard). Run these commands in this directory.

```sh
python -m pip install -r requirements.txt
python -m unittest -v
dapr run --app-id letter-tube -- python letter.py
```

Open the printed instance in the dashboard under **Workflows**. The process waits for Enter after printing the result so that the sidecar remains available while inspecting the run.

## Evidence

The [event history](event-history.png) shows the three scheduled activities, their completions and the final result. [output.json](output.json) contains the workflow output. This run used Dapr OSS 1.19.3, Python SDK 1.19.1, a local in-memory actor store and Dev Dashboard 0.0.32 pointed at the sidecar directly. No cloud bonus is claimed.

The three unit tests use a simulated scheduler. The screenshot comes from a separate live Dapr run. Codex assisted with implementation, tests, local execution and documentation.
