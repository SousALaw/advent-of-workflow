# Assembly Bay Seven

[Challenge 2](https://github.com/diagrid-labs/advent-of-workflow/issues/9) builds one toy per activity. The workflow schedules the entire list before yielding once to Dapr's when_all. Results follow input order, so duplicate toys keep their positions even if the last bench finishes first. Unknown codes are treated as defective and add no weight.

## Run locally

Use Python 3.12, Dapr OSS 1.19.3, Placement, Scheduler and an actor state store. From this directory in a virtual environment run

    python -m pip install -r requirements.txt
    python -m unittest -v
    dapr run --app-id assembly -- python assembly.py

Open Workflows in Dapr Dev Dashboard and select the printed instance before pressing Enter. Check that all six manufacture tasks are scheduled before the first completion.

## Verification

The [Dapr Dev Dashboard screenshot](event-history.png), [SDK history](history.json) and [manifest](output.json) come from instance `b5f4d4d3c7024bad97d357ec939b79a1`. All six `manufacture` tasks were scheduled before the first one completed. The five accepted toys weigh 5000 grams in total.

The history preserves the order returned by `get_workflow_history`. The tests separately complete SDK tasks in reverse order to exercise the join.

Codex assisted with code, tests, execution and documentation. No cloud bonus claimed.
