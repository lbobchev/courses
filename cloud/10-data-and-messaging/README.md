# Data and Messaging for Cloud Native Services: Outbox, Idempotency, and CloudEvents

> **Level:** Intermediate · **Time:** 5-6 hours · **Tested with:** Python 3.13 (standard library, `sqlite3`); CloudEvents 1.0 (spec 1.0.2 release); SQLite file database

## What you will build

You build the data layer of a small order service. When a customer places an order, the service saves the order and an "order placed" event in one database transaction. A **relay** then sends the stored events to a message channel. A **consumer** receives each event, even when the channel delivers it two times, and it counts the revenue exactly one time.

You also build a validator for the CloudEvents 1.0 envelope, and a retry loop with a dead-letter list.

The code uses the Python `sqlite3` module and a database file in a temporary folder. You need no broker and no network.

## What you will learn

- Explain why a stateless service needs a place for its state, and what a managed database gives you.
- Compare consistency models and read the CAP and PACELC statements.
- Tell events from commands, and choose between them.
- Describe the three delivery guarantees and why "exactly once" needs an idempotent consumer.
- Build a transactional outbox, an idempotent consumer, and a dead-letter queue.
- Describe sagas and the compensating transaction.
- Write a valid CloudEvents envelope and plan schema changes that stay compatible.

## Before you start

Prerequisites (skills):

- You can write SQL: `CREATE TABLE`, `INSERT`, `UPDATE`, and `SELECT`.
- You know what a database transaction is (commit and rollback).
- You can write Python functions and handle exceptions.

Setup:

1. Install Python 3.13 or newer and `make`.
2. Open a terminal in the `project` folder.
3. Run the tests.

```sh
cd project
make test
make clean
```

## 1. State in a stateless world

A cloud native service runs as many identical copies. The platform starts, stops, and moves the copies at any time. A copy must not keep data that you need later, because the data disappears with the copy.

The rule is: keep the process stateless and keep the state in a **backing service**. A backing service is a database, a cache, a queue, or an object store that the service reaches over the network. The Twelve-Factor App method says the same: treat backing services as attached resources.

What belongs where:

| Kind of data | Where it lives |
|---|---|
| Business records | A database that you can back up and restore |
| Files and large objects | An object store |
| Temporary speed-up data | A cache. You can lose it without harm. |
| Work that waits | A queue or a log |
| Session data | A shared store, or a signed token that the client holds |

A local disk of a copy is scratch space only.

## 2. Managed databases

A **managed database** is a database that a provider runs for you. The provider does the patching, the backups, and the failover. You still own the schema, the queries, the access rules, and the decisions on data.

What you must still decide:

- The recovery point objective (how much data you can lose) and the recovery time objective (how long you can be down). Test a restore. A backup that you never restored is a hope.
- Connection handling. Many copies of a service can open too many connections. Use a pool with a limit.
- Access. Use short-lived credentials and the least privilege. Do not share one admin user.
- Encryption in transit and at rest.
- Schema changes. A change must work while old and new versions of the service run together. Section 12 covers this.

The three big clouds each offer managed relational databases and managed key-value stores. The names differ. The ideas are the same, so this module does not list them.

## 3. Consistency models

When data lives on many machines, the copies can differ for a short time. A **consistency model** states what a reader may see.

Common models, from strong to weak:

- **Strong (linearizable) consistency.** A read returns the latest write. All clients see one order of changes.
- **Read-your-writes.** A client sees its own writes. Other clients can see old data for a while.
- **Eventual consistency.** If writes stop, all copies become equal after some time. During the time, a read can return old data.

Stronger models cost latency and availability. Weaker models are faster and tolerate failure, but the application must handle old data.

### CAP and PACELC in overview

The **CAP** statement says: when the network splits a system into parts (a partition), a system must choose between consistency and availability for operations. It cannot give both during the split.

**PACELC** extends CAP. It says: if there is a Partition, choose between Availability and Consistency; Else (no partition), choose between Latency and Consistency. The second part matters every day. Even with a healthy network, a system trades latency for consistency.

Use these statements as a vocabulary. They do not choose a database for you. This module did not check a primary source for CAP and PACELC. Read the original papers for the exact claims.

Practical advice:

1. Use a single relational database with transactions for the data that must be correct, for example money.
2. Use eventual consistency across service borders and accept the delay.
3. Make the user interface honest about a delay, for example "your order is being processed".

## 4. Events and commands

A **command** asks one receiver to do something: "Reserve stock for order 17". It has one intended receiver. It can fail, and the sender cares about the result.

An **event** states a fact that is in the past: "Order 17 was placed". The sender does not know who listens, and does not care. Many receivers can react.

| Property | Command | Event |
|---|---|---|
| Tense | Imperative | Past |
| Receivers | One | Zero or more |
| Sender expects an effect | Yes | No |
| Coupling | The sender knows the receiver | The receiver knows the event |

Name events with a past-tense verb: `order.placed`, not `order.place`. Put the facts that a receiver needs in the event. Do not put in so much data that the event becomes a copy of your database.

## 5. Delivery guarantees

A message channel promises one of three things:

- **At most once.** The channel sends a message zero or one time. A message can be lost. Duplicates never happen.
- **At least once.** The channel sends a message one or more times. A message is not lost. A duplicate can happen.
- **Exactly once.** Each message has its effect one time. A channel cannot promise this alone, over an unreliable network.

Most systems choose **at least once**. Duplicates come from retries: a consumer processes a message, crashes before it confirms, and the channel sends the message again.

The practical way to "exactly once" is at-least-once delivery plus an **idempotent consumer**. An operation is idempotent when two runs have the same result as one run. You will build such a consumer in this module.

## 6. The dual-write problem

A service often must change its database and send a message. This is a **dual write**. Look at the two orders:

1. Write to the database, then send the message. If the service crashes between the steps, the database has the change and nobody learns about it.
2. Send the message, then write to the database. If the write fails, the message announces a change that did not happen.

A distributed transaction (two-phase commit) across the database and the broker could solve it. It is often not available, and it couples the service to both systems.

## 7. The transactional outbox

The **transactional outbox** pattern solves the dual write. The microservices.io page describes it like this: the service stores each outgoing message in an outbox, in the same database transaction that changes the business data. A separate **message relay** reads the outbox and sends the messages to the broker. The message is sent if and only if the transaction commits.

In a relational database, the outbox is a table. This is the table of the project:

```sql
CREATE TABLE IF NOT EXISTS outbox (
    seq INTEGER PRIMARY KEY AUTOINCREMENT,
    event_id TEXT NOT NULL UNIQUE,
    payload TEXT NOT NULL,
    published INTEGER NOT NULL DEFAULT 0
);
```

The write side uses one transaction. In Python, the `with conn:` block commits on success and rolls back on an exception:

```python
def place_order(conn, order_id, amount_cents):
    event = build_event(order_id, amount_cents)
    with conn:
        conn.execute("INSERT INTO orders (id, amount_cents) VALUES (?, ?)", (order_id, amount_cents))
        conn.execute("INSERT INTO outbox (event_id, payload) VALUES (?, ?)",
                     (event["id"], json.dumps(event)))
    return event["id"]
```

The relay has two usual forms, from the same page:

- **Polling publisher.** The relay queries the outbox for unsent rows at an interval. This is what the project does.
- **Transaction log tailing.** The relay reads the transaction log of the database and publishes the changes. It adds less load, and it needs more tooling.

The `seq` column keeps the order. The relay sends in `seq` order. The relay marks a row as published **after** `publish` returns. If the relay crashes between the two steps, it sends the row again. So the outbox gives you at-least-once delivery. The page says the same: the consumers must be idempotent.

A service must also remove old published rows. Delete them after a retention time.

## 8. The idempotent consumer

An idempotent consumer remembers which messages it has handled. The common method is a table of processed IDs:

```python
def handle_event(conn, event):
    try:
        with conn:
            conn.execute("INSERT INTO processed (event_id) VALUES (?)", (event["id"],))
            conn.execute("UPDATE revenue SET total_cents = total_cents + ? WHERE id = 1",
                         (event["data"]["amount_cents"],))
    except sqlite3.IntegrityError:
        return False
    return True
```

Three points make this correct:

1. The insert of the ID and the business change are in **one transaction**. If the change fails, the ID is not saved, and a retry works.
2. The `PRIMARY KEY` on `event_id` rejects a second insert. The database enforces the rule, even when two copies of the consumer run at the same time.
3. The ID is the ID of the event that the producer made. The producer must not make a new ID for a retry.

Some operations are idempotent by nature, for example "set the status to shipped". Use that form when you can. A counter that adds a value needs the table of IDs.

## 9. Sagas

A business operation can span several services. Each service owns its database, so one ACID transaction cannot cover them. A **saga** is a sequence of local transactions. If a step fails, the saga runs **compensating transactions** that undo the earlier steps.

Two styles, from the microservices.io page:

- **Choreography.** Each service publishes events that trigger the next step in other services. No central controller exists.
- **Orchestration.** An orchestrator tells each participant which local transaction to run. It reads the replies and decides the next step.

The same page lists the drawbacks:

- There is no automatic rollback. You must write the compensation for each step.
- There is no isolation. Other transactions can see the middle state of a saga. You need countermeasures.
- The service must update its database and publish a message atomically. The outbox from section 7 solves this.
- A client that starts a saga with a synchronous request must learn the result in another way, for example by polling.

A compensation is a new business action, not a database rollback. "Refund the payment" compensates "charge the payment". Make each step and each compensation idempotent, because both can run again.

## 10. Dead-letter queues

Some messages fail every time. A message with a broken payload is a **poison message**. If the consumer retries it forever, it blocks the messages behind it.

A **dead-letter queue** (DLQ) is a place for messages that failed after a fixed number of tries. The consumer moves the message there and goes on. A person or a tool looks at the DLQ later.

Rules for retries and the DLQ:

1. Limit the number of attempts.
2. Wait longer between attempts (exponential backoff with random jitter).
3. Store the message, the number of attempts, and the last error. You need them to debug.
4. Alert when the DLQ is not empty.
5. Build a way to send a message from the DLQ back after you fix the cause.

The project keeps the DLQ as a list in memory. A real system uses a queue or a table.

## 11. CloudEvents 1.0

**CloudEvents** is a specification for a common description of event data. It is a graduated project in the Cloud Native Computing Foundation (CNCF). The latest core release on cloudevents.io is 1.0.2 (5 February 2022), and it stays compatible with 1.0. The `main` branch of the specification repository showed "1.0.3-wip" at the check date, so this is not a final release.

A CloudEvent has **context attributes** and the event **data**.

Required attributes:

| Attribute | Type | Rule |
|---|---|---|
| `id` | String | Non-empty. Unique for each `source`. |
| `source` | URI-reference | Non-empty. An absolute URI is recommended. |
| `specversion` | String | Non-empty. Producers use `1.0`. |
| `type` | String | Non-empty. Should start with a reverse-DNS prefix. |

Optional attributes:

| Attribute | Type | Rule |
|---|---|---|
| `datacontenttype` | String | A media type, if present. |
| `dataschema` | URI | Non-empty, if present. |
| `subject` | String | Non-empty, if present. |
| `time` | Timestamp | RFC 3339, if present. |

An example in the JSON format:

```json
{
  "specversion": "1.0",
  "id": "9b1deb4d-3b7d-4bad-9bdd-2b0d7b3dcb6d",
  "source": "/shop/orders",
  "type": "com.example.order.placed",
  "subject": "o-1",
  "time": "2026-12-16T10:00:00Z",
  "datacontenttype": "application/json",
  "data": {"order_id": "o-1", "amount_cents": 1250}
}
```

The same event can travel over HTTP, a message queue, or other protocols. The specification defines how each protocol carries the attributes. This module uses the JSON form only.

Use the same envelope for all your events. Then tools, filters, and logs work for every event in the same way. The validator in the project checks the attributes in the tables above. It is a simplified check. The full specification has more rules, for example for extension attributes and binary data.

## 12. Schema evolution and compatibility

Producers and consumers deploy at different times. An event schema must change without breaking the other side.

Two directions of compatibility:

- **Backward compatible.** New consumers can read old events.
- **Forward compatible.** Old consumers can read new events.

Safe changes, with a tolerant reader:

1. Add an optional field. Old consumers ignore it.
2. Never change the type or the meaning of a field.
3. Never remove a field that a consumer may use. Mark it as deprecated first, then remove it after all consumers moved.
4. A consumer ignores fields that it does not know.
5. For a breaking change, publish a new event type or a new version in `type` (for example `com.example.order.placed.v2`), or in `dataschema`. Publish both for a time.

Use the `dataschema` attribute to point to the schema of `data`. Keep schemas in version control. Run a compatibility check in the pipeline.

The same rules apply to database schemas. Use the **expand and contract** method: first add the new column (expand), move the code, and last remove the old column (contract). Each step works with the version before and the version after.

## Coming from another language

- **Java:** the outbox is like a `@Transactional` method that writes two tables. The relay is a scheduled job.
- **Python:** `with conn:` is a transaction scope for `sqlite3`. It does not close the connection.
- **JavaScript:** a retry loop with a dead-letter list is the same as a `for` loop with `try` and `catch`.
- **C#:** the idempotent consumer is the same as a unique constraint plus catching the duplicate key error.

## Project tasks

Open `project/messaging.py`. The schema, `connect`, and `build_event` are given. Run `make test` after each task.

1. **`place_order`.** Insert the order and the outbox row in one transaction. A duplicate order ID must leave no outbox row.
2. **`relay`.** Publish the unsent rows in `seq` order. Mark each row after `publish` returns. Let an error from `publish` pass up. Return the number sent.
3. **`handle_event`.** Insert the event ID and update the revenue in one transaction. Return `False` for a duplicate.
4. **`validate_cloudevent`.** Return one message for each problem. The tests show the text.
5. **`deliver_with_dlq`.** Retry up to `max_attempts`. Append a dead letter record after the last failure.

## Run the tests

```sh
cd solution
make test
```

The expected last line for `solution` is `18 passed, 0 failed`. The starter in `project` prints `0 passed, 18 failed` before you start.

## Common mistakes

- **Publish inside the business transaction.** The transaction can roll back after the send. Write to the outbox instead.
- **Mark the row before the send.** A crash then loses the message. Mark after the send.
- **Check the processed table, then do the work, then insert the ID.** Two copies can pass the check together. Use the unique key inside the transaction.
- **Make a new event ID for each retry.** The consumer can then not detect a duplicate.
- **Retry a poison message forever.** Limit the attempts and use a DLQ.
- **Remove a field from an event.** An old consumer can fail. Deprecate first.

## Going further

1. Run two relay loops at the same time. Find the duplicates that appear and show that the consumer handles them.
2. Add a `retention` function that deletes published outbox rows older than a given time.
3. Write an orchestrated saga for "place order, reserve stock, charge payment" with a compensation for each step.
4. Replace the polling relay with a real broker. This step needs a broker such as a container image and is NOT RUN here.
5. Add a check for CloudEvents extension attribute names (lowercase letters and digits only). Read the specification first.

## Verification status

- `make test` in `solution`: `18 passed, 0 failed` (Python 3.13.5, SQLite from the Python build).
- `make test` in `project`: `0 passed, 18 failed`; the exit code is not 0.
- The test folders of `project` and `solution` are identical.
- NOT RUN: needs a message broker. The relay publishes to a Python function.
- NOT RUN: needs a managed database. The tests use a SQLite file.
- Python 3.15: NOT RUN here. The code uses only the standard library.

## Sources

- https://github.com/cloudevents/spec/blob/main/cloudevents/spec.md — required attributes `id`, `source`, `specversion`, `type`; optional attributes `datacontenttype`, `dataschema`, `subject`, `time`; the page showed version 1.0.3-wip (checked 2026-12-16).
- https://cloudevents.io/ — the latest core release is v1.0.2 (5 February 2022); CloudEvents graduated in the CNCF on 25 January 2024 (checked 2026-12-16).
- https://microservices.io/patterns/data/transactional-outbox.html — the dual-write problem, the outbox table, the polling publisher, log tailing, and duplicates (checked 2026-12-16).
- https://microservices.io/patterns/data/saga.html — choreography, orchestration, compensating transactions, and the drawbacks (checked 2026-12-16).
- CAP, PACELC, the Twelve-Factor App text on backing services, the compatibility rules, and expand and contract: not confirmed on an official page in this check. The text states them as general practice.

Content without a source is the author's own design.
