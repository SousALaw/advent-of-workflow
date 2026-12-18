"""Advent of Workflow, challenge 1. Run under a local Dapr sidecar."""

import json
import re

from dapr.ext.workflow import DaprWorkflowClient, WorkflowRuntime, WorkflowStatus

CATALOGUE = (("bicycle", "BIK"), ("chemistry set", "CHM"), ("kite", "KIT"), ("puppy", "PUP"))
SCORES = {"Ada": 92, "Bo": 50, "Cy": 31}
LETTER = {
    "letterId": "L-0042",
    "child": "Ada",
    "text": "Dear Santa, I would like a Bicycle, a Chemistry Set and a puppy. Love, Ada",
}


def extract_wishes(ctx, letter):
    text = letter["text"].casefold()
    codes = [code for keyword, code in CATALOGUE if keyword in text]
    return {"letterId": letter["letterId"], "child": letter["child"], "wishes": codes}


def check_nice_list(ctx, request):
    return {**request, "niceScore": SCORES[request["child"]]}


def assign_gift(ctx, scored):
    digits = re.sub(r"\D", "", scored["letterId"])
    if scored["niceScore"] >= 70:
        if not scored["wishes"]:
            raise ValueError("The letter contains no catalogue item")
        gift = f"GIFT-{scored['wishes'][0]}-{digits}"
    else:
        gift = f"COAL-{digits}"
    return {**scored, "giftCode": gift}


def letter_tube(ctx, letter):
    request = yield ctx.call_activity(extract_wishes, input=letter)
    scored = yield ctx.call_activity(check_nice_list, input=request)
    return (yield ctx.call_activity(assign_gift, input=scored))


def main():
    runtime = WorkflowRuntime()
    runtime.register_workflow(letter_tube)
    for step in (extract_wishes, check_nice_list, assign_gift):
        runtime.register_activity(step)
    runtime.start()
    try:
        client = DaprWorkflowClient()
        instance = client.schedule_new_workflow(letter_tube, input=LETTER)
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
