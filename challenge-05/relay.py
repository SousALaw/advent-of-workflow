"""The District Relay, Advent of Workflow challenge 5."""

from dapr.ext.workflow import DaprWorkflowClient, WorkflowRuntime, WorkflowStatus, when_all

PLAN = {
    "planId": "PLAN-24",
    "districts": [
        {"district": "north-ridge", "households": 120},
        {"district": "glacier-bay", "households": 75},
        {"district": "aurora-flats", "households": 210},
    ],
}
CAPACITY = 50


def load_roster(ctx, district):
    return district["households"]


def allocate_capacity(ctx, households):
    return (households + CAPACITY - 1) // CAPACITY


def seal_manifest(ctx, district_name):
    return f"MAN-{district_name}"


def plan_district(ctx, district):
    households = yield ctx.call_activity(load_roster, input=district)
    loads = yield ctx.call_activity(allocate_capacity, input=households)
    manifest = yield ctx.call_activity(seal_manifest, input=district["district"])
    return {
        "district": district["district"],
        "households": households,
        "sleighLoads": loads,
        "manifestId": manifest,
    }


def district_relay(ctx, plan):
    tasks = [
        ctx.call_child_workflow(
            plan_district, input=district, instance_id=f"{ctx.instance_id}-{index}"
        )
        for index, district in enumerate(plan["districts"])
    ]
    districts = (yield when_all(tasks)) if tasks else []
    return {
        "planId": plan["planId"],
        "districts": districts,
        "totalHouseholds": sum(row["households"] for row in districts),
        "totalSleighLoads": sum(row["sleighLoads"] for row in districts),
    }


def main():
    runtime = WorkflowRuntime()
    runtime.register_workflow(district_relay)
    runtime.register_workflow(plan_district)
    for activity in (load_roster, allocate_capacity, seal_manifest):
        runtime.register_activity(activity)
    runtime.start()
    try:
        client = DaprWorkflowClient()
        instance = client.schedule_new_workflow(district_relay, input=PLAN)
        print("Parent instance", instance, flush=True)
        state = client.wait_for_workflow_completion(instance, timeout_in_seconds=90)
        if not state or state.runtime_status != WorkflowStatus.COMPLETED:
            raise RuntimeError(f"Check history for {instance}")
        print(state.serialized_output, flush=True)
        input("Press Enter after checking the parent history. ")
    finally:
        runtime.shutdown()


if __name__ == "__main__":
    main()
