"""Route planner upgrade. Run v1, then v2 with the same Dapr sidecar."""

import argparse
from datetime import timedelta
from pathlib import Path
import time

from dapr.clients import DaprClient
from dapr.ext.workflow import DaprWorkflowClient, RetryPolicy, WorkflowRuntime, WorkflowStatus


ROUTE = {"routeId": "R-9", "regions": ["north", "east"]}
LEGS = {"north": 4, "east": 3, "south": 5, "west": 2}


def plan_region(ctx, region):
    return {"region": region, "legs": LEGS[region]}


def itinerary(route, version, regions):
    return {
        "routeId": route["routeId"],
        "version": version,
        "regions": regions,
        "totalLegs": sum(r["legs"] for r in regions),
    }


def planner_v1(ctx, route):
    ctx.set_custom_status("waiting")
    yield ctx.wait_for_external_event("dispatch")
    ctx.set_custom_status("dispatched")
    regions = []
    for region in route["regions"]:
        result = yield ctx.call_activity(plan_region, input=region)
        regions.append(result)
    return itinerary(route, "v1", regions)


def region_workflow(ctx, region):
    return (yield ctx.call_activity(plan_region, input=region))


def check_airspace(ctx, instance_id):
    with DaprClient() as client:
        previous = client.get_state("statestore", instance_id).data
        attempt = int(previous or 0) + 1
        client.save_state("statestore", instance_id, str(attempt))
    if attempt == 1:
        raise RuntimeError("Airspace not clear yet")
    return "clear"


def planner_v2(ctx, route):
    ctx.set_custom_status("waiting")
    yield ctx.wait_for_external_event("dispatch")
    ctx.set_custom_status("dispatched")
    regions = []
    for region in route["regions"]:
        result = yield ctx.call_child_workflow(region_workflow, input=region)
        regions.append(result)
    clearance = yield ctx.call_activity(
        check_airspace,
        input=ctx.instance_id,
        retry_policy=RetryPolicy(
            first_retry_interval=timedelta(seconds=1), max_number_of_attempts=2
        ),
    )
    return {**itinerary(route, "v2", regions), "airspace": clearance}


def wait_for_dispatch(client, instance):
    for _ in range(100):
        state = client.get_workflow_state(instance)
        if state and state.runtime_status == WorkflowStatus.RUNNING:
            if state.serialized_custom_status == "waiting":
                print(instance, state.name, "waiting")
                return
        time.sleep(0.2)
    raise TimeoutError(instance)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("release", choices=["v1", "v2"])
    parser.add_argument("handoff", type=Path, help="File holding the waiting v1 ID")
    args = parser.parse_args()

    runtime = WorkflowRuntime()
    runtime.register_activity(plan_region)
    runtime.register_workflow(planner_v1)
    if args.release == "v2":
        runtime.register_workflow(planner_v2)
        runtime.register_workflow(region_workflow)
        runtime.register_activity(check_airspace)
    runtime.start()
    try:
        client = DaprWorkflowClient()
        if args.release == "v1":
            old = client.schedule_new_workflow(planner_v1, input=ROUTE)
            wait_for_dispatch(client, old)
            args.handoff.write_text(old, encoding="ascii")
            return

        old = args.handoff.read_text(encoding="ascii")
        wait_for_dispatch(client, old)
        new = client.schedule_new_workflow(planner_v2, input=ROUTE)
        wait_for_dispatch(client, new)
        for instance in (old, new):
            client.raise_workflow_event(instance, "dispatch", data={})
        for instance in (old, new):
            state = client.wait_for_workflow_completion(instance, timeout_in_seconds=60)
            if not state or state.runtime_status != WorkflowStatus.COMPLETED:
                raise RuntimeError(instance)
            print(instance, state.serialized_output)
        input("Press Enter after capturing both histories. ")
    finally:
        runtime.shutdown()


if __name__ == "__main__":
    main()
