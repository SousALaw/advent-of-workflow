"""Vacuum Tube Failure, Advent of Workflow challenge 6."""

from datetime import timedelta

from dapr.clients import DaprClient
from dapr.ext.workflow import (
    DaprWorkflowClient, RetryPolicy, TaskFailedError, WorkflowRuntime, WorkflowStatus, when_all,
)
from dapr.ext.workflow._durabletask.task import NonRetryableError

BANK = {
    "bankId": "B-3",
    "tubes": [
        {"tubeId": "T1", "failFirst": 2},
        {"tubeId": "T2", "failFirst": 0},
        {"tubeId": "T3", "failFirst": 1},
        {"tubeId": "T4", "failFirst": 0},
        {"tubeId": "T5", "failFirst": 2},
        {"tubeId": "T6", "failFirst": 0},
    ],
    "supplier": "closed",
}


def test_tube(ctx, tube):
    key = f"{tube['instance']}-{tube['tubeId']}"
    with DaprClient() as client:
        previous = client.get_state("statestore", key).data
        attempts = int(previous or 0) + 1
        client.save_state("statestore", key, str(attempts))
    if attempts <= tube["failFirst"]:
        raise RuntimeError(f"{tube['tubeId']} flickered")
    return {"tubeId": tube["tubeId"], "attempts": attempts}


def order_replacement(ctx, order):
    if order["supplier"] == "closed":
        raise NonRetryableError("supplier closed")
    return {"status": "ordered", "tubes": order["tubes"]}


def tube_bank(ctx, bank):
    policy = RetryPolicy(
        max_number_of_attempts=3,
        first_retry_interval=timedelta(seconds=1),
        backoff_coefficient=2,
        max_retry_interval=timedelta(seconds=2),
    )
    tasks = [
        ctx.call_activity(test_tube, input={**tube, "instance": ctx.instance_id}, retry_policy=policy)
        for tube in bank["tubes"]
    ]
    results = (yield when_all(tasks)) if tasks else []
    worn = [row["tubeId"] for row in results if row["attempts"] > 1]
    order = {"supplier": bank["supplier"], "tubes": worn}
    try:
        replacement = yield ctx.call_activity(order_replacement, input=order)
    except TaskFailedError as exc:
        if exc.details.message != "supplier closed":
            raise
        replacement = {"status": "failed", "reason": exc.details.message}
    return {
        "bankId": bank["bankId"],
        "tubes": results,
        "totalAttempts": sum(row["attempts"] for row in results),
        "worn": worn,
        "wornCount": len(worn),
        "replacement": replacement,
    }


def main():
    runtime = WorkflowRuntime()
    runtime.register_workflow(tube_bank)
    runtime.register_activity(test_tube)
    runtime.register_activity(order_replacement)
    runtime.start()
    try:
        client = DaprWorkflowClient()
        instance = client.schedule_new_workflow(tube_bank, input=BANK)
        print("Workflow instance", instance, flush=True)
        state = client.wait_for_workflow_completion(instance, timeout_in_seconds=90)
        if not state or state.runtime_status != WorkflowStatus.COMPLETED:
            raise RuntimeError(f"Check history for {instance}")
        print(state.serialized_output, flush=True)
        input("Press Enter after capturing the event history. ")
    finally:
        runtime.shutdown()


if __name__ == "__main__":
    main()
