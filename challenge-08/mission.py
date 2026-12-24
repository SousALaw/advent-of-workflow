"""A loopback-only launch console for Advent of Workflow challenge 8."""

import json
import re
from datetime import timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from uuid import uuid4

from dapr.ext.workflow import DaprWorkflowClient, WorkflowRuntime, WorkflowStatus

PLAN = {
    "missionId": "XMAS-26",
    "stages": ["fuel", "align-gyros", "warm-engines"],
    "holdSeconds": 30,
}


def stage(ctx, name):
    return {"stage": name, "status": "complete"}


def launch(ctx, plan):
    completed = []
    for i, name in enumerate(plan["stages"]):
        if i:
            ctx.set_custom_status("holding")
            yield ctx.create_timer(timedelta(seconds=plan["holdSeconds"]))
        ctx.set_custom_status(name)
        result = yield ctx.call_child_workflow(stage, input=name)
        completed.append(result)
    ctx.set_custom_status("awaiting decision")
    event = yield ctx.wait_for_external_event("go-no-go")
    if event["decision"] == "go":
        ignition = yield ctx.call_child_workflow(stage, input="ignite")
        completed.append(ignition)
        outcome = "launched"
    else:
        outcome = "scrubbed"
    ctx.set_custom_status(outcome)
    return {
        "missionId": plan["missionId"],
        "status": outcome,
        "stagesCompleted": len(completed),
        "stages": completed,
    }


def history(client, key):
    return [
        {"id": e.event_id, "type": e.event_type.value, "name": e.name,
         "scheduledId": e.task_scheduled_id, "utc": e.timestamp.isoformat(),
         "rerunnable": e.is_rerunnable}
        for e in client.get_workflow_history(key)
    ]


def accepted(key):
    return 202, {"instance": key, "statusUrl": f"/launches/{key}"}


def handle(client, method, path, data):
    if method == "POST" and path == "/launches":
        key = client.schedule_new_workflow(launch, input=PLAN, instance_id="mc-" + uuid4().hex)
        return accepted(key)

    match = re.fullmatch(r"/launches/(mc-[0-9a-f]{32})(?:/([a-z-]+))?", path)
    if not match:
        return 404, {"error": "unknown route"}
    key, action = match.groups()
    state = client.get_workflow_state(key)
    if state is None:
        return 404, {"error": "unknown instance"}
    status = state.runtime_status
    if method == "GET":
        if action == "history":
            return 200, {"instance": key, "events": history(client, key)}
        if not action:
            return 200, {
                "instance": key, "status": status.name,
                "progress": state.serialized_custom_status,
                "output": json.loads(state.serialized_output or "null"),
            }
    elif method == "DELETE" and not action:
        if status not in (WorkflowStatus.COMPLETED, WorkflowStatus.TERMINATED):
            return 409, {"error": "finish or terminate before purging"}
        client.purge_workflow(key)
        return 200, {"purged": key}
    elif method == "POST":
        if action == "rerun":
            if status != WorkflowStatus.COMPLETED:
                return 409, {"error": "launch has not completed"}
            point = data.get("eventId")
            if type(point) is not int or not any(
                e.event_id == point and e.is_rerunnable
                for e in client.get_workflow_history(key)
            ):
                return 404, {"error": "not a rerun point"}
            return accepted(client.rerun_workflow_from_event(
                key, point, new_instance_id="mc-" + uuid4().hex
            ))
        if action == "go-no-go":
            if data.get("decision") not in ("go", "no-go"):
                return 400, {"error": "expected go or no-go"}
            client.raise_workflow_event(key, action, data=data)
        elif action == "pause":
            client.pause_workflow(key)
        elif action == "resume":
            client.resume_workflow(key)
        elif action == "terminate":
            client.terminate_workflow(key)
        else:
            return 404, {"error": "unknown action"}
        return 202, {"accepted": action}
    return 405, {"error": "unsupported method"}


class Console(BaseHTTPRequestHandler):
    def dispatch(self):
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 <= length <= 4096:
                raise ValueError
            data = json.loads(self.rfile.read(length) or b"{}")
            if not isinstance(data, dict):
                raise ValueError
        except ValueError:
            self.send_error(400)
            return
        code, result = handle(self.server.client, self.command, self.path, data)
        body = json.dumps(result).encode()
        self.send_response(code)
        if "statusUrl" in result:
            self.send_header("Location", result["statusUrl"])
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    do_GET = do_POST = do_DELETE = dispatch


if __name__ == "__main__":
    runtime = WorkflowRuntime()
    runtime.register_workflow(stage)
    runtime.register_workflow(launch)
    runtime.start()
    try:
        with ThreadingHTTPServer(("127.0.0.1", 8198), Console) as server:
            server.client = DaprWorkflowClient()
            server.serve_forever()
    finally:
        runtime.shutdown()
