"""Advent of Workflow 10: let Dapr allocate the assembly slots."""

from datetime import timedelta
import time

from dapr.clients import DaprClient
from dapr.ext.workflow import (
    DaprWorkflowClient, RetryPolicy, WorkflowRuntime, WorkflowStatus, when_all,
)

BATCH = {
    "batchId": "BATCH-19",
    "crates": [
        {"crateId": "C1", "toys": ["TRAIN", "DOLL", "KITE", "ROBOT"]},
        {"crateId": "C2", "toys": ["DRUM", "BLOCKS", "PUZZLE", "DOLL"]},
        {"crateId": "C3", "toys": ["ROBOT", "TRAIN", "BLOCKS", "KITE"]},
    ],
}
GRAMS = {
    "TRAIN": 1200, "DOLL": 450, "KITE": 300, "ROBOT": 2100,
    "DRUM": 950, "BLOCKS": 600, "PUZZLE": 350,
}


def assemble(ctx, request):
    start = time.monotonic_ns()
    toy = request["toy"]
    key = f"{request['child']}-{toy}"
    with DaprClient() as store:
        previous = store.get_state("statestore", key).data
        attempt = int(previous or 0) + 1
        store.save_state("statestore", key, str(attempt))

    # Simulate work so overlapping executions are observable.
    time.sleep(0.25)
    print(f"assembly {key} {attempt} {start} {time.monotonic_ns()}", flush=True)
    if toy == "ROBOT" and attempt == 1:
        raise RuntimeError("Robot needs recalibration")
    return {"toy": toy, "weightGrams": GRAMS[toy]}


def pack_crate(ctx, crate):
    policy = RetryPolicy(
        first_retry_interval=timedelta(seconds=1), max_number_of_attempts=2
    )
    tasks = [
        ctx.call_activity(
            assemble, input={"child": ctx.instance_id, "toy": toy}, retry_policy=policy
        )
        for toy in crate["toys"]
    ]
    items = (yield when_all(tasks)) if tasks else []
    return {
        "crateId": crate["crateId"],
        "itemCount": len(items),
        "weightGrams": sum(item["weightGrams"] for item in items),
    }


def pack_batch(ctx, batch):
    tasks = [ctx.call_child_workflow(pack_crate, input=c) for c in batch["crates"]]
    crates = (yield when_all(tasks)) if tasks else []
    return {
        "batchId": batch["batchId"],
        "crates": crates,
        "totalItems": sum(c["itemCount"] for c in crates),
        "totalWeightGrams": sum(c["weightGrams"] for c in crates),
    }


def main():
    runtime = WorkflowRuntime()
    runtime.register_workflow(pack_batch)
    runtime.register_workflow(pack_crate)
    runtime.register_activity(assemble)
    runtime.start()
    try:
        client = DaprWorkflowClient()
        instance = client.schedule_new_workflow(pack_batch, input=BATCH)
        print("Batch", instance, flush=True)
        state = client.wait_for_workflow_completion(instance, timeout_in_seconds=90)
        if not state or state.runtime_status != WorkflowStatus.COMPLETED:
            raise RuntimeError(instance)
        print(state.serialized_output, flush=True)
        input("Press Enter after inspecting the histories. ")
    finally:
        runtime.shutdown()


if __name__ == "__main__":
    main()
