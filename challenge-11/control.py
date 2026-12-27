"""Run commands against the station sidecar."""
import json
import sys

from dapr.ext.workflow import DaprWorkflowClient

ORDER = {"shipmentId": "SH-21", "toys": ["TRAIN", "DOLL", "KITE"], "colour": "red"}

client = DaprWorkflowClient()
action = sys.argv[1]
if action == "start":
    print(client.schedule_new_workflow("shipment", input=ORDER))
elif action == "confirm":
    client.raise_workflow_event(sys.argv[2], "shipment-confirmed", data={"carrier": "polar-express"})
elif action == "status":
    state = client.get_workflow_state(sys.argv[2])
    print(state.runtime_status.name, state.serialized_custom_status)
    if state.serialized_output:
        print(json.loads(state.serialized_output))
else:
    raise SystemExit("Use start, status ID or confirm ID")
