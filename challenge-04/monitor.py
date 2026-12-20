"""Comet's telemetry monitor for Advent of Workflow challenge 4."""

from datetime import timedelta

from dapr.ext.workflow import DaprWorkflowClient, WorkflowRuntime, WorkflowStatus

INITIAL = {"reindeer": "Comet", "cycle": 1, "cycleBudget": 6, "alerts": []}
READINGS = {
    "Comet": {
        1: (62, 310, False),
        2: (91, 320, False),
        3: (70, 455, False),
        4: (66, 300, True),
    }
}
LIMITS = {"heartRate": 85, "harnessTension": 400}


def read_telemetry(ctx, request):
    heart, tension, ready = READINGS[request["reindeer"]][request["cycle"]]
    return {"heartRate": heart, "harnessTension": tension, "flightReady": ready}


def monitor(ctx, state):
    cycle = state["cycle"]
    request = {"reindeer": state["reindeer"], "cycle": cycle}
    reading = yield ctx.call_activity(read_telemetry, input=request)
    alerts = state["alerts"] + [
        {"cycle": cycle, "metric": metric, "value": reading[metric]}
        for metric, limit in LIMITS.items()
        if reading[metric] > limit
    ]

    if reading["flightReady"] or cycle == state["cycleBudget"]:
        return {
            "reindeer": state["reindeer"],
            "cyclesRun": cycle,
            "alertCount": len(alerts),
            "alerts": alerts,
            "status": "flight-ready" if reading["flightReady"] else "budget-exhausted",
        }

    yield ctx.create_timer(timedelta(seconds=3))
    ctx.continue_as_new({**state, "cycle": cycle + 1, "alerts": alerts})


def main():
    runtime = WorkflowRuntime()
    runtime.register_workflow(monitor)
    runtime.register_activity(read_telemetry)
    runtime.start()
    try:
        client = DaprWorkflowClient()
        instance = client.schedule_new_workflow(monitor, input=INITIAL)
        print("Workflow instance", instance, flush=True)
        state = client.wait_for_workflow_completion(instance, timeout_in_seconds=90)
        if not state or state.runtime_status != WorkflowStatus.COMPLETED:
            raise RuntimeError(f"Check event history for {instance}")
        print(state.serialized_output, flush=True)
        input("Press Enter after capturing the last generation. ")
    finally:
        runtime.shutdown()


if __name__ == "__main__":
    main()
