"""Sleigh Bay Rollback, Advent of Workflow 2026, challenge 7."""

from datetime import timedelta

from dapr.ext.workflow import (
    DaprWorkflowClient, RetryPolicy, TaskFailedError, WorkflowRuntime, WorkflowStatus,
)

BOOKING = {
    "bookingId": "BK-12",
    "toy": "TRAIN",
    "quantity": 40,
    "wrappingLine": "WL-2",
    "sleighBay": "BAY-4",
    "pilot": "Rudolph",
    "pilotAvailable": False,
}


def reserve_stock(ctx, order):
    return {"toy": order["toy"], "quantity": order["quantity"]}


def reserve_wrapping_line(ctx, order):
    return {"wrappingLine": order["wrappingLine"]}


def reserve_sleigh_bay(ctx, order):
    return {"sleighBay": order["sleighBay"]}


def assign_pilot(ctx, order):
    if not order["pilotAvailable"]:
        raise RuntimeError("pilot unavailable")
    return {"pilot": order["pilot"]}


def release_stock(ctx, receipt):
    return {"returned": receipt["quantity"], "toy": receipt["toy"]}


def release_wrapping_line(ctx, receipt):
    return {"released": receipt["wrappingLine"]}


def release_sleigh_bay(ctx, receipt):
    return {"released": receipt["sleighBay"]}


STEPS = (
    (reserve_stock, release_stock),
    (reserve_wrapping_line, release_wrapping_line),
    (reserve_sleigh_bay, release_sleigh_bay),
    (assign_pilot, None),
)


def book_sleigh(ctx, order):
    policy = RetryPolicy(max_number_of_attempts=3, first_retry_interval=timedelta(seconds=1))
    completed = []
    undo = []
    released = []
    failed = None
    for reserve, release in STEPS:
        try:
            receipt = yield ctx.call_activity(reserve, input=order, retry_policy=policy)
        except TaskFailedError:
            # Dapr delivers this failure only after the reservation policy gives up.
            failed = reserve.__name__
            for cancel, saved in reversed(undo):
                yield ctx.call_activity(cancel, input=saved)
                released.append(cancel.__name__)
            break
        completed.append(reserve.__name__)
        if release is not None:
            undo.append((release, receipt))
    return {
        "bookingId": order["bookingId"],
        "status": "compensated" if failed else "booked",
        "failedStep": failed,
        "completedSteps": completed,
        "compensations": released,
        "compensationsRun": len(released),
    }


def main():
    runtime = WorkflowRuntime()
    runtime.register_workflow(book_sleigh)
    for reserve, release in STEPS:
        runtime.register_activity(reserve)
        if release is not None:
            runtime.register_activity(release)
    runtime.start()
    try:
        client = DaprWorkflowClient()
        instance = client.schedule_new_workflow(book_sleigh, input=BOOKING)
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
