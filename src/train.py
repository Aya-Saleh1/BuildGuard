"""Train, tune and evaluate all models. Run: python -m src.train."""
import json, time, warnings, sys, hashlib
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import OneHotEncoder,StandardScaler
from sklearn.pipeline import Pipeline
from sklearn.feature_selection import SelectKBest,f_classif
from sklearn.model_selection import GridSearchCV
from sklearn.dummy import DummyClassifier
from sklearn.neighbors import KNeighborsClassifier
from sklearn.naive_bayes import GaussianNB
from sklearn.linear_model import LogisticRegression
from sklearn.tree import DecisionTreeClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.svm import SVC
from sklearn.metrics import precision_score,recall_score,f1_score,accuracy_score,roc_auc_score,average_precision_score,confusion_matrix
import sklearn,joblib
from .data import ROOT,FEATURES,HISTORY,METADATA,CAT,NUM,prepare,split,cv_indices
from .scratch_tree import GiniTree
SEED=42; COST_FN=5; COST_FP=1
OUT=ROOT/'results'; MODELS=ROOT/'models'
def preprocessor(features,scale=True):
    nums=[c for c in features if c in NUM];cats=[c for c in features if c in CAT]
    numpipe=[('impute',SimpleImputer(strategy='median',add_indicator=True,keep_empty_features=True))]
    if scale:numpipe.append(('scale',StandardScaler()))
    return ColumnTransformer([('num',Pipeline(numpipe),nums),('cat',Pipeline([('impute',SimpleImputer(strategy='most_frequent')),('encode',OneHotEncoder(handle_unknown='ignore',sparse_output=False))]),cats)])
def configs():
    return {
      'KNN':(KNeighborsClassifier(),{'model__n_neighbors':[3,11,31],'model__weights':['uniform','distance']}),
      'Naive Bayes':(GaussianNB(),{'model__var_smoothing':[1e-9,1e-6,.001]}),
      'Logistic Regression':(LogisticRegression(max_iter=1500,random_state=SEED),{'model__C':[.05,.5,5],'model__class_weight':[None,'balanced']}),
      'Decision Tree':(DecisionTreeClassifier(random_state=SEED),{'model__max_depth':[2,5,12,None],'model__min_samples_leaf':[5,20]}),
      'Random Forest':(RandomForestClassifier(n_estimators=100,random_state=SEED,n_jobs=1),{'model__max_depth':[4,10,None],'model__min_samples_leaf':[3,15],'model__class_weight':[None,'balanced']}),
      'SVM':(SVC(kernel='rbf',random_state=SEED),{'model__C':[.1,1,10],'model__class_weight':[None,'balanced']})
    }
def pipeline(name,features=FEATURES,scale=True,selected=False,params=None):
    m=configs()[name][0];steps=[('preprocess',preprocessor(features,scale))]
    if selected:steps.append(('select',SelectKBest(f_classif,k=10)))
    steps.append(('model',m));p=Pipeline(steps)
    if params:p.set_params(**params)
    return p
def score(model,x):
    if hasattr(model,'predict_proba'):return model.predict_proba(x)[:,1]
    # Monotonic rescaling ONLY; not probability calibration.
    return 1/(1+np.exp(-np.clip(model.decision_function(x),-35,35)))
def metrics(y,s,t=.5):
    pred=(s>=t).astype(int);tn,fp,fn,tp=confusion_matrix(y,pred,labels=[0,1]).ravel()
    return dict(accuracy=accuracy_score(y,pred),precision=precision_score(y,pred,zero_division=0),recall=recall_score(y,pred,zero_division=0),f1=f1_score(y,pred,zero_division=0),roc_auc=roc_auc_score(y,s),avg_precision=average_precision_score(y,s),tn=int(tn),fp=int(fp),fn=int(fn),tp=int(tp),cost=int(COST_FN*fn+COST_FP*fp),threshold=float(t))
def choose(y,s):
    ts=np.unique(np.r_[0,s,1+1e-9]);vals=[]
    for t in ts:
        pred=s>=t; fn=((y==1)&~pred).sum();fp=((y==0)&pred).sum()
        vals.append((COST_FN*fn+COST_FP*fp,fp+fn,-t,t))
    return float(min(vals)[-1])
def save(df,name):df.to_csv(OUT/name,index=False)
def main():
    warnings.filterwarnings('ignore',category=RuntimeWarning)
    warnings.filterwarnings('ignore',message='Features .* are constant')
    OUT.mkdir(exist_ok=True);MODELS.mkdir(exist_ok=True)
    d,a=prepare();tr,va,te=split(d);tr=tr.reset_index(drop=True)
    a['split']={n:{'rows':len(x),'failures':int(x.y.sum()),'repositories':int(x.repository.nunique()),'start':str(x.created_at.min()),'end':str(x.created_at.max())} for n,x in [('train',tr),('validation',va),('test',te)]}
    a['purged_rows']=len(d)-len(tr)-len(va)-len(te)
    a['raw_sha256']=hashlib.sha256((ROOT/'data/raw/github_runs.csv').read_bytes()).hexdigest()
    a['versions']={'python':sys.version.split()[0],'sklearn':sklearn.__version__,'pandas':pd.__version__,'numpy':np.__version__}
    a['numeric_summary']=d[NUM].describe(percentiles=[.01,.5,.95,.99]).replace({np.nan:None}).to_dict()
    outlier_rows=[]
    for name in NUM:
        col=tr[name]
        q1,q3=col.quantile([.25,.75]);iqr=q3-q1;lo=q1-1.5*iqr;hi=q3+1.5*iqr
        outlier_rows.append(dict(feature=name,min=col.min(),p01=col.quantile(.01),median=col.median(),
            p99=col.quantile(.99),max=col.max(),iqr_lower=lo,iqr_upper=hi,
            flagged=int(((col<lo)|(col>hi)).sum()),missing=int(col.isna().sum())))
    save(pd.DataFrame(outlier_rows),'outlier_audit.csv')
    (OUT/'audit.json').write_text(json.dumps(a,indent=2,default=str))
    for name,x in [('train',tr),('validation',va),('test',te)]:x.assign(split=name).to_csv(OUT/f'{name}_manifest.csv',index=False)
    cv=list(cv_indices(tr));print('CV fold sizes:',[(len(x),len(y)) for x,y in cv],flush=True)
    params={};models={};searchlog=[];validation=[];start=time.time()
    for name,(_,grid) in configs().items():
        print('Tuning',name,flush=True)
        g=GridSearchCV(pipeline(name),grid,scoring='average_precision',cv=cv,return_train_score=True,n_jobs=1,error_score='raise')
        g.fit(tr[FEATURES],tr.y);params[name]=g.best_params_;models[name]=g.best_estimator_
        for j,p in enumerate(g.cv_results_['params']):
            searchlog.append(dict(model=name,params=json.dumps(p),train_ap=g.cv_results_['mean_train_score'][j],validation_ap=g.cv_results_['mean_test_score'][j],std_validation_ap=g.cv_results_['std_test_score'][j],rank=g.cv_results_['rank_test_score'][j],fit_seconds=g.cv_results_['mean_fit_time'][j]))
        s=score(models[name],va[FEATURES]);t=choose(va.y.to_numpy(),s)
        validation.append(dict(model=name,**metrics(va.y,s,t),cv_ap=g.best_score_))
    save(pd.DataFrame(searchlog),'tuning_log.csv')
    # Baselines: majority score / past workflow rate with training prevalence fallback.
    prevalence=float(tr.y.mean())
    def base(name,x):
        if name=='Majority':return np.full(len(x),prevalence)
        return (x.prior_failures/x.prior_runs.replace(0,np.nan)).fillna(prevalence).to_numpy()
    for name in ['Majority','Historical rate']:
        s=base(name,va);t=.5 if name=='Majority' else choose(va.y.to_numpy(),s)
        validation.append(dict(model=name,**metrics(va.y,s,t),cv_ap=np.nan))
    vdf=pd.DataFrame(validation);save(vdf,'validation_metrics.csv')
    # Selection exclusively on validation: cost, then AP, then name.
    winner=vdf.sort_values(['cost','avg_precision','model'],ascending=[True,False,True]).iloc[0]
    # Also select best ML even if baseline wins, report honestly.
    mlwinner=vdf[vdf.model.isin(models)].sort_values(['cost','avg_precision','model'],ascending=[True,False,True]).iloc[0]
    modelname=str(mlwinner.model);chosen=models[modelname];threshold=float(mlwinner.threshold)
    # Controlled ablations and raw/scaled comparison, same rows and params, validation only.
    experiments=[]
    for name in models:
        for group,fs,scale,sel in [('history_only',HISTORY,True,False),('metadata_only',METADATA,True,False),('all',FEATURES,True,False),('selected_10',FEATURES,True,True)]+([('all_unscaled',FEATURES,False,False)] if name in ['KNN','SVM'] else []):
            p=pipeline(name,fs,scale,sel,params[name]);p.fit(tr[fs],tr.y);s=score(p,va[fs])
            experiments.append(dict(model=name,experiment=group,input_features=len(fs),**metrics(va.y,s,.5)))
    save(pd.DataFrame(experiments),'controlled_experiments.csv')
    curves=[]
    for name,key,values in [('KNN','model__n_neighbors',[1,3,11,31,75,151]),('Decision Tree','model__max_depth',[1,2,4,8,16,None])]:
        for value in values:
            p=pipeline(name,params={key:value});p.fit(tr[FEATURES],tr.y)
            curves.append(dict(model=name,parameter=key,value=str(value),train_f1=metrics(tr.y,score(p,tr[FEATURES]))['f1'],validation_f1=metrics(va.y,score(p,va[FEATURES]))['f1']))
    save(pd.DataFrame(curves),'complexity_curves.csv')
    # Scratch CART on the exact same transformed inputs, matching Gini/depth/leaf.
    prep=preprocessor(FEATURES);xt=prep.fit_transform(tr[FEATURES]);xv=prep.transform(va[FEATURES])
    scratch=GiniTree(4,5).fit(xt,tr.y)
    lib=DecisionTreeClassifier(criterion='gini',max_depth=4,min_samples_leaf=5,random_state=SEED).fit(xt,tr.y)
    scratch_s=scratch.predict_proba(xv)[:,1];lib_s=lib.predict_proba(xv)[:,1]
    scratch_result={'agreement':float(np.mean(scratch.predict(xv)==lib.predict(xv))),'mean_absolute_score_difference':float(np.mean(abs(scratch_s-lib_s))),'scratch':metrics(va.y,scratch_s),'sklearn':metrics(va.y,lib_s)}
    (OUT/'scratch_verification.json').write_text(json.dumps(scratch_result,indent=2))
    # Freeze before test evaluation.
    frozen={'best_overall_validation':str(winner.model),'best_ml':modelname,'threshold':threshold,'params':params,'features':FEATURES,'cost_fn':COST_FN,'cost_fp':COST_FP,'seed':SEED,'prevalence':prevalence,'score_note':'Uncalibrated score, not reliable probability. SVM decision scores are sigmoid-rescaled.'}
    (OUT/'frozen_selection.json').write_text(json.dumps(frozen,indent=2))
    joblib.dump({'models':models,'thresholds':dict(zip(vdf.model,vdf.threshold)),'pipeline':chosen,**frozen},MODELS/'buildguard.joblib')
    tests=[];predrows=[]
    for name in vdf.model:
        t=float(vdf.loc[vdf.model==name,'threshold'].iloc[0]);s=score(models[name],te[FEATURES]) if name in models else base(name,te)
        tests.append(dict(model=name,**metrics(te.y,s,t)))
        if name==modelname:
            predrows=te[['repository','run_id','created_at','y']].copy();predrows['score']=s;predrows['prediction']=(s>=t).astype(int)
    tdf=pd.DataFrame(tests);save(tdf,'test_metrics.csv');save(predrows,'test_predictions.csv')
    # Fixed-model robustness on copies: missing history, numeric noise, category shift, cold-start.
    rng=np.random.default_rng(SEED);rob=[]
    variants={'clean':te[FEATURES].copy()}
    x=te[FEATURES].copy()
    for c in NUM:x.loc[rng.random(len(x))<.2,c]=np.nan
    variants['20% numeric missing']=x
    x=te[FEATURES].copy()
    for c in ['message_words','prior_runs']:
        x[c]=x[c]*(1+rng.normal(0,.25,len(x)));x[c]=x[c].clip(lower=0)
    x['prior_runs']=np.maximum(x.prior_runs.round(),x.prior_failures);x['message_words']=x.message_words.round()
    variants['25% multiplicative noise']=x
    x=te[FEATURES].copy(); x['workflow_kind']='unseen_category';x['branch_kind']='unseen_branch';variants['unseen categories']=x
    x=te[FEATURES].copy();x[HISTORY]=np.nan;x[['prior_runs','prior_failures']]=0;variants['cold start: no history']=x
    for name,x in variants.items():rob.append(dict(scenario=name,**metrics(te.y,score(chosen,x),threshold)))
    save(pd.DataFrame(rob),'robustness.csv')
    # Natural shift diagnostic by repository (not a held-out-repository claim).
    repo=[]
    for r,sub in te.groupby('repository'):
        if sub.y.nunique()==2:repo.append(dict(repository=r,rows=len(sub),**metrics(sub.y,score(chosen,sub[FEATURES]),threshold)))
    save(pd.DataFrame(repo),'repository_diagnostics.csv')
    # Example unseen feature rows for interface (no label, IDs or post-run details).
    te[FEATURES].head(10).to_csv(ROOT/'data/processed/example_inputs.csv',index=False)
    # Plots.
    plt.style.use('seaborn-v0_8-whitegrid')
    fig,ax=plt.subplots(figsize=(9,4));vv=vdf.sort_values('avg_precision');ax.barh(vv.model,vv.avg_precision,color='#247d88');ax.set(xlabel='Average precision (validation)',xlim=(0,1));fig.tight_layout();fig.savefig(OUT/'validation_ap.png',dpi=160);plt.close(fig)
    fig,ax=plt.subplots(figsize=(6,4));m=tests[[x['model'] for x in tests].index(modelname)];cm=np.array([[m['tn'],m['fp']],[m['fn'],m['tp']]]);ax.imshow(cm,cmap='Blues');ax.set_xticks([0,1],['Success','Failure']);ax.set_yticks([0,1],['Success','Failure']);ax.set(xlabel='Predicted',ylabel='Actual',title=modelname+' — test set')
    for i in range(2):
        for j in range(2): ax.text(j,i,str(cm[i,j]),ha='center',va='center',fontsize=18,color='white' if cm[i,j]>cm.max()/2 else '#172b40')
    fig.tight_layout();fig.savefig(OUT/'confusion.png',dpi=160);plt.close(fig)
    fig,ax=plt.subplots(figsize=(8,4));cd=pd.DataFrame(curves)
    for name,sub in cd.groupby('model'):
        if name=='Decision Tree':
            ax.plot(sub.value,sub.train_f1,'o-',label='Training');ax.plot(sub.value,sub.validation_f1,'o-',label='Validation')
    ax.set(xlabel='Tree maximum depth',ylabel='F1 at threshold 0.5',ylim=(0,1));ax.legend();fig.tight_layout();fig.savefig(OUT/'tree_complexity.png',dpi=160);plt.close(fig)
    fig,ax=plt.subplots(figsize=(8,4));counts=d.y.value_counts().sort_index();ax.bar(['Success','Failure'],counts.values,color=['#247d88','#c16b48']);ax.set_ylabel('Eligible runs')
    for i,v in enumerate(counts):ax.text(i,v,str(v),ha='center',va='bottom')
    fig.tight_layout();fig.savefig(OUT/'class_distribution.png',dpi=160);plt.close(fig)
    (OUT/'execution.json').write_text(json.dumps({'elapsed_seconds':time.time()-start,'cv_fold_sizes':[(len(x),len(y)) for x,y in cv]},indent=2))
    print(vdf[['model','avg_precision','f1','cost']].to_string(index=False));print('Selected:',modelname,threshold,'overall:',winner.model);print(tdf.to_string(index=False));print('Scratch',scratch_result)
if __name__=='__main__':main()
