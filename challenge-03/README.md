# The Nice List Terminal

[Challenge 3](https://github.com/diagrid-labs/advent-of-workflow/issues/10) uses the same input twice. The deeds add up to 50, inside the inclusive 40–60 band. Only that band needs a decision. The workflow yields `when_any` on the external event and a durable 15-second timer.

## Try both paths

Use Python 3.12 and a local Dapr installation with Placement, Scheduler and an actor state store. These runs used Dapr OSS 1.19.3.

    python -m pip install -r requirements.txt
    python -m unittest -v
    dapr run --app-id terminal -- python terminal.py

For A, press Enter at the first prompt within 15 seconds. The demo client sends a `naughty` verdict. B starts automatically and the client sends nothing. Once both have finished, open their IDs in the Dapr Dev Dashboard under Workflows. Press Enter again to exit.

## Results

| Run | Instance | Deciding event | Gift budget | Evidence |
| --- | --- | --- | --- | --- |
| A | `07935899d50a4610b257cc29ad4bbf71` | EventRaised (verdict) | 0 | [Dashboard](event-history-a.png) · [History](history-a.json) · [Output](output-a.json) |
| B | `f36334b371d04a53b2bae0ecf7f3d5fd` | TimerFired | 100 | [Dashboard](event-history-b.png) · [History](history-b.json) · [Output](output-b.json) |

The dashboard lists two TimerCreated entries. Entry #2 represents the event wait and #3 is the deadline. For A, a local test driver sent Enter at the client prompt after the timer appeared in the SDK history. That keeps the event from arriving before the score is ready.

Codex assisted with implementation, tests, the local runs, documentation and submission. No cloud bonus claimed.
