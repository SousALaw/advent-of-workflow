# Reindeer Telemetry Array

[Challenge 4](https://github.com/diagrid-labs/advent-of-workflow/issues/11) tracks Comet until the harness reports flight readiness or the cycle budget runs out.

Each generation reads one sample. If the monitor needs another sample, it waits on a three-second durable timer and calls `continue_as_new` with the next cycle number and the accumulated alerts. The readiness check takes priority on the last allowed cycle.

## Run locally

Use Python 3.12 and Dapr with Placement, Scheduler and an actor state store. This run used Dapr OSS 1.19.3.

    python -m pip install -r requirements.txt
    python -m unittest -v
    dapr run --app-id monitor -- python monitor.py

Open the printed instance in the Dapr Dev Dashboard under Workflows before pressing Enter.

## What to check

The [final generation](event-history.png) of instance `0caea9a05cd246baa0fe5020a975587a` starts at cycle 4. Its input already contains both alerts, a heart rate of 91 in cycle 2 and harness tension of 455 in cycle 3. The [SDK history](history.json) shows a single call to `read_telemetry`. The [result](output.json) reports four cycles, two alerts and `flight-ready`.
