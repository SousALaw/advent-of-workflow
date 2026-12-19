"""The Nice List Terminal, Advent of Workflow challenge 3."""

from datetime import timedelta

from dapr.ext.workflow import DaprWorkflowClient, WorkflowRuntime, WorkflowStatus, when_any

CHILD = {
    "childId": "C-104",
    "child": "Bo",
    "deeds": [
        {"deed": "shared sledge", "points": 20},
        {"deed": "fed reindeer", "points": 15},
        {"deed": "snowball at elf", "points": -10},
        {"deed": "tidied workshop", "points": 25},
    ],
}


def score_conduct(ctx, deeds):
    return sum(item["points"] for item in deeds)


def terminal(ctx, child):
    score = yield ctx.call_activity(score_conduct, input=child["deeds"])
    if score < 40 or score > 60:
        band = verdict = "naughty" if score < 40 else "nice"
        decider = "score"
    else:
        band = "grey"
        event = ctx.wait_for_external_event("verdict")
        timer = ctx.create_timer(timedelta(seconds=15))
        winner = yield when_any([event, timer])
        if winner is event:
            verdict = event.get_result()["verdict"]
            decider = "operator"
        else:
            verdict = "nice"
            decider = "timeout"

    return {
        "childId": child["childId"],
        "score": score,
        "band": band,
        "verdict": verdict,
        "decider": decider,
        "giftBudget": 100 if verdict == "nice" else 0,
    }


def main():
    runtime = WorkflowRuntime()
    runtime.register_workflow(terminal)
    runtime.register_activity(score_conduct)
    runtime.start()
    try:
        client = DaprWorkflowClient()
        for label in ("A", "B"):
            instance = client.schedule_new_workflow(terminal, input=CHILD)
            print(label, instance, flush=True)
            if label == "A":
                client.wait_for_workflow_start(instance, timeout_in_seconds=30)
                input("Press Enter to send the operator verdict within 15 seconds. ")
                client.raise_workflow_event(instance, "verdict", data={"verdict": "naughty"})
            state = client.wait_for_workflow_completion(instance, timeout_in_seconds=60)
            if not state or state.runtime_status != WorkflowStatus.COMPLETED:
                raise RuntimeError(f"Check event history for {instance}")
            print(state.serialized_output, flush=True)
        input("Press Enter after capturing both event histories. ")
    finally:
        runtime.shutdown()


if __name__ == "__main__":
    main()
