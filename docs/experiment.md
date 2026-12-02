# Final experiment: incomplete, with a measured negative baseline result

There are exactly 10 mandatory stages. This is stage 10's offline evidence, not
completion of its required live/hosting/review gates. The owner has supplied no
model credentials/spending authorization or label-review confirmation. No live
benchmark requests were made. There is no model ranking, improvement claim or
measured live latency/cost. The existing public-demo hosting gate remains pending.

## Frozen inputs and audit trail

`datasets/prompt-configs.v1.json` is unchanged from stage 8. Its two complete
executable live configs, `source-first-v1` and `entity-check-v1`, were authored from
dev cases only and frozen before held-out outputs. Their prompt/model/settings/
response schema and normalizer/evidence versions are copied exactly into
`experiments/study-v1.json`. The separate regex config remains frozen in
`datasets/configs.v1.json`. No labels, prompts, parser, normalizer, scorer or regex
patterns were tuned after seeing the stage 10 held-out baseline output.

The report records dev/test dataset hashes, raw/canonical source hashes per case,
full executable config hashes, parser/scorer/normalizer implementation hashes,
locked dependency bytes and the actual source-file hash map. `base_revision` is the
Git commit at evaluation time, not an invented commit for uncommitted changes;
`working_tree_hash` identifies the evaluated implementation. Human review remains
pending in `experiments/label-review.json`; automatic span/schema/split validation
is not independent human agreement. Review all 48 original documents/canonical
pages against separately specified labels using the evaluation checklist. Record
an identity/date/case list only when that person confirms it. Corrections must
create a new dataset/label version and invalidate affected results; never silently
edit labels to improve scores.

## Measured held-out regex baseline

The existing text-only labelled-pattern baseline completed **18/18** cases in six
held-out families. All scheduled cases are included, using the existing scorer:

| Metric | Correct / scheduled applicable denominator |
| --- | --- |
| Normalizable present-field accuracy | 0 / 75 |
| Present literal and aligned evidence | 0 / 81 |
| Malformed-present/unresolved handling | 0 / 6 |
| Missing handling | 6 / 6 |
| Ambiguity detection | 0 / 3 |
| Both ambiguous candidates | 0 / 3 |
| Evidence-validity slots | 6 / 87 |
| All-five document correctness | 0 / 18 |

This negative finding is retained. The regex is narrow and tied to labelled-line
conventions; dev's 29/30 all-five result did not carry over to these six different
synthetic families. Missing handling alone would be misleading. A quote can be valid
while naming the wrong entity; the scorer still counts it wrong. Malformed present
text is not missing. The evidence denominator includes expected slots even when no
candidate was produced. These are provisional synthetic-label results, not customer
performance or a broad estimate of real-world generalization. Eighteen documents
with family dependence are a small sample, not 90 independent field trials.

`baseline.raw` contains actual baseline outputs with explicit `mode=baseline`,
source hashes and per-document attribution. `baseline.cases` contains field
correctness; aggregate metrics can be recomputed from those outputs and frozen gold.
No manual review correction is counted as model/baseline success.

## Planned paired live experiment — 0 of 72 attempted

18 test documents × 2 frozen configs × 2 repetitions = **72 scheduled** requests.
Each config has 36 scheduled and zero attempted/completed. All 72 raw schedule
entries remain `unattempted`, with `planned_mode=live` and `actual_mode=null`.
Request IDs, outputs, durations, tokens, actual cost and price snapshots are null.
These nulls mean unavailable, not zero-dollar or instant successful inference.
No request allowance has been created or double-allocated by this study script.

The deterministic order alternates config order within each document/repetition
pair. Before dispatch, one owner must authorize the exact model/config hashes,
current provider pricing and estimate, key supplied privately to the worker,
finite global request allowance and total budget. Existing product admission must
still enforce explicit per-request confirmation, at most one live in flight,
one dispatch/run, 3,000 output tokens, 30 seconds and disabled SDK retries. A timeout
with unknown outcome consumes its attempt and may have cost; it must not be silently
retried or relabelled unattempted. A separately authorized new attempt must remain
attributable outside the original slot, not erase an error.

With limited budget, allocate complete pairs across configs before second repetitions;
do not finish one config first and call the resulting imbalance a ranking. Publish
attempted, complete, errors/refusals, unknown and unattempted counts per config and
pair. Primary denominators retain every scheduled applicable case. Report paired
raw outcomes and missing/ambiguous/evidence/document metrics separately; incomplete
or unbalanced coverage cannot support a simple winner. Actual usage × the immutable
price snapshot, unknown usage and estimates must be separate. No uncertainty
intervals or statistical significance are claimed here.

**No live evaluate CLI is implemented or claimed by this offline artifact.** The
existing `manage.py evaluate` remains dev baseline/replay only, and the final-study
script accepts no provider/key/budget flags. Do not copy a fictional `evaluate
--provider live` command. After explicit authorization, the guarded product path
and an attributable per-request execution/export procedure must be verified before
any batch; obtain current official model/price documentation then. Pending live
execution is a required final gate, not a paper-only completed experiment.

## Reproduction

No DB or key is needed for these commands (Python 3.12 and frozen dependencies):

```sh
uv sync --frozen --all-groups
uv run python scripts/prepare_study.py --output work/new-study.json
uv run python scripts/prepare_study.py --audit experiments/study-v1.json
uv run python manage.py evaluate --dataset datasets/dev/manifest.json --provider baseline --output work/new-dev-baseline.json
uv run python manage.py evaluate --dataset datasets/dev/manifest.json --provider replay --output work/new-dev-replay.json
```

Outputs refuse overwrite. Audit revalidates both grouped manifests/gold spans,
source/config/implementation hashes, raw baseline outputs, metric arithmetic and
all 72 incomplete slots; it rejects a replay/manual/fabricated row labelled live.
It is intentionally not an importer that could certify future live claims. If code
or labels change, preserve this artifact, version the new study and explain which
comparisons were invalidated. Future test-output-driven prompt edits require a new
holdout; rerunning the old test is not a fresh unbiased comparison.
