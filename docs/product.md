# Product brief · Enquiry desk

## Why this exists

A small services team has two queues, website forms and Instagram. A buyer can appear in both. A rep currently reads messages, copies details to a sheet and decides who gets a call. A duplicate response looks careless, and the silent loss of an urgent buyer is expensive.

The first release aims to make each intake decision inspectable. A sales rep should be able to tell what the buyer requested, what is unknown, how the lead was graded and what happened next without leaving the record.

## Users and decisions

| User | What they need | What the desk does |
|---|---|---|
| Prospective buyer | A relevant, respectful next step | Offers a simulated consultation, asks up to two questions or stays silent |
| Sales rep | One history across channels | Matches contact keys, displays evidence and highlights uncertain enquiries |
| Sales lead | A way to check automation quality | Shows prompt comparisons, missed buyers and a record of human outcomes |

A supported service with a credible budget and timing or authority can go straight to a booking conversation. Warm prospects receive one targeted question set. Clear non-buyers are parked. Unknown requests, missing contact details, complaints, abuse and policy manipulation go to a person. An opt-out overrides the score and remains in effect on later submissions using a linked identity.

The sales desk owns open reviews. A rep selects **Accept handover**, investigates the original enquiry and records an outcome. Automatic outreach stays off for assigned and closed cases. A declined sale and a bad prediction are different things. Recorded outcomes require review before reuse as scoring labels.

## Success measures

These are proposed rollout targets. Only synthetic evaluation results are measured in this submission.

| Measure | Definition | Pilot target |
|---|---|---|
| Speed to first action | 95th percentile of receipt to first reply, park or handover | Under 10 seconds excluding model startup |
| Hot capture | Correct Hot predictions divided by all labelled Hot leads, one vote per person | At least 95% |
| Handover acceptance | Reviews accepted within one working hour divided by reviews assigned during staffed hours | At least 90% |
| Duplicate outreach | Replayed events causing another message | Zero |
| Suppression | Automated messages after an opt-out | Zero |

## Risks and scope

A small model can misunderstand slang and a shared contact can belong to multiple people. Require human review for conflicting identifiers and validate identity before any live use. The prototype uses synthetic examples only. Simulation avoids sending a real message, exposing personal data to a provider or promising calendar availability. A production pilot needs verified channel ownership, an authenticated workspace, consent management and deletion controls. A release decision should use a separate, representative set of labelled enquiries.
