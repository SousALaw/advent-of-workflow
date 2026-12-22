# Vacuum Tube Failure

[Challenge 6](https://github.com/diagrid-labs/advent-of-workflow/issues/13) retries each flickering tube independently. The counter is saved through the Dapr state API before the activity can throw. A new workflow ID gives every run its own set of keys.

## Run locally

Use Python 3.12, Dapr with Placement and Scheduler, and a persistent Dapr state store named `statestore`. The recorded run used Dapr OSS 1.19.3 with the included SQLite component. The sample DB is local to the sidecar's working directory.

    python -m pip install -r requirements.txt
    python -m unittest -v
    dapr run --app-id tubes --resources-path ./components -- python tubes.py

Open the printed instance in the Dapr Dev Dashboard under Workflows before pressing Enter.

## Check the run

The [Dashboard](event-history.png) and [history](history.json) for instance `14285e9bb7cd447d90fcae39da4fc3c4` show six initial tasks scheduled before the first failure. The SDK retried five times across T1, T3 and T5. All six tests succeeded in 11 attempts.

The supplier was closed. The order failed once and the workflow recorded that failure in the [report](output.json). The pinned Python SDK exposes NonRetryableError in its internal durable task module. The order call has no retry policy.
