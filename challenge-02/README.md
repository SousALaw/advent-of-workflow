# Assembly Bay Seven

[Challenge 2](https://github.com/diagrid-labs/advent-of-workflow/issues/9) builds one toy per activity. The workflow schedules the entire list before yielding once to Dapr's when_all. Results follow input order, so duplicate toys keep their positions even if the last bench finishes first. Unknown codes are treated as defective and add no weight.

## Run locally

Use Python 3.12, Dapr OSS 1.19.3, Placement, Scheduler and an actor state store. From this directory in a virtual environment run

    python -m pip install -r requirements.txt
    python -m unittest -v
    dapr run --app-id assembly -- python assembly.py

Open Workflows in Dapr Dev Dashboard and select the printed instance before pressing Enter. Check that all six manufacture tasks are scheduled before the first completion.

## Verification

The [SDK history](history.json) contains selected fields from get_workflow_history in service order for the live run. The [output](output.json) excludes YOYO from the weight and counts five built toys. The tests separately complete SDK tasks in reverse order to exercise the join.

Codex assisted with code, tests, execution and documentation. No cloud bonus claimed.
