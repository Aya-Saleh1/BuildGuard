"""Regenerate the report from saved experimental results."""
from pathlib import Path
import json
import pandas as pd
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet,ParagraphStyle
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.platypus import SimpleDocTemplate,Paragraph,Spacer,Table,TableStyle,Image,PageBreak
from xml.sax.saxutils import escape
ROOT=Path(__file__).resolve().parents[1];R=ROOT/'results'
a=json.loads((R/'audit.json').read_text());v=pd.read_csv(R/'validation_metrics.csv');t=pd.read_csv(R/'test_metrics.csv');c=pd.read_csv(R/'controlled_experiments.csv');rob=pd.read_csv(R/'robustness.csv');f=json.loads((R/'frozen_selection.json').read_text());s=json.loads((R/'scratch_verification.json').read_text())
styles=getSampleStyleSheet()
styles.add(ParagraphStyle(name='BGTitle',fontName='Helvetica-Bold',fontSize=29,leading=32,textColor=colors.HexColor('#153746'),spaceAfter=12))
styles.add(ParagraphStyle(name='BGHeading',fontName='Helvetica-Bold',fontSize=19,leading=23,textColor=colors.HexColor('#153746'),spaceAfter=13))
styles.add(ParagraphStyle(name='BGSub',fontName='Helvetica-Bold',fontSize=12,leading=15,textColor=colors.HexColor('#146c70'),spaceBefore=9,spaceAfter=6))
styles.add(ParagraphStyle(name='BGBody',fontName='Helvetica',fontSize=10.5,leading=14.6,spaceAfter=8,textColor=colors.HexColor('#233746')))
styles.add(ParagraphStyle(name='BGSmall',fontName='Helvetica',fontSize=8.4,leading=11,spaceAfter=5,textColor=colors.HexColor('#385560')))
styles.add(ParagraphStyle(name='BGCell',fontName='Helvetica',fontSize=8.5,leading=11,textColor=colors.HexColor('#203b46')))
styles.add(ParagraphStyle(name='BGHeadCell',fontName='Helvetica-Bold',fontSize=8.4,leading=10,textColor=colors.white))
story=[]
def p(x,style='BGBody'):story.append(Paragraph(x,styles[style]))
def h(x):p(x,'BGSub')
def title(x):p(x,'BGHeading')
def tab(headers,rows,widths):
    data=[[Paragraph(escape(str(x)),styles['BGHeadCell']) for x in headers]]+[[Paragraph(escape(str(x)),styles['BGCell']) for x in row] for row in rows]
    tb=Table(data,colWidths=widths,repeatRows=1,hAlign='LEFT')
    tb.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#17666b')),('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.HexColor('#f2f7f7'),colors.white]),('VALIGN',(0,0),(-1,-1),'TOP'),('BOTTOMPADDING',(0,0),(-1,-1),3),('TOPPADDING',(0,0),(-1,-1),3),('LEFTPADDING',(0,0),(-1,-1),6),('RIGHTPADDING',(0,0),(-1,-1),6),('LINEBELOW',(0,-1),(-1,-1),.5,colors.HexColor('#b2c8cc'))]))
    story.append(tb);story.append(Spacer(1,8))
def img(name,w,h):story.append(Image(str(R/name),width=w,height=h));story.append(Spacer(1,4))
def page():story.append(PageBreak())
def fmt(x):return f'{x:.3f}'
# Page 1
p('AN-NAJAH NATIONAL UNIVERSITY | COMPUTER ENGINEERING','BGSmall');story.append(Spacer(1,26))
p('BuildGuard AI','BGTitle')
p('Leakage-aware early failure-risk prediction for GitHub Actions workflow runs','BGHeading')
p('Data Mining &amp; Machine Learning | Semester project | 20 December 2026','BGSmall')
h('Abstract')
p('This project investigates whether information available when a CI workflow run is created can predict its eventual success or failure. We collected a fixed snapshot of 5,701 public GitHub Actions records from 12 repositories, retaining 2,919 eligible first-attempt push/pull-request runs with 20 candidate predictors. Six classical classifiers and two simple baselines were compared using chronological validation, training-only preprocessing and a repeated-commit purge. The validation-selected RBF SVM reached test ROC-AUC 0.742 and failure recall 0.757, but produced 206 false alerts and cost 376 illustrative units, versus 323 for the historical-rate baseline. The results support further research, not production adoption. A NumPy Gini tree and a local Flask interface complete the engineering prototype.')
h('Decision-support context')
p('Intended users: developers, QA engineers and DevOps teams. The decision is whether to prioritize early review of a new workflow; actual CI must run irrespective of the warning. Failure is positive (1) and success negative (0). A missed failure forfeits a possible early warning; a false alarm consumes review time. No claim is made that a warning prevents a failure or saves money.')
tab(['Core outcome','Observed value'],[['Eligible real workflow runs','2,919 (583 failed; 2,336 successful)'],['Input features','20 raw/engineered attributes'],['Fixed holdout','584 runs; 140 failures'],['Validated model','RBF SVM: C=1; balanced class weights'],['Status','Research prototype; no production integration']],[190,316])
p('Student name(s): to be completed by the student. This project was substantially AI-assisted; verify and complete the contribution declaration in docs/contributions.md.','BGSmall')
page()
# Page 2
title('1 | Problem, prior research and data source')
p('Remote CI can fail even when local tests pass because of environment differences, dependencies, integration behavior or infrastructure. Full checks may be slow. BuildGuard aims to estimate failure risk before those checks produce an outcome. It cannot recognize all one-line logical bugs from metadata alone.')
h('Related work and design implications')
tab(['Research / source','Implication for BuildGuard'],[['TravisTorrent [1]','Historical CI and Git metadata can be linked; older Travis CI job/build semantics differ from modern workflow runs.'],['BUILDFAST [2]','Historical outcomes are a meaningful predictive signal; compare against a history-based baseline.'],['GHALogs [3]','Modern workflow metadata are available for research; complete execution logs are unnecessary for pre-run prediction.'],['GADFPD [4]','Candidate mixed archival/modern data; listed CSV download returned HTTP 403 in this workspace.'],['Temporal leakage study [5]','Exclude any feature generated by the current run after prediction time.']],[153,353])
h('Data acquisition and scope')
p('Public GitHub REST API [6], list workflow runs for a repository; up to five pages of 100 latest records per repository. Snapshot includes pallets/flask, pytest-dev/pytest, pandas-dev/pandas, numpy/numpy, scikit-learn/scikit-learn, django/django, fastapi/fastapi, psf/requests, python/cpython, pallets/jinja, pydantic/pydantic and encode/httpx. The manifest records every requested URL, counts, retrieval timestamp and SHA-256; no tokens, raw commit messages or author details are saved.')
p('The latest-page sampling approach is convenient and auditable, but not a random sample of all software repositories. Most validation and test observations are concentrated in a very short recent time window. Repository activity and workflow types vary, and some historical records are outside the sampling window. Do not infer universal performance from these results.')
h('Research questions')
p('RQ1: How well do classical classifiers rank and identify failed runs?<br/>RQ2: Do historical and metadata feature groups add predictive value?<br/>RQ3: How sensitive are predictions to preprocessing, complexity, missing inputs and distribution changes? Actual code-diff/AST enrichment is deferred because it was not present in the acquired records.')
page()
# Page 3
title('2 | Data understanding and leakage controls')
tab(['Stage','Records / decision'],[['Raw API snapshot','5,701 rows, 20 raw fields; 0 duplicate repository/run IDs'],['Historical context pool','4,516 eligible completed first-attempt success/failure runs (all events)'],['Prediction population','2,919 completed first-attempt push/pull_request success/failure runs; 67 distinct repo/workflow pairs'],['Raw outcome exclusions','Skipped, cancelled, startup_failure, action_required, missing; reruns excluded'],['Eligible class balance','583 failures (19.97%); 2,336 successes (80.03%)']],[172,334])
img('class_distribution.png',360,180)
h('Missing values, outliers and feature availability')
p('640 eligible rows lack prior workflow rates/last status/elapsed time; 568 lack prior repository rates; 81 lack head repository identity; three have invalid commit age. Keep missingness as a signal using training-fold median imputation and indicators. Categories are imputed and one-hot encoded. Commit age spans about 0.0006 to 3,895 hours and run numbers up to 331,289, illustrating skew; retain legitimate observations rather than censor by outcome. The training-only outlier audit flags IQR extremes.')
p('History only incorporates an eligible outcome when its recorded updated_at is strictly earlier than the prediction cutoff created_at. This timestamp is a conservative availability proxy, not precise completion time. Exclude current status, conclusion, duration, logs, outcome-related timestamps, run and SHA IDs as model inputs. Workflow identity is used for history grouping, not one-hot memorization. Shared repository/commit pairs are purged across data splits. The full feature-by-feature audit appears in docs/data_dictionary.md.')
page()
# Page 4
title('3 | Methodology and implementation')
h('Fixed temporal partition')
rows=[]
for name,x in a['split'].items():rows.append([name.capitalize(),x['rows'],x['failures'],x['start'][:10]+' to '+x['end'][:10]])
tab(['Split','Rows','Failures','UTC date range'],rows,[95,66,75,270])
p('Initial split by ordered run creation time (60/20/20). Drop earlier records whose labels are not available by the next cutoff and purge earlier observations sharing repository/commit with later partitions. Total removed: '+str(a['purged_rows'])+'. Train-only expanding CV yields 3 folds, with training/validation sizes 167/337, 791/338 and 1,332/338. Historical labels observed during deployment-like validation/test streams can enter later history; no retraining on those labels.')
h('Model pipeline')
tab(['Model','What is learned / tuning'],[['Majority / history rate','Constant training prevalence; prior workflow failure rate with training prevalence fallback'],['KNN','Neighbor votes; k and weighting'],['Gaussian Naive Bayes','Class-conditional Gaussian distributions; variance smoothing'],['Logistic regression','Linear log odds; C and class weighting'],['Decision tree','Gini splits; depth, min leaf size'],['Random forest','100 randomized trees; depth, leaf size, class weights'],['RBF SVM','Nonlinear margin; C and class weighting']],[155,351])
p('Numeric median imputation (indicators), optional standardization, and categorical one-hot encoding are inside the sklearn pipeline, fitted separately in each training fold. GridSearchCV selects hyperparameters using average precision; code retains all 41 tried configurations with training and validation scores. The final model and cutoff are frozen using the validation set before held-out testing.')
h('Scratch Gini decision tree')
p('Gini impurity = 1 - p(0)^2 - p(1)^2. For each feature sort observations, evaluate candidate midpoints using cumulative class counts and select the maximum weighted impurity reduction. Stop at purity, depth 4 or minimum leaf size 5. Leaf score is its failure fraction. Same transformed train/validation arrays and parameters used in sklearn; measured agreement 100%, mean absolute score difference 0.000. The unit test verifies a hand-traceable sample.')
page()
# Page 5
title('4 | Controlled experiments')
h('Scaling and feature selection')
p('Use identical records and fixed tuned hyperparameters for each classifier. SelectKBest (ANOVA F-score) retains ten transformed features after imputation/encoding; trained only on training data. Feature-group ablation isolates information type, not algorithm choice. Values below are validation average precision (higher is better).')
pivot=c.pivot(index='model',columns='experiment',values='avg_precision')
tab(['Classifier','History','Metadata','All','Top 10','Raw / unscaled'],[[m,*[fmt(pivot.loc[m,k]) if k in pivot and pd.notna(pivot.loc[m,k]) else '-' for k in ['history_only','metadata_only','all','selected_10','all_unscaled']]] for m in pivot.index],[128,68,68,65,65,112])
p('Scaling improved AP for KNN (0.216 to 0.299) and SVM (0.233 to 0.421); large-range run numbers and message lengths otherwise dominate distances. Top-10 selection reduced SVM AP to 0.327; dropping history reduced it to 0.326, and dropping metadata to 0.286. Additional features did not always help: Naive Bayes metadata alone slightly exceeded all features. The original proposed code-aware ablation was not performed because no diff/AST data were collected.')
h('Underfitting and overfitting')
img('tree_complexity.png',420,210)
p('At a 0.5 score threshold, depth 1 and 2 had zero failure-class F1 on train/validation (underfitting minority class); unlimited depth fit training perfectly (F1=1.000), while validation F1 fell to 0.154. KNN k=1 similarly achieved train F1=1.000 versus validation F1=0.368, while k=151 yielded zero on both. We report unsuccessful configurations, not just winners.')
page()
# Page 6
title('5 | Validation selection and final holdout')
p('Decision cost = 5 x FN + 1 x FP (illustrative review units; not measured monetary savings). Candidate thresholds evaluated only on validation; compare cost, then AP. SVM selected at 0.473584 on its sigmoid-rescaled decision score. SVM scores are not calibrated probabilities.')
tab(['Model','Val AP','Val F1','Val cost','Test AUC','Test AP','Test cost'],[[r.model,fmt(r.avg_precision),fmt(r.f1),int(r.cost),fmt(t.set_index('model').loc[r.model,'roc_auc']),fmt(t.set_index('model').loc[r.model,'avg_precision']),int(t.set_index('model').loc[r.model,'cost'])] for r in v.itertuples()],[130,61,60,60,65,65,65])
h('Final test classification measures')
tab(['Model','Accuracy','Precision','Recall','F1','TP / FP / FN / TN'],[[r.model,fmt(r.accuracy),fmt(r.precision),fmt(r.recall),fmt(r.f1),f'{r.tp}/{r.fp}/{r.fn}/{r.tn}'] for r in t.itertuples()],[130,65,65,65,65,116])
p('The SVM caught 106 of 140 failures, missing 34; 206 of 312 review alerts were false. Majority achieved 76.0% accuracy but zero failure recall. Historical-rate baseline test cost 323 was lower than frozen SVM cost 376; decision tree test cost 259 was also lower. These post-selection observations are not a reason to switch models using the test set. A new time period is required to validate any revised policy.')
img('confusion.png',240,160)
page()
# Page 7
title('6 | Robustness, errors and practical value')
tab(['Scenario (test copies)','Precision','Recall','F1','AP','Cost'],[[r.scenario,fmt(r.precision),fmt(r.recall),fmt(r.f1),fmt(r.avg_precision),int(r.cost)] for r in rob.itertuples()],[190,62,62,62,65,65])
p('For missingness, independently blank 20% of each numeric column; for noise, multiply selected numeric features by 1 + Normal(0, 0.25), clipping to nonnegative. Introduce unseen branch/workflow categories; simulate cold start by removing history and zeroing counts. No model fitting or threshold tuning follows these tests. Missingness reduces AP substantially and raises alert burden. Novel categories happen to improve this one sample slightly; that does not establish robustness. The no-history scenario misses fewer failures at the expense of 320 false alerts.')
h('Failure-case diagnostics')
p('On the test subset for django/django (49 observations, both classes present), SVM failure F1 was 0; fastapi/fastapi also had F1=0 (10 rows). numpy/numpy performed better (182 rows, F1 0.621). These are per-repository diagnostics, not a statistically stable unseen-repository experiment. The snapshot is biased toward active projects and some groups have small samples.')
h('Interpretation and cost')
p('The operational objective is early useful feedback, not accuracy alone. A score does not identify the root cause, distinguish a single logical operator bug or guarantee the build outcome. Static analysis and tests remain essential. Current run labels include code-related and environment-related failures but are not cause-labeled. A meaningful deployment study must compare prediction lead time with actual CI completion, validate alert costs with developers, and collect prospective feature snapshots. We did not measure end-to-end lead time or real reductions in CI expenditure.')
h('Next research steps')
p('Collect a broader fixed-duration dataset with more balanced project coverage, evaluate genuinely held-out repositories and then a prospective time period, extract Git diff and AST features from immutable commit pairs, compare metadata-only and code-aware models on the same eligible rows, calibrate scores, and examine cost-sensitive abstention. Require validation gates before any MLOps retraining/deployment.')
page()
# Page 8
title('7 | Application, reproducibility and conclusions')
h('Working interface')
p('Local Flask dashboard supports unseen single-row feature vectors, batch CSV and JSON prediction endpoint. The serialized pipeline validates/transforms inputs and displays an uncalibrated risk score plus review recommendation. A missing-input count is shown. Feature extraction is offline from the bundled data; live GitHub webhooks and actual pre-push integration are future work. Run python app.py and open http://127.0.0.1:5000.')
h('Reproducibility / deliverables')
tab(['Artifact','Purpose'],[['data/raw/github_runs.csv + manifest','Fixed source snapshot, source URLs, hash'],['src/data.py / src/train.py / src/scratch_tree.py','Reproducible preparation, experiments, scratch algorithm'],['results/*.csv and *.json','Split, tuning, ablation, robustness, final metrics and predictions'],['models/buildguard.joblib; app.py','Frozen selected ML model and working Flask interface'],['tests/; .github/workflows/ci.yml','Local tests and CI configuration'],['docs/; README.md; Git history','Data dictionary, decision/experiment logs, contribution disclosure']],[217,289])
p('Run python -m pip install -r requirements.txt in Python 3.12; then python -m src.train and python -m pytest -q. Fixed seed 42 and version-pinned dependencies provided. Three local tests passed. Model selection result is not proof of operational value; the lower-cost test baseline is a critical limitation. Do not replace model or tune threshold from this holdout.')
h('References')
for ref in ['[1] Beller, Gousios and Zaidman (2017), TravisTorrent. IEEE MSR. https://ieeexplore.ieee.org/document/7962393/','[2] BUILDFAST (2020), History-aware build outcome prediction. IEEE ASE. https://ieeexplore.ieee.org/document/9286064/','[3] Moriconi et al. (2025), GHALogs. MSR. https://doi.org/10.5281/zenodo.10154920','[4] Faruna and Sanusi (2026), GADFPD v1. https://doi.org/10.17632/mggwn7rj9f.1','[5] Temporal data leakage in ML-based build prediction (2026), PLOS ONE. https://doi.org/10.1371/journal.pone.0340167','[6] GitHub REST API workflow runs. https://docs.github.com/en/rest/actions/workflow-runs']:p(ref,'BGSmall')
p('AI assistance: substantial implementation, data analysis and drafting. The student must independently verify and defend every result, and truthfully complete the contribution statement.','BGSmall')
def footer(canvas,doc):
    w,h=A4;canvas.setStrokeColor(colors.HexColor('#b5cdd0'));canvas.line(44,40,w-44,40);canvas.setFont('Helvetica',8);canvas.setFillColor(colors.HexColor('#45636c'));canvas.drawString(44,27,'BUILDGUARD AI  |  Technical report  |  December 2026');canvas.drawRightString(w-44,27,str(doc.page))
out=ROOT/'reports/BuildGuard_Technical_Report.pdf';out.parent.mkdir(exist_ok=True)
SimpleDocTemplate(str(out),pagesize=A4,rightMargin=44,leftMargin=44,topMargin=42,bottomMargin=52).build(story,onFirstPage=footer,onLaterPages=footer)
print(out)
