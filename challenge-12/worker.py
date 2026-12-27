"""Challenge 12. Start one worker for each app ID."""
from datetime import timedelta
import json
import os
from urllib.request import urlopen

from dapr.ext.workflow import RetryPolicy, WorkflowRuntime, when_all


def fuel_sleigh(ctx, loads):
    return {"fuelKg": 90 * loads, "fueledBy": app_id}


def manifest(ctx, district):
    return {
        "district": district["district"],
        "sleighLoads": (district["households"] + 49) // 50,
        "manifestId": "MAN-" + district["district"],
    }


def plan_district(ctx, district):
    return (yield ctx.call_activity(manifest, input=district))


def launch(ctx, order):
    children = [
        ctx.call_child_workflow(plan_district, input=d) for d in order["districts"]
    ]
    districts = yield when_all(children)
    loads = sum(d["sleighLoads"] for d in districts)
    fuel = yield ctx.call_activity(
        "fuel-sleigh", app_id="hangar", input=loads,
        retry_policy=RetryPolicy(
            max_number_of_attempts=3, first_retry_interval=timedelta(seconds=1)
        ),
    )
    ctx.set_custom_status("awaiting decision")
    event = yield ctx.wait_for_external_event("go-no-go")
    status = "launched" if event["decision"] == "go" else "scrubbed"
    ctx.set_custom_status(status)
    return {
        "launchId": order["launchId"], "districts": districts,
        "totalSleighLoads": loads, **fuel, "status": status,
    }


if __name__ == "__main__":
    port = int(os.environ["DAPR_HTTP_PORT"])
    with urlopen(f"http://127.0.0.1:{port}/v1.0/metadata", timeout=5) as response:
        app_id = json.load(response)["id"]
    runtime = WorkflowRuntime()
    if app_id == "station":
        runtime.register_activity(manifest)
        runtime.register_workflow(plan_district)
        runtime.register_workflow(launch)
    elif app_id == "hangar":
        runtime.register_activity(fuel_sleigh, name="fuel-sleigh")
    else:
        raise ValueError(app_id)
    runtime.start()
    try:
        input(f"{app_id} ready. Press Enter to stop. ")
    finally:
        runtime.shutdown()
