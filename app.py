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
RATES={'workflow_failure_rate','workflow_recent_failure_rate','workflow_previous_failed','repo_failure_rate','repo_recent_failure_rate'}
def validated(frame):
    absent=set(FEATURES)-set(frame.columns)
    if absent:raise ValueError('Missing fields: '+', '.join(sorted(absent)))
    f=frame[FEATURES].copy()
    if not 0<len(f)<=10000:raise ValueError('Provide 1–10,000 rows.')
    for c in NUM:
        f[c]=f[c].replace('',np.nan)
        z=pd.to_numeric(f[c],errors='coerce')
        if (f[c].notna() & z.isna()).any() or np.isinf(z).any():raise ValueError(f'{c} requires a finite number or blank.')
        if c in RATES and ((z<0)|(z>1)).any():raise ValueError(f'{c} must be 0–1.')
        if c in ('hour_sin','hour_cos') and ((z<-1)|(z>1)).any():raise ValueError(f'{c} must be -1 to 1.')
        if c=='weekday' and ((z<0)|(z>6)).any():raise ValueError('weekday must be 0–6.')
        if c not in ['hour_sin','hour_cos'] and (z<0).any():raise ValueError(f'{c} cannot be negative.')
        if c in ['is_fork','workflow_previous_failed'] and (~z.dropna().isin([0,1])).any():raise ValueError(f'{c} must be 0 or 1.')
        f[c]=z
    for c in CAT:f[c]=f[c].replace('',np.nan).astype(object)
    return f
def predictions(f):
    x=validated(f); s=score(BUNDLE['pipeline'],x); threshold=BUNDLE['threshold']
    return pd.DataFrame({'failure_risk_score':s,'prediction':np.where(s>=threshold,'Review recommended','Routine checks'),'missing_fields':x.isna().sum(axis=1).to_numpy()})
@app.get('/')
def index():
    return render_template('index.html',features=FEATURES,defaults=DEFAULTS,categories=CATEGORIES,model=BUNDLE['best_ml'],threshold=BUNDLE['threshold'],overall=BUNDLE['best_overall_validation'],metrics=pd.read_csv(ROOT/'results/test_metrics.csv').to_dict('records'),result=None,error=None)
@app.post('/predict')
def predict():
    try:
        vals={c:request.form.get(c,'') for c in FEATURES};res=predictions(pd.DataFrame([vals])).iloc[0].to_dict();err=None
    except (ValueError,TypeError) as e: res=None;err=str(e)
    return render_template('index.html',features=FEATURES,defaults=vals,categories=CATEGORIES,model=BUNDLE['best_ml'],threshold=BUNDLE['threshold'],overall=BUNDLE['best_overall_validation'],metrics=pd.read_csv(ROOT/'results/test_metrics.csv').to_dict('records'),result=res,error=err)
@app.post('/api/predict')
def api():
    try:
        data=request.get_json();rows=data if isinstance(data,list) else [data];return jsonify(predictions(pd.DataFrame(rows)).to_dict('records'))
    except (ValueError,TypeError) as e:return jsonify(error=str(e)),400
@app.post('/batch')
def batch():
    try:
        file=request.files['csv']; frame=pd.read_csv(file);res=predictions(frame)
        return Response(pd.concat([frame.reset_index(drop=True),res],axis=1).to_csv(index=False),mimetype='text/csv',headers={'Content-Disposition':'attachment; filename=buildguard_predictions.csv'})
    except (ValueError,KeyError,TypeError) as e:return str(e),400
@app.get('/example')
def example():return Response((ROOT/'data/processed/example_inputs.csv').read_text(),mimetype='text/csv',headers={'Content-Disposition':'attachment; filename=example_inputs.csv'})
if __name__=='__main__':app.run(host='127.0.0.1',port=5000,debug=False)
