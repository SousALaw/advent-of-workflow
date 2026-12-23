# Sleigh Bay Rollback

[Challenge 7](https://github.com/diagrid-labs/advent-of-workflow/issues/14) asks what happens when a pilot is unavailable after three successful reservations. The expected count is three releases. No pilot reservation succeeded, so there is no pilot to release.

The workflow records each receipt only after its activity succeeds. Dapr retries the reservation before the generator sees a failure. On exhaustion, the workflow passes the saved receipts to separate release activities in reverse order. A failed release would propagate rather than reporting a successful rollback.

## Run

Use Python 3.12 and a local Dapr installation with Placement, Scheduler and an actor state store. The example activities use only the supplied input. This run used Dapr OSS 1.19.3.

    python -m pip install -r requirements.txt
    python -m unittest -v
    dapr run --app-id booking -- python booking.py

Open the printed instance ID under Workflows in the Dapr Dev Dashboard before pressing Enter.

## Evidence

Instance `b125303dbbee4e5c8727cfdd347fefa9` completed with [status compensated](output.json). The [Dashboard](event-history.png) and [event history](history.json) show three failed pilot attempts (4, 6, 8) separated by retry timers. Only after task 8 failed did tasks 9, 10 and 11 release the bay, wrapping line and stock.

The four unit tests exercise the generator with a simulated final failure or success. The runtime history verifies the retry timing.
