"""One management operation per command, against the station sidecar."""
import json
import sys

from dapr.ext.workflow import DaprWorkflowClient

ORDER = {
    "launchId": "XMAS-EVE-26",
    "districts": [
        {"district": "north-ridge", "households": 120},
        {"district": "glacier-bay", "households": 75},
        {"district": "aurora-flats", "households": 210},
    ],
}

client = DaprWorkflowClient()
action = sys.argv[1]
if action == "start":
    print(client.schedule_new_workflow("launch", input=ORDER))
elif action == "pause":
    client.pause_workflow(sys.argv[2])
elif action == "resume":
    client.resume_workflow(sys.argv[2])
elif action == "go":
    client.raise_workflow_event(sys.argv[2], "go-no-go", data={"decision": "go"})
elif action == "status":
    state = client.get_workflow_state(sys.argv[2])
    print(state.runtime_status.name, state.serialized_custom_status)
    if state.serialized_output:
        print(json.loads(state.serialized_output))
else:
    raise SystemExit("Use start, status ID, pause ID, resume ID or go ID")
