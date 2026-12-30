"""Run a clean two-prompt comparison. Use --live for real inference."""

import argparse, json, statistics, tempfile, time
from collections import Counter
from pathlib import Path
from app.extract import Extractor, ROOT, MODEL, fingerprint, clean, mask
from app.workflow import CRM, normalize

HERE = ROOT / "evaluation"
LABELS = ["Hot", "Warm", "Cold"]


def pct(n, d):
    return round(100 * n / d, 2) if d else None


def evaluate(ext, version, records, cases):
    with tempfile.TemporaryDirectory() as temp:
        crm = CRM(Path(temp) / "eval.sqlite", ext, version)
        rows = []
        identities = {}
        dup_ok = dup_n = 0
        tp = fields = pop_hits = pop_total = 0
        matrix = [[0] * 3 for _ in LABELS]
        for c in cases:
            started = time.perf_counter()
            result = crm.ingest(c["event"])
            elapsed = round((time.perf_counter() - started) * 1000, 2)
            a = result["audit"]
            text = normalize(c["event"])[-1]
            if a.get("output"):
                records[fingerprint(mask(clean(text)), version)] = a["output"]
            e = c["expected"]
            key = e["identity"]
            if c["category"] == "repeat":
                dup_n += 1
                ok = (
                    identities[key] == (result["id"], len(result["messages"]))
                    and result["action"] == e["action"]
                )
                dup_ok += int(ok)
            else:
                ok = None
                identities[key] = (result["id"], len(result["messages"]))
            delta = {}
            for k, value in e["fields"].items():
                got = (a.get("output") or {}).get(k)
                hit = got == value and bool(a.get("output"))
                tp += int(hit)
                fields += 1
                if value is not None:
                    pop_total += 1
                    pop_hits += int(hit)
                if not hit:
                    delta[k] = [value, got]
            matrix[LABELS.index(e["grade"])][LABELS.index(result["grade"])] += 1
            rows.append(
                dict(
                    id=c["id"],
                    category=c["category"],
                    expected_grade=e["grade"],
                    grade=result["grade"],
                    expected_action=e["action"],
                    action=result["action"],
                    duplicates_ok=ok,
                    field_errors=delta,
                    ms=elapsed,
                    api_usd=0,
                    inputs=a.get("input_tokens", 0),
                    outputs=a.get("output_tokens", 0),
                    signals=result["reason"],
                    confidence=result["confidence"],
                    model_errors=a.get("errors", []),
                )
            )
            if ext.mode == "live":
                print(
                    version,
                    c["id"],
                    result["grade"],
                    result["action"],
                    elapsed,
                    flush=True,
                )
        metrics = {}
        for i, label in enumerate(LABELS):
            metrics[label] = dict(
                precision=pct(matrix[i][i], sum(row[i] for row in matrix)),
                recall=pct(matrix[i][i], sum(matrix[i])),
            )
        times = sorted(r["ms"] for r in rows)
        measures = dict(
            n=len(rows),
            unique_leads=len(crm.all()),
            overall=pct(sum(matrix[i][i] for i in range(3)), len(rows)),
            field_accuracy=pct(tp, fields),
            field_matches=tp,
            field_total=fields,
            present_accuracy=pct(pop_hits, pop_total),
            routing=pct(
                sum(r["action"] == r["expected_action"] for r in rows), len(rows)
            ),
            repeat_accuracy=pct(dup_ok, dup_n),
            repeat_count=dup_n,
            mean_ms=round(statistics.mean(times), 2),
            per_identity_ms=round(sum(times) / len(identities), 2),
            median_ms=round(statistics.median(times), 2),
            p95_ms=times[(len(rows) * 95 + 99) // 100 - 1],
            api_usd_per_lead=0,
            classes=metrics,
            confusion=matrix,
            model_calls=sum(bool(r["inputs"]) for r in rows),
            input_tokens=sum(r["inputs"] for r in rows),
            output_tokens=sum(r["outputs"] for r in rows),
            failed_model_requests=sum(bool(r["model_errors"]) for r in rows),
        )
        return dict(version=version, metrics=measures, results=rows)


def report(data):
    out = [
        "# LeadFlow evaluation",
        "",
        f"Mode **{data['mode']}** · {data['model']} · same ordered inputs, empty database for each prompt.",
        "",
        "Each row is a webhook, including deliberate repeats. Time covers normalisation through the final CRM read and simulated delivery. Model load is excluded.",
        "",
        "|Prompt|Score accuracy|Hot recall|Field accuracy|Present fields|Routing|Duplicate tests|Mean ms/event|P95 ms/event|Mean ms/person|API USD/person|",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for v in data["runs"]:
        m = v["metrics"]
        out.append(
            f"|{v['version']}|{m['overall']}%|{m['classes']['Hot']['recall']}%|{m['field_accuracy']}%|{m['present_accuracy']}%|{m['routing']}%|{m['repeat_accuracy']}%|{m['mean_ms']}|{m['p95_ms']}|{m['per_identity_ms']}|$0|"
        )
    out += [
        "",
        "Local inference has no API bill. Hardware, electricity and development time are excluded. Replay timings measure fixture lookup only. See [analysis](analysis.md) for interpretation of the checked-in live run.",
    ]
    for v in data["runs"]:
        m = v["metrics"]
        out += [
            "",
            "## " + v["version"],
            "",
            f"{m['n']} events · {m['unique_leads']} people · {m['field_matches']} / {m['field_total']} exact field matches · {m['repeat_count']} duplicate tests · {m['model_calls']} live extractions · {m['failed_model_requests']} events with extraction errors.",
            "",
            "Rows show expected class. Columns show predictions.",
            "",
            "|Actual|Hot|Warm|Cold|Precision|Recall|",
            "|---|---:|---:|---:|---:|---:|",
        ]
        for label, row in zip(LABELS, m["confusion"]):
            p = m["classes"][label]
            out.append(
                "|"
                + label
                + "|"
                + "|".join(map(str, row))
                + f"|{p['precision']}%|{p['recall']}%|"
            )
        out += [
            "",
            "### Disagreements",
            "",
            "|Case|Expected|Observed|Fields missed|",
            "|---|---|---|---|",
        ]
        for r in v["results"]:
            if (
                r["field_errors"]
                or r["grade"] != r["expected_grade"]
                or r["action"] != r["expected_action"]
            ):
                out.append(
                    f"|{r['id']}|{r['expected_grade']} / {r['expected_action']}|{r['grade']} / {r['action']}|{', '.join(r['field_errors']) or '—'}|"
                )
    return "\n".join(out) + "\n"


def run(live=False, model=None, outdir=None):
    cases = json.loads((HERE / "cases.json").read_text(encoding="utf8"))
    out = Path(outdir or (ROOT / ".runs" / ("live" if live else "replay")))
    out.mkdir(parents=True, exist_ok=True)
    ext = Extractor(model or ROOT / "weights.gguf") if live else Extractor()
    records = {}
    result = dict(
        model=MODEL,
        mode=ext.mode,
        labels=LABELS,
        categories=dict(Counter(c["category"] for c in cases)),
        runs=[],
    )
    for v in ("v1", "v2"):
        result["runs"].append(evaluate(ext, v, records, cases))
        (out / "results.json").write_text(json.dumps(result, indent=2), encoding="utf8")
        if live:
            (out / "recordings.json").write_text(
                json.dumps(records, indent=2), encoding="utf8"
            )
    (out / "report.md").write_text(report(result), encoding="utf8")
    print(report(result)[:820])
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--live", action="store_true")
    parser.add_argument("--model")
    parser.add_argument("--outdir")
    run(**vars(parser.parse_args()))
