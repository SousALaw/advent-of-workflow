"""Challenge 11. Run one worker for each app ID."""
from datetime import timedelta
import json
import os
from urllib.request import urlopen

from dapr.clients import DaprClient
from dapr.ext.workflow import RetryPolicy, WorkflowRuntime, when_all, when_any

SHOP = "southern-workshop"


def paint(ctx, job):
    key = f"{job['instance']}-{job['toy']}"
    with DaprClient() as store:
        count = int(store.get_state("statestore", key).data or 0) + 1
        store.save_state("statestore", key, str(count))
    if job["toy"] == "KITE" and count == 1:
        raise RuntimeError("Kite needs a second coat")
    return {
        "toy": job["toy"], "colour": job["colour"],
        "paintedBy": app_id, "attempts": count,
    }


def quality_check(ctx, order):
    return {
        "passed": all(t["colour"] == order["colour"] for t in order["toys"]),
        "checkedBy": app_id,
    }


def shipment(ctx, order):
    policy = RetryPolicy(
        first_retry_interval=timedelta(seconds=1), max_number_of_attempts=2
    )
    tasks = [
        ctx.call_activity(
            "paint", app_id=SHOP, retry_policy=policy,
            input={"instance": ctx.instance_id, "toy": toy, "colour": order["colour"]},
        )
        for toy in order["toys"]
    ]
    toys = yield when_all(tasks)
    ctx.set_custom_status("waiting for carrier")
    event = ctx.wait_for_external_event("shipment-confirmed")
    timer = ctx.create_timer(timedelta(minutes=10))
    first = yield when_any([event, timer])
    carrier = event.get_result()["carrier"] if first == event else "unconfirmed"
    ctx.set_custom_status("inspecting")
    check = yield ctx.call_activity(
        "quality-check", app_id=SHOP, input={"toys": toys, "colour": order["colour"]}
    )
    ctx.set_custom_status("finished")
    return {
        "shipmentId": order["shipmentId"], "toys": toys,
        "paintAttempts": sum(t["attempts"] for t in toys),
        "carrier": carrier, "qualityCheck": check,
    }


if __name__ == "__main__":
    port = int(os.environ["DAPR_HTTP_PORT"])
    with urlopen(f"http://127.0.0.1:{port}/v1.0/metadata", timeout=5) as response:
        app_id = json.load(response)["id"]
    runtime = WorkflowRuntime()
    if app_id == "station":
        runtime.register_workflow(shipment)
    elif app_id == SHOP:
        runtime.register_activity(paint)
        runtime.register_activity(quality_check, name="quality-check")
    else:
        raise ValueError(app_id)
    runtime.start()
    try:
        input(f"{app_id} ready. Press Enter to stop. ")
    finally:
        runtime.shutdown()
