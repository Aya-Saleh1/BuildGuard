# Semester brief audit and defense practice

| Brief | Evidence |
|---|---|
| Decision, users, error costs | Report pages 1, 6. Cost ratio 5:1 is an assumption. |
| Real data and quality | data/raw, docs/data_dictionary.md, results/audit.json and outlier_audit.csv. 2,919 eligible runs, 10 predictors. |
| Temporal split and preprocessing | src/data.py, src/train.py, split manifests. Earlier release already saw this test period. For strict independent confirmation, reserve later runs before further changes. |
| Six models and baselines | results/test_metrics.csv contains TN, FP, FN and TP for each. Report pages 4–6. |
| NumPy tree | src/scratch_tree.py, results/scratch_verification.json, tests/test_buildguard.py |
| Flask | app.py, templates/index.html, data/processed/example_inputs.csv. Scores are uncalibrated. |
| Experiments 1–3 | controlled_experiments.csv, tuning_log.csv and complexity_curves.csv under results. Top 10 means encoded columns after one-hot expansion. |
| Experiments 4–5 | validation_metrics.csv, frozen_selection.json, test_metrics.csv, robustness.csv and repository_diagnostics.csv |
| Deliverables | README, requirements, report, experiment log and Git bundle. To inspect history run git clone buildguard_history.bundle history-copy |
| Personal work | Complete docs/contributions.md truthfully. Add names to the report source and regenerate. Maximum two students. AI assistance must be disclosed. |

## Individual practical defense (20 marks)
Predict what will happen before each edit. Run python practice.py with K=11. Change K to 1 and compare training and validation F1. Then hold K fixed at 11 and lower THRESHOLD from 0.50 to 0.25. More scores can qualify as failures, so false negatives cannot increase and false positives cannot decrease. Record your actual counts. This exercise leaves the saved model and test set alone.

Manual trace using the unit-test sample. First feature values 0,1,2,3,4,5 have labels 0,0,0,1,1,1. Root Gini is 1 - 0.5² - 0.5² = 0.5. Splitting at 2.5 makes both children pure. A first value of 4 goes right and predicts Failure. Explain why a high training score alone is weak evidence.
