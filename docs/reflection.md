# Reflection

The most useful result was the hotel that asked for a “site”. The workflow had enough evidence to suspect a time-sensitive buyer, but its narrow vocabulary prevented the model from selecting website. An auditable failure and a manual queue made that miss visible. Constrained output protects against fabricated details at the cost of recall when candidate generation fails.

Local inference allowed both prompts to run without transmitting customer messages to a hosted service. The selected prompt averaged 2.07 seconds per event and 2.27 seconds per distinct person in this run, with no API charges. Model load, machine time and electricity still matter. SQLite serialises writers during generation here. That is reasonable for a demonstration but would make bursts slow.

The next iteration should separate inference from write transactions, add a durable delivery worker and verify channel identities. A small, independently labelled sample of ambiguous and multilingual requests would be more valuable than another round of tuning on these examples. Human outcomes can identify poor routes, but a lost sale alone cannot prove the initial classification was wrong.

Real calendar access would require live availability checks and explicit confirmation. Until then, every proposed slot and outbound message is clearly simulated.
