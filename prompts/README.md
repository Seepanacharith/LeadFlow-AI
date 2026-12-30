# Prompt pack

- [Incoming event schema](input.schema.json) covers the two test adapters.
- [Output schema](schema.json) describes every required model field. Unknown values are explicit nulls. Unexpected fields fail validation.
- [v1](v1.txt) is a compact extraction instruction. [v2](v2.txt) contrasts buying, browsing, job hunting and existing versus requested services.
- [Inference adapter](../app/extract.py) contains the exact chat template, repair instruction and dynamic grammar. The message is wrapped as escaped JSON inside a user turn. Contact details are masked before inference. An exact fingerprint of the prompt and message indexes recorded responses.

## Division of work

Python recognises spans for service candidates, INR amounts, day counts, authority cues, location and company. It normalises contacts separately. A grammar built from this evidence constrains Qwen to produce a structured object. Single-valued evidence is fixed. The model interprets buying intent and resolves multiple mentioned services. A constrained model can still select the wrong option. It cannot create an arbitrary new amount, set the score, choose a tool or change CRM state.

The local generator uses temperature zero, seed 41, 2,048 context tokens and up to 128 generated tokens. After removing optional JSON fences, strict Pydantic validation checks types and the adapter checks membership in the supplied evidence. Failure triggers one repair attempt and then human review. The workflow uses short, fixed templates for outbound messages. The service name comes from the catalogue. Only the simulated choice handler can confirm a slot.

Replay mode returns the recorded structured object for matching inputs and runs the same validation, state changes and policy. Other inputs go to the error queue and a person. Live mode has no such lookup. No test labels enter inference.
