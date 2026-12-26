# Power Rationing on Deck Four

Use Python 3.12 with `pip install "dapr[workflow]==1.19.1"`, Dapr 1.19.3, placement and scheduler. Start the sidecar from this directory:

```sh
dapr run --app-id deck --config ./config.yaml --resources-path ./components --dapr-http-port 3500 --dapr-grpc-port 50001
```

In another terminal run `python batch.py`. Keep the worker running while inspecting the batch ID in Dapr Dev Dashboard. Use a fresh run for new instance IDs.

The parent schedules all crates together. Each child schedules all its toys before yielding. Dapr limits the registered activity name `assemble` across crates. The short delay inside the activity makes overlap visible in the printed start and end times. To measure it, sort the intervals' endpoints, add one at a start and subtract one at an end, processing ends first for ties.

For [this batch](batch.png), the peak was three over 14 attempts for 12 toys. The state keys use child IDs so each ROBOT failed once independently. The [recorded outputs and selected event fields](runs.json) show retries in C1 and C3. In input order the weights were 4,050 + 2,350 + 4,200 = 10,600 grams.
