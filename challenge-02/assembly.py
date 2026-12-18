"""Assembly Bay Seven, Advent of Workflow challenge 2."""

from dapr.ext.workflow import DaprWorkflowClient, WorkflowRuntime, WorkflowStatus, when_all

CATALOGUE = {
    "TRAIN": (1200, False),
    "DOLL": (450, False),
    "KITE": (300, False),
    "ROBOT": (2100, False),
    "DRUM": (950, False),
    "BLOCKS": (600, False),
    "PUZZLE": (350, False),
    "YOYO": (80, True),
}
CRATE = {"crateId": "CR-7", "toys": ["TRAIN", "DOLL", "KITE", "ROBOT", "YOYO", "DRUM"]}


def manufacture(ctx, code):
    grams, defective = CATALOGUE.get(code, (0, True))
    return {"toy": code, "grams": grams, "defective": defective}


def assembly(ctx, crate):
    tasks = [ctx.call_activity(manufacture, input=code) for code in crate["toys"]]
    results = (yield when_all(tasks)) if tasks else []
    defective = [r["toy"] for r in results if r["defective"]]
    return {
        "crateId": crate["crateId"],
        "total": len(results),
        "built": len(results) - len(defective),
        "defective": defective,
        "totalWeightGrams": sum(r["grams"] for r in results if not r["defective"]),
    }


def main():
    runtime = WorkflowRuntime()
    runtime.register_workflow(assembly)
    runtime.register_activity(manufacture)
    runtime.start()
    try:
        client = DaprWorkflowClient()
        instance = client.schedule_new_workflow(assembly, input=CRATE)
        print("Workflow instance", instance, flush=True)
        state = client.wait_for_workflow_completion(instance, timeout_in_seconds=60)
        if not state or state.runtime_status != WorkflowStatus.COMPLETED:
            raise RuntimeError(f"Check event history for {instance}")
        print(state.serialized_output, flush=True)
        input("Press Enter after capturing the event history. ")
    finally:
        runtime.shutdown()


if __name__ == "__main__":
    main()
