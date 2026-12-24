# Mission Control

[Challenge 8](https://github.com/diagrid-labs/advent-of-workflow/issues/15) uses one child workflow per stage. Three stages plus ignition make four completions on go. A no-go decision stops at three. The two 30-second holds are durable timers.

## Run locally

Use Python 3.12 and Dapr with Placement, Scheduler and an actor state store. The recorded run used Dapr OSS 1.19.3. The API is a local demo bound to 127.0.0.1 without authentication. Keep it on loopback with a dedicated app ID.

    python -m pip install -r requirements.txt
    python -m unittest -v
    dapr run --app-id mission -- python mission.py

Use http://127.0.0.1:8198 as the base URL. POST /launches returns HTTP 202 with an instance ID and a relative status URL in the body and the Location header. Use that status URL as L below. JSON requests should use application/json.

| Request | When to use it |
| --- | --- |
| GET L | Check status, progress and output. |
| POST L/pause | Pause during a hold. Confirm SUSPENDED with GET L. |
| POST L/resume | Resume. Wait for progress to read awaiting decision. |
| POST L/go-no-go | Send {"decision":"go"} or {"decision":"no-go"}. |
| GET L/history | Look up rerunnable events by ID. |
| POST L/rerun | After completion, send {"eventId":5} for this example. Follow the new status URL and send go again when prompted. |
| POST L/terminate | End a separate test launch. |
| DELETE L | Purge a completed or terminated launch after capturing evidence. |

## Recorded runs

- [Original Dashboard](original.png) · [history](original-history.json) · [status](original-result.json)
- [Rerun Dashboard](rerun.png) · [history](rerun-history.json) · [status](rerun-result.json)
- [Local API calls](requests.txt) in order, with consecutive successful status polls collapsed. Times are UTC+8. History timestamps are UTC.

The original paused during the first hold. The API rejected event 8 (execution completed) with 404. Event 5 created the warm-engines child, so rerunning from that point reused the prefix of the original history. Both instances reached launched. Each shows the earlier pause and resume, although only the original received those commands.

After both screenshots, the rerun and original were purged. The last launch exercises termination separately. A status check returned 404 after each purge.
