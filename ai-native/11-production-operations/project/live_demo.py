import sys
import time

import anthropic

from batch_builder import build_batch, join_results, retry_ids
from cache_request import build_cached_request
from ledger import PRICE_TABLE, UsageLedger
from spans import build_span

SYSTEM = "You classify support tickets as billing, bug, or other. Answer with one word."


def main() -> None:
    client = anthropic.Anthropic()
    ledger = UsageLedger(PRICE_TABLE)
    request = build_cached_request(
        SYSTEM, [], [], "My invoice shows two charges.", time.strftime("%Y-%m-%d"), effort="low"
    )
    start = time.time_ns()
    response = client.messages.create(**request)
    span = build_span(request, response, start, time.time_ns())
    ledger.record("single", request["model"], response.usage)
    print(span["attributes"])

    tickets = [("t-1", "The app crashes on start."), ("t-2", "Please cancel my plan.")]
    requests = build_batch(tickets, model="claude-opus-5-5", system=SYSTEM)
    batch = client.messages.batches.create(requests=requests)
    while client.messages.batches.retrieve(batch.id).processing_status != "ended":
        time.sleep(30)
    outcomes = join_results([t[0] for t in tickets], client.messages.batches.results(batch.id))
    print(outcomes, retry_ids(outcomes))
    print(f"total: {ledger.total_usd():.4f} USD")


if __name__ == "__main__":
    sys.exit(main())
