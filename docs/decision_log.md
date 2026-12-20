# Technical decisions

| ID | Decision | Rationale |
|---|---|---|
| BG-001 | Workflow-run binary classification | Multiple workflows can share a commit but have different outcomes |
| BG-002 | Success=0, failure=1; first attempts only | Explicit label; exclude ambiguous status and rerun bias |
| BG-003 | Prediction cutoff at creation | No current-run logs, duration, status or conclusion as inputs |
| BG-004 | Direct public API snapshot | Mendeley download returned HTTP 403; independently acquired real data |
| BG-005 | Split chronologically 60/20/20 before purge | Simulate predicting later observations; purge shared repo/SHA plus labels unavailable at cutoff |
| BG-006 | Rolling history with completed-label availability | Avoid using outcomes still pending at prediction time |
| BG-007 | Six classifiers + two simple baselines | Course coverage and operational comparison |
| BG-008 | Scratch Gini CART | Verify algorithm against sklearn on identical transformed inputs |
| BG-009 | Grid search AP with expanding chronological validation | Focus ranking of failures under class imbalance |
| BG-010 | Illustrative 5:1 FN/FP cost, validation threshold | Avoid arbitrary 0.5 threshold; no empirical economic claim |
| BG-011 | SVM selected by validation cost, held-out test locked | No post-test model switching |
| BG-012 | Flask prototype, not live GitHub App | Course interface and API; no CI blocking |
| BG-013 | History/metadata ablation only | Actual diffs unavailable; do not claim semantic/code-level understanding |
| BG-014 | Limited release | Test baseline cost beat SVM; no deployment claim |
