# Data dictionary and availability audit

Source: GitHub REST API list workflow runs for repository. Each raw row is one API workflow-run record. Unit of prediction: one first-attempt run triggered by push or pull_request with completed success/failure outcome. Prediction cutoff: created_at; updated_at is used conservatively as the availability timestamp of a completed outcome (not exact completion or latency).

## Raw fields

| Field | Meaning | Decision |
|---|---|---|
| repository | Owner/repository identifier | History key, group diagnostics only |
| run_id | Unique workflow-run identifier | Deduplication and audit only |
| workflow_id | Workflow definition identifier | Historical grouping only |
| workflow_name | Display name | Derive generic workflow category |
| workflow_path | YAML path | Derive generic workflow category |
| run_number | Sequence number of run within workflow | Excluded |
| attempt | Run attempt number | First-attempt filter only |
| head_sha | Git commit identifier | Overlap purge, linkage only |
| head_branch | Branch name | Derive broad branch category |
| event | Trigger | Candidate |
| created_at | Run creation timestamp | Prediction cutoff; derive time features |
| updated_at | Last update timestamp | Label availability proxy; never current predictor |
| run_started_at | Execution start | Excluded from predictor |
| status | Execution status at retrieval | Completed filter only |
| conclusion | Final outcome | Target (success=0, failure=1); others excluded |
| commit_timestamp | Head-commit timestamp | Excluded |
| message_length | Head-commit message character count | Excluded |
| message_words | Head-commit message word count | Candidate |
| title_length | Workflow display title length | Excluded; possible later metadata change |
| is_fork | Different head repository identity | Candidate; may be unavailable at snapshot if removed |

## Ten inputs

| Field | Meaning |
|---|---|
| prior_runs | Count of earlier known outcomes of this workflow |
| prior_failures | Count of failures among those runs |
| last_failed | Last observed result, 0 success or 1 failure, blank for no history |
| event | push or pull_request |
| branch_kind | mainline, release_like, dependency_bot or other, inferred from branch |
| workflow_kind | test, build, quality, security, docs, delivery, ci or other inferred from name and path |
| is_fork | 1 if head repository differs, 0 if same, blank if unknown |
| message_words | Word count of the head commit message |
| hour | Creation hour in UTC, 0 to 23 |
| weekday | UTC creation day, Monday 0 through Sunday 6 |

Historical features are based on the collected snapshot, not complete lifetime repo history. Missing history is preserved as missing and imputed using training fold medians, with numeric missing indicators. Current labels enter the history only after updated_at < cutoff. Scheduled first-attempt successful/failed runs may provide past context even though they are not prediction targets. Reruns and ambiguous outcomes are excluded. Numeric scaling and one-hot encoding are fit only within each training fold. Selected-10 experiment applies ANOVA F scores after encoding, not 10 raw fields. No code-diff/AST inputs.

## Outliers and data quality

See results/audit.json for missingness, numeric quantiles and raw outcome counts, and results/outlier_audit.csv for Tukey IQR flags calculated on training only. Legitimate large values are retained rather than removed after inspecting target; robustness tests perturb selected numeric fields. The time-safe availability assumption for archived metadata is imperfect (workflow name/head repository can change or disappear); avoid production claims without a true event-time collector.
