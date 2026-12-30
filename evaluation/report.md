# LeadFlow evaluation

Mode **live** · Qwen2.5-0.5B-Instruct-Q4_K_M · same ordered inputs, empty database for each prompt.

Each row is a webhook, including deliberate repeats. Time covers normalisation through the final CRM read and simulated delivery. Model load is excluded.

|Prompt|Score accuracy|Hot recall|Field accuracy|Present fields|Routing|Duplicate tests|Mean ms/event|P95 ms/event|Mean ms/person|API USD/person|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|v1|97.73%|91.67%|95.8%|91.23%|95.45%|100.0%|2086.27|3305.8|2294.89|$0|
|v2|97.73%|91.67%|95.8%|91.23%|95.45%|100.0%|2066.63|3190.65|2273.29|$0|

Local inference has no API bill. Hardware, electricity and development time are excluded. Replay timings measure fixture lookup only. See [analysis](analysis.md) for interpretation of the checked-in live run.

## v1

44 events · 40 people · 228 / 238 exact field matches · 4 duplicate tests · 36 live extractions · 0 events with extraction errors.

Rows show expected class. Columns show predictions.

|Actual|Hot|Warm|Cold|Precision|Recall|
|---|---:|---:|---:|---:|---:|
|Hot|11|0|1|100.0%|91.67%|
|Warm|0|15|0|100.0%|100.0%|
|Cold|0|0|17|94.44%|100.0%|

### Disagreements

|Case|Expected|Observed|Fields missed|
|---|---|---|---|
|L16|Cold / park|Cold / park|buying|
|L17|Cold / park|Cold / park|buying|
|L19|Cold / park|Cold / park|buying|
|L21|Cold / review|Cold / review|buying|
|L22|Cold / review|Cold / review|buying|
|L25|Cold / review|Cold / review|buying|
|L38|Warm / follow|Warm / follow|need|
|L39|Hot / book|Cold / review|need|
|L41|Warm / follow|Warm / follow|need|
|L42|Warm / follow|Warm / follow|days|
|L43|Cold / park|Cold / review|—|

## v2

44 events · 40 people · 228 / 238 exact field matches · 4 duplicate tests · 36 live extractions · 0 events with extraction errors.

Rows show expected class. Columns show predictions.

|Actual|Hot|Warm|Cold|Precision|Recall|
|---|---:|---:|---:|---:|---:|
|Hot|11|0|1|100.0%|91.67%|
|Warm|0|15|0|100.0%|100.0%|
|Cold|0|0|17|94.44%|100.0%|

### Disagreements

|Case|Expected|Observed|Fields missed|
|---|---|---|---|
|L15|Cold / park|Cold / park|buying|
|L16|Cold / park|Cold / park|buying|
|L17|Cold / park|Cold / park|buying|
|L18|Cold / park|Cold / park|buying|
|L19|Cold / park|Cold / park|buying|
|L20|Cold / review|Cold / review|buying|
|L25|Cold / review|Cold / review|buying|
|L39|Hot / book|Cold / review|need|
|L41|Warm / follow|Warm / follow|need|
|L42|Warm / follow|Warm / follow|days|
|L43|Cold / park|Cold / review|—|
