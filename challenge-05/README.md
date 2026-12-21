# The District Relay

[Challenge 5](https://github.com/diagrid-labs/advent-of-workflow/issues/12) assigns a child workflow to each district. Each child loads the roster, rounds up the number of sleigh loads for that district and seals its manifest. The parent awaits the children together and sums their results in input order.

## Run locally

Use Python 3.12 and Dapr with Placement, Scheduler and an actor state store. This run used Dapr OSS 1.19.3.

    python -m pip install -r requirements.txt
    python -m unittest -v
    dapr run --app-id relay -- python relay.py

Open the printed parent instance under Workflows in the Dapr Dev Dashboard before pressing Enter. The children have the same ID prefix and a zero-based district index.

## Check the result

The [parent history](event-history.png) for `2cd1813f51494f9f93877a7730dea12e` shows three children starting and completing. The [SDK histories](history.json) include all four instances. Each child schedules its three activities in order.

The [plan](output.json) covers 405 households. Rounding separately gives 3 + 2 + 5 = 10 loads. Pooling the households before rounding would give only 9. The reverse-completion test uses synthetic child results to check that the parent takes its totals from the returned plans.
