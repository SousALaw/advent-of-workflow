# Firmware Upgrade, Engines Running

Run with Python 3.12, `pip install "dapr[workflow]==1.19.1"`, Dapr 1.19.3 and the SQLite component here. From this directory start a sidecar in a separate terminal:

```sh
dapr run --app-id planner --dapr-http-port 3500 --dapr-grpc-port 50001 --resources-path components
```

Keep that sidecar, placement, scheduler and state store running across both releases. Run these commands one at a time:

```sh
python planner.py v1 ../waiting.id
python planner.py v2 ../waiting.id
```

The first worker registers only v1 and its activity. It exits after the waiting status is visible, leaving the workflow ID in the handoff file. The second worker registers both versions, checks the old instance, starts v2 by name and dispatches both. Inspect the histories before pressing Enter. Each pair gets fresh IDs.

- [v1](v1.png) resumes directly into two region activities.
- [v2](v2.png) uses two child workflows. The first airspace check fails after saving the count. The SDK retries it after one second.

[Run evidence](runs.json) contains the two status outputs and selected event fields from the SDK history. Both routes cover north and east (4 + 3 legs).
