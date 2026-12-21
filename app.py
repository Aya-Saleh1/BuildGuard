"""BuildGuard local Flask dashboard. Start with python app.py."""
from pathlib import Path
import io, json
import pandas as pd
import numpy as np
import joblib
from flask import Flask, render_template,request,jsonify,Response
from src.data import FEATURES,NUM,CAT
from src.train import score
ROOT=Path(__file__).resolve().parent
app=Flask(__name__)
app.config['MAX_CONTENT_LENGTH']=2*1024*1024
BUNDLE=joblib.load(ROOT/'models/buildguard.joblib')
DEFAULTS=pd.read_csv(ROOT/'data/processed/example_inputs.csv').iloc[0].replace({np.nan:''}).to_dict()
CATEGORIES={'event':['push','pull_request'],'branch_kind':['mainline','release_like','dependency_bot','other'],'workflow_kind':['test','build','quality','security','docs','delivery','ci','other']}
LABELS=['Earlier runs','Earlier failures','Last result','Trigger','Branch type','Workflow type','From a fork?','Commit message word count','Hour (UTC, 0–23)','Day (UTC)']
OPTIONS={key:[(x,x.replace('_',' ').title()) for x in vals] for key,vals in CATEGORIES.items()}
OPTIONS.update(last_failed=[('','Unknown / first run'),(0,'Success'),(1,'Failure')],is_fork=[('','Unknown'),(0,'No'),(1,'Yes')],weekday=list(enumerate('Monday Tuesday Wednesday Thursday Friday Saturday Sunday'.split())))
@app.context_processor
def controls():
    return dict(labels=dict(zip(FEATURES,LABELS)),options=OPTIONS,models=list(BUNDLE['models']),chosen=request.form.get('model',BUNDLE['best_ml']))
def validated(frame):
    absent=set(FEATURES)-set(frame.columns)
    if absent:raise ValueError('Missing fields: '+', '.join(sorted(absent)))
    f=frame[FEATURES].copy()
    if not 0<len(f)<=10000:raise ValueError('Provide 1–10,000 rows.')
    for c in NUM:
        f[c]=f[c].replace('',np.nan)
        z=pd.to_numeric(f[c],errors='coerce')
        if (f[c].notna() & z.isna()).any() or np.isinf(z).any():raise ValueError(f'{c} requires a finite number or blank.')
        if ((z.dropna()%1!=0)|(z.dropna()<0)).any(): raise ValueError(f'{c} requires a nonnegative whole number.')
        limit={'weekday':6,'hour':23,'last_failed':1,'is_fork':1}.get(c)
        if limit is not None and (z>limit).any(): raise ValueError(f'{c} must be at most {limit}.')
        f[c]=z
    if (f.prior_failures>f.prior_runs).any(): raise ValueError('Failures cannot exceed earlier runs.')
    if ((f.last_failed.eq(1)&f.prior_failures.eq(0))|(f.last_failed.eq(0)&f.prior_failures.eq(f.prior_runs))|(f.prior_runs.eq(0)&f.last_failed.notna())).any(): raise ValueError('Check last result against earlier runs and failures. Choose Unknown for a first run.')
    for c in CAT:f[c]=f[c].replace('',np.nan).astype(object)
    return f
def predictions(f, name=None):
    x=validated(f)
    name=name or BUNDLE['best_ml']
    if name not in BUNDLE['models']: raise ValueError('Unknown classifier')
    scores=score(BUNDLE['models'][name],x)
    cutoff=BUNDLE['thresholds'][name]
    fail=scores>=cutoff
    return pd.DataFrame(dict(model=name,predicted_class=fail.astype(int),prediction=np.where(fail,'Failure','Success'),failure_risk_score=scores,threshold=cutoff,missing_fields=x.isna().sum(axis=1).to_numpy()))
@app.get('/')
def index():
    return render_template('index.html',features=FEATURES,defaults=DEFAULTS,categories=CATEGORIES,model=BUNDLE['best_ml'],threshold=BUNDLE['threshold'],overall=BUNDLE['best_overall_validation'],metrics=pd.read_csv(ROOT/'results/test_metrics.csv').to_dict('records'),result=None,error=None)
@app.post('/predict')
def predict():
    try:
        vals={c:request.form.get(c,'') for c in FEATURES};res=predictions(pd.DataFrame([vals]),request.form.get('model')).iloc[0].to_dict();err=None
    except (ValueError,TypeError) as e: res=None;err=str(e)
    return render_template('index.html',features=FEATURES,defaults=vals,categories=CATEGORIES,model=BUNDLE['best_ml'],threshold=BUNDLE['threshold'],overall=BUNDLE['best_overall_validation'],metrics=pd.read_csv(ROOT/'results/test_metrics.csv').to_dict('records'),result=res,error=err)
@app.post('/api/predict')
def api():
    try:
        data=request.get_json();rows=data if isinstance(data,list) else [data];return jsonify(predictions(pd.DataFrame(rows),request.args.get('model')).to_dict('records'))
    except (ValueError,TypeError) as e:return jsonify(error=str(e)),400
@app.post('/batch')
def batch():
    try:
        file=request.files['csv']; frame=pd.read_csv(file);res=predictions(frame,request.form.get("model"))
        return Response(pd.concat([frame.reset_index(drop=True),res],axis=1).to_csv(index=False),mimetype='text/csv',headers={'Content-Disposition':'attachment; filename=buildguard_predictions.csv'})
    except (ValueError,KeyError,TypeError) as e:return str(e),400
@app.get('/example')
def example():return Response((ROOT/'data/processed/example_inputs.csv').read_text(),mimetype='text/csv',headers={'Content-Disposition':'attachment; filename=example_inputs.csv'})
if __name__=='__main__':app.run(host='127.0.0.1',port=5000,debug=False)
