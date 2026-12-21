# Experiment log

Run: 2026-12-20, seed 42; fixed raw snapshot hash in audit and acquisition manifest.

- Acquisition: GADFPD metadata reachable; actual CSV HTTP 403. Fallback direct GitHub workflow API succeeded. No synthetic observations.
- Development: initially a ColumnTransformer parenthesis caused SyntaxError; corrected before any training.
- Tuning: all candidate configurations and CV scores retained in results/tuning_log.csv, including unsuccessful trials (low AP or high train/validation gap).
- Evaluated scaled/unscaled KNN and SVM; feature groups history only, metadata only, all raw features, and top 10 transformed features. Kept same training/validation rows and tuned full-model parameters for controlled isolation.
- KNN k=1 training F1 0.966 vs validation 0.369. At k=151 validation F1 fell to zero.
- Ten simple inputs replace twenty. SVM validation cost 332 at 0.307206. Test cost 502 versus 323 for historical rate. The original test period was reused. Selection uses validation only.
- Five local tests passed, including replay of 584 records and six classifier checks.
