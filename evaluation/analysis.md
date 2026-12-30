# What the comparison shows

The [machine-readable results](results.json) and [report](report.md) come from a CPU run of Qwen2.5 0.5B Instruct Q4_K_M. Each prompt processed all 44 events against a separate empty SQLite file. Both runs made 36 actual extractions. Safety checks handled six events before inference and two were exact retries. All four duplicate scenarios passed, including two cross-channel submissions.

The set includes six clear Hot cases, six Warm, six Cold, six ambiguous or incomplete, four repeats, six safety cases, four noisy or multilingual cases and six additional challenges. The [case file](cases.json) contains the exact labels. Each case has one expected grade, route and identity. Labels were written before scoring. The synthetic suite also informed development, so this measures regression behaviour on known scenarios.

## Quality and choice

Both prompts got 43/44 grades and 42/44 routes right. Hot recall was 11/12 events. Two correctly handled repeat inputs refer to the same Hot person as L01. Counting each person once gives 9/10 Hot people. The missed buyer went to review. Prioritising funds plus a deadline even without a declared title protects recall.

Each variant matched 228 of 238 labelled field values over 34 first-contact examples. The denominator includes nulls. Restricting it to explicitly present labels gives 91.23%. Fields include service, buying intent, budget, days, authority, company and city. Contact and replay behaviour are checked separately. The field score measures the hybrid extractor, including the deterministic spans.

Choose **v2** for the desk. It selects automation instead of the existing website in L38. That improvement matters for the text a buyer receives. Its extra intent error is intercepted by policy. The aggregate tie and small sample provide no evidence that it is generally superior. It used 9,375 input tokens versus 5,019 for v1. The small timing difference is within plausible run-to-run variation. Each mean includes fast paths that skip the model.

## Failure analysis

| Case | What happened | Decision or follow-up |
|---|---|---|
| L39 | “Site” did not match the catalogue. The hotel had money and a deadline. Both variants graded it Cold and escalated it. | Keep uncertain cases visible. Test “site” alongside physical job sites before extending the matcher. |
| L43 | The model detected the chatbot topic but the essay was not a sale. Both variants sent it for review rather than parking it. | A conservative handover costs rep time. Expand the explicit education exclusion and measure false exclusions. |
| L38, L41 | Two services in one message caused mistakes. V2 fixed L38, but both selected the existing chatbot in L41. | Capture evidence spans for “current” and “requested” separately. |
| L42 | A six-month deadline written in words was lost. | Add a tested number-word parser. Keep missing values unknown. |
| Other errors | Both prompts sometimes misread buying intent, especially on short or non-commercial messages. | Clear exclusions and missing-need review guard the final action. Inspect each mismatch in the report. |

During development the model could drop a single explicit service. The final grammar anchors a single match while preserving model choice among multiple candidates. Explicit non-buyer rules and a human queue limit false outreach. The unresolved failures above remain in the results. A fresh evaluation should separate people across splits, include independent annotations and measure review workload alongside sales recall.
