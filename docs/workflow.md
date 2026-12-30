# How an enquiry moves through LeadFlow

```mermaid
flowchart TD
    web["Website form"] --> validate["Validate and normalise"]
    dm["Instagram message"] --> validate
    validate --> seen{"Event already saved?"}
    seen -->|Yes| replay["Return current record"]
    seen -->|No| resolve["Match identity in SQLite"]
    resolve --> policy{"Safety check"}
    policy -->|Opt-out| stop["Suppress future contact"]
    policy -->|Sensitive or conflicting| desk["Hand to sales desk"]
    policy -->|Slot reply| confirm["Record simulated selection"]
    policy -->|New evidence| agent["Extract candidates and run Qwen"]
    agent --> check{"Valid grounded JSON?"}
    check -->|Retry exhausted| errors["Log error and escalate"]
    errors --> desk
    check -->|Yes| score["Merge facts and score"]
    score --> route{"Route by policy"}
    route -->|Hot| book["Offer demo meeting options"]
    route -->|Warm| ask["Ask up to two questions"]
    route -->|Cold| park["Park enquiry"]
    route -->|Low confidence| desk
    book --> outbox["Capped local message log"]
    ask --> outbox
    confirm --> outbox
    outbox -->|Delivery failure| errors
    outbox -->|Later reply| validate
    ask -->|No reply after 48 hours| park
    desk --> rep["Accept and close with outcome"]
    resolve -.->|Storage failure| retry["Retry write up to three attempts"]
    retry -->|Exhausted| disk["Local error file and HTTP 503"]
```

## Reliability decisions

- An event is identified by source plus provider event ID. A person is identified by a shared canonical email, Indian mobile number or Instagram handle. Handles never substitute for email. An Instagram sender must supply a matching contact to connect to a website lead. Conflicting identities stay separate. An opt-out covering conflicting contacts suppresses both.
- A SQLite write lock serialises the read, score and simulated delivery for this low-volume demo. The transaction saves the lead, event, status history and message record together. Event keys and per-person message purposes are unique. Concurrency tests cover simultaneous retries.
- The state map in app/workflow.py controls transitions. A new enquiry normally moves from New to Qualifying to Scored. The next states are Booking, Waiting, Parked or Review. A slot choice moves Booking to Booked. A warm reply re-enters qualification. Reviews move through Assigned to Closed. Opted out is terminal.
- Each person gets at most three simulated messages across the lifetime of the record. A clarification, an invitation and a confirmation each have a separate purpose. Delivery attempts reuse one key. Expiry is checked on desk reads and may also be run with CRM.expire() from a scheduler.
- Model failures get a bounded second attempt. A generation time check runs during decoding, with a post-call check. It cannot interrupt a native backend stalled during prefill. Storage and delivery retry transient errors with short exponential delays. Delivery and model errors appear in SQLite. Exhausted operational write failures add a redacted incident to the local .errors.jsonl file and the API asks the source to retry. A total disk outage needs external monitoring.
- Only the simulator runs inside the transaction. A real sender needs a separate post-commit worker, an idempotency key at the provider, and a final opt-out check immediately before sending.
