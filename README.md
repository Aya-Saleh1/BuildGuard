# BuildGuard AI

**Early CI workflow failure-risk decision support** · reproducible semester research prototype

BuildGuard estimates the likelihood of workflow failure using information that exists when a GitHub Actions run is created. It complements (never replaces) CI. The model is not a source-code correctness checker.

## Quick start (Windows PowerShell)

```powershell
py -3.12 -m venv .venv312
.\.venv312\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m pytest -q
python app.py
```

Open http://127.0.0.1:5000. The application accepts individual inputs, CSV uploads and JSON requests at `POST /api/predict`. A pre-trained artifact and example inputs are included. Risk scores are uncalibrated, not probabilities. Never use them to skip tests or auto-block developers.

To reproduce the entire experiment from the **bundled, fixed raw snapshot**:

```powershell
python -m src.train
python -m pytest -q
python app.py
```

The pipeline writes deterministic split records, tuning logs, controlled experiments, frozen selection, held-out metrics, robustness tests and a model to `results/` and `models/`. Timings may differ across systems. The saved artifact is trusted only if obtained from this project; joblib files are executable serialization.

## Dataset

Direct public GitHub Actions API collection, 20 Dec 2026: 5,701 raw workflow runs from 12 repositories, 2,919 eligible first-attempt completed success/failure push/pull-request runs. The fixed CSV and source URLs/hash are in `data/raw/`. No credentials, raw commit messages or author details are retained. Original data remains unchanged. Public source access does not establish a blanket redistribution license: confirm repository/platform terms before publicly republishing the snapshot. The CSV is provided for this private academic project.

The previously shortlisted GADFPD archive (doi:10.17632/mggwn7rj9f.1) could not be downloaded (HTTP 403); we collected real workflow data instead. Actual Git diff/AST features were not available in this snapshot and are a future research extension, not a completed experiment.

To collect a *new* snapshot (not required for reproducibility), use `python scripts/collect.py --pages 5 --output data/raw/new_runs.csv`. It uses curl and optional GITHUB_TOKEN environment variable; observe API limits. Do not overwrite the bundled snapshot.

## Modules

- `src/data.py`: point-in-time history, 10 input features, temporal split/purge.
- `src/scratch_tree.py`: NumPy binary Gini CART.
- `src/train.py`: six classical models, two baselines, CV, feature/scaling experiments, final evaluation.
- `app.py`, `templates/`: local Flask application and REST endpoint.
- `tests/`: correctness, split integrity and app tests.
- `docs/`: data dictionary, decision log, experiment and contribution disclosure.
- `reports/`: technical report.
- `results/`: real measured outputs; not illustrative numbers.
- `.github/workflows/ci.yml`: automated tests on push/pull request.

## Scope and results

SVM selected on validation error cost (5 units/missed failure, 1/false alert; illustrative costs). Test recall 0.786, precision 0.238, F1 0.365, ROC-AUC 0.522. SVM cost 502 versus historical baseline 323. Prior release used this same test period. See docs/checklist.md.

Select any of six classifiers. Score at or above the model threshold gives Failure (1), otherwise Success (0). Default SVM example CSV rows 1 and 2 illustrate Failure and Success. For the API use POST /api/predict?model=KNN with one input record or an array. Regenerate the snapshot-specific PDF with python scripts/make_report.py. Its commentary is written for this dataset and must be updated if experiments change.

## Reproducibility and integrity

A local Git history is packaged in the ZIP. It was created in the assisted workspace, not your remote GitHub repository. To integrate with your existing private repository, copy files (excluding .git) into your local clone and make a genuine commit. Do not overwrite existing documentation without review. The complete history is also available as `buildguard_history.bundle` in the delivery package.

AI assistance was used for implementation, analysis and drafting. Students must verify, explain and modify code independently and complete the individual contribution statement truthfully before submission. No claim that student-authored coding took place in this workspace.

