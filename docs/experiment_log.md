# Experiment log

Run: 2026-12-20, seed 42; fixed raw snapshot hash in audit and acquisition manifest.

- Acquisition: GADFPD metadata reachable; actual CSV HTTP 403. Fallback direct GitHub workflow API succeeded. No synthetic observations.
- Development: initially a ColumnTransformer parenthesis caused SyntaxError; corrected before any training.
- Tuning: all candidate configurations and CV scores retained in results/tuning_log.csv, including unsuccessful trials (low AP or high train/validation gap).
- Evaluated scaled/unscaled KNN and SVM; feature groups history only, metadata only, all raw features, and top 10 transformed features. Kept same training/validation rows and tuned full-model parameters for controlled isolation.
- Hyperparameter complexity: KNN k=1 memorized training labels; large k lost failure recall at default threshold. Deep tree memorized training; shallow trees underfit.
- Final held-out comparisons: frozen SVM chosen on validation, NOT switched following test. Majority and historical-rate baseline results retained. Historical baseline had lower test cost; future validation needed before rollout.
- Robustness: random missing numeric fields, noise, novel categories and no-history simulation. No claim of natural cross-project generalization.
- Scratch: same preprocessing, depth and min-leaf settings as sklearn counterpart; exact validation prediction agreement in this run.
- App: pytest local smoke tests, individual and API inputs. No deployed GitHub integration.
