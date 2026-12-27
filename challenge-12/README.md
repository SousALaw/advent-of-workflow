# Christmas Eve Launch

I used Python 3.12 with `dapr[workflow]==1.19.1` and Dapr 1.19.3. Start placement and scheduler, then launch the two apps from **this same directory** in separate terminals so both SQLite components use the same database. Use the same namespace for both.

```sh
dapr run --app-id hangar --dapr-http-port 3510 --dapr-grpc-port 50011 --resources-path components -- python worker.py
dapr run --app-id station --dapr-http-port 3500 --dapr-grpc-port 50001 --resources-path components -- python worker.py
```

The worker reads its app ID from its local sidecar at startup to select which functions to register. All remote work is scheduled with the workflow SDK. Once [both apps](apps.png) are healthy, run the following commands from another terminal targeting station on gRPC port 50001. Replace ID with the value printed by start.

```sh
python control.py start
python control.py status ID
python control.py pause ID
python control.py status ID
python control.py resume ID
python control.py status ID
python control.py go ID
python control.py status ID
```

Wait for “awaiting decision” before pausing. Check for SUSPENDED and then RUNNING before sending go. The hangar calculates the fuel using the sum of the rounded loads, not the combined household count.

[Event history](history.png) · [Status output and selected SDK history fields](run.json)
