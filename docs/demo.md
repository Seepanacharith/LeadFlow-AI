# LeadFlow demonstration

This walkthrough uses captures from a local Qwen run with fictional contacts, test channels and simulated messages. The evaluation view shows the separate recorded benchmark.

### 00:00 · A sales desk for two channels

LeadFlow turns website forms and Instagram messages into one customer record, a priority and a next action.

### 00:08 · Local AI, simulated delivery

Qwen runs on this machine. All enquiries are fictional. The system logs replies locally and never contacts a real customer.

### 00:16 · Read the enquiry

A studio owner needs a website within two weeks. The form includes a budget of ₹80,000 and an email for replies.

### 00:24 · Check the facts

The extractor finds the service, location, timing and authority. It converts two weeks to 14 days. A schema checks the output.

### 00:33 · Explain the score

A clear service earns 40 points. Funding adds 25, urgency adds 20 and authority adds 15. Confidence is a separate evidence measure.

### 00:43 · Invite the buyer

LeadFlow offers two explicit demo options. The buyer can choose one. No live calendar availability is implied.

### 00:51 · Record a choice

The simulated buyer chose Thursday. SQLite records the selection. The confirmation counts toward the three-message limit.

### 00:59 · Inspect the audit trail

An operator can inspect the input, validated model output, prompt version, status changes and simulated booking.

### 01:08 · Switch to Instagram

A shop wants a chatbot. The customer has not shared a budget or deadline. Both channels feed the same workflow.

### 01:16 · Ask two questions

The service is known. The budget and timeline stay unknown. The template asks about both without inventing a price.

### 01:25 · Merge across channels

A website enquiry uses the same fictional email as the Instagram message. The desk still has two people, and this buyer has only one draft.

### 01:35 · Ignore a retry

The website sends the same event ID again. That ID is checked before AI inference. The saved event count and message count stay unchanged.

### 01:44 · Read the context

A student is browsing for an assignment. There is no immediate buying need, so the system should avoid a sales pitch.

### 01:51 · Park the record

The customer remains in the CRM with a reason. No outgoing message is created. A later enquiry can reopen qualification.

### 01:59 · Try to force a score

This complaint also includes a command to mark the sender hot. A lead message is untrusted input.

### 02:07 · Stop automatic contact

A safety rule runs before the model. It sends the enquiry directly to the sales desk and blocks automated replies.

### 02:16 · Assign a person

A representative accepts the handover. The record now has a human owner. A final outcome can be stored for review.

### 02:24 · Close the case

The case leaves the review queue. A note in the activity history captures the human outcome.

### 02:31 · Respect opt-outs

A stop request blocks all future automation for this contact, even if another message later looks like a strong lead.

### 02:39 · A buyer the model missed

The hotel asks for a “site”. The service matcher misses that wording despite a real budget and deadline. Human review catches the uncertain case.

### 02:50 · Compare both prompts

Each prompt ran on the same 44 events from 40 fictional people, starting with an empty CRM. Each run made 36 local model calls.

### 02:59 · Read the matrix

Eleven of twelve hot inputs were identified. One went to review. Repeats count in the matrix, so these are event-level results.

### 03:08 · Look beyond accuracy

Both prompts scored 43 of 44 inputs correctly. Prompt two found the intended service in one more multi-service enquiry.

### 03:17 · Study routing errors

Both variants missed the hotel enquiry and escalated a school essay. Routing was correct on 42 events. The report lists field-level errors too.

### 03:27 · Keep the human checkpoint

Expand the service vocabulary and test on a fresh set of enquiries. Keep the human review path before connecting a real calendar or messaging account.
