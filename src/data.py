"""Point-in-time feature extraction and deterministic temporal holdout."""
from pathlib import Path
import json, heapq, math
from collections import defaultdict,deque
import pandas as pd
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
HISTORY=['prior_runs','prior_failures','last_failed']
METADATA=['event','branch_kind','workflow_kind','is_fork','message_words','hour','weekday']
FEATURES=HISTORY+METADATA
CAT=['event','branch_kind','workflow_kind']
NUM=[c for c in FEATURES if c not in CAT]
LABEL={'success':0,'failure':1}
def branch_kind(x):
    s=str(x).lower()
    if s in ('main','master','trunk','develop','dev'): return 'mainline'
    if s.startswith(('release','stable','v')): return 'release_like'
    if s.startswith(('dependabot','renovate')): return 'dependency_bot'
    return 'other'
def workflow_kind(x):
    s=str(x).lower()
    # Broad functional categories, not specific workflow/repository IDs.
    for kind,words in [('test',('test','pytest','unittest')),('build',('build','compile','wheel')),('quality',('lint','format','check','type','quality')),('security',('security','scan','codeql')),('docs',('doc','sphinx')),('delivery',('release','publish','deploy')),('ci',('ci','continuous'))]:
        if any(w in s for w in words): return kind
    return 'other'
def prepare(raw_path=ROOT/'data/raw/github_runs.csv'):
    raw=pd.read_csv(raw_path,low_memory=False)
    audit={'raw_rows':len(raw),'raw_columns':list(raw.columns),'raw_missing':raw.isna().sum().to_dict(),'raw_conclusions':raw.conclusion.value_counts(dropna=False).rename(index={np.nan:'missing'}).to_dict(),'duplicate_run_ids':int(raw.duplicated(['repository','run_id']).sum())}
    raw=raw.drop_duplicates(['repository','run_id']).copy()
    for c in ['created_at','updated_at','commit_timestamp']: raw[c]=pd.to_datetime(raw[c],utc=True,errors='coerce')
    valid=raw.created_at.notna() & raw.updated_at.notna() & (raw.updated_at>=raw.created_at) & raw.conclusion.isin(LABEL) & raw.status.eq('completed') & raw.attempt.eq(1) & raw.head_sha.notna() & raw.workflow_id.notna()
    d=raw.loc[valid].sort_values(['created_at','run_id']).copy()
    # Use all eligible completed outcomes as historical stream, including scheduled runs.
    # A previous run only enters state once its updated_at timestamp is strictly earlier.
    pending=[]; wmem={}; rows=[]
    for r in d.itertuples(index=False):
        t=r.created_at
        while pending and pending[0][0]<t:
            end,_,repo,wid,y=heapq.heappop(pending)
            count, failures, _ = wmem.get((repo,wid),(0,0,np.nan))
            wmem[repo,wid] = (count+1, failures+y, y)
        y=LABEL[r.conclusion]
        if r.event in ('push','pull_request'):
            history=wmem.get((r.repository,r.workflow_id),(0,0,np.nan))
            kind=workflow_kind(str(r.workflow_name)+' '+str(r.workflow_path))
            vals=list(history)+[r.event,branch_kind(r.head_branch),kind,r.is_fork,r.message_words,t.hour,t.dayofweek]
            rows.append(dict(repository=r.repository,run_id=r.run_id,workflow_id=r.workflow_id,head_sha=r.head_sha,created_at=t,label_available_at=r.updated_at,y=y,**dict(zip(FEATURES,vals))))
        heapq.heappush(pending,(r.updated_at,r.run_id,r.repository,r.workflow_id,y))
    out=pd.DataFrame(rows)
    if len(out)<2000:raise ValueError(f'Only {len(out)} eligible observations; collect more.')
    audit.update(history_pool_rows=len(d),eligible_rows=len(out),repository_count=int(out.repository.nunique()),workflow_count=int(out[['repository','workflow_id']].drop_duplicates().shape[0]),failure_count=int(out.y.sum()),feature_missing=out[FEATURES].isna().sum().to_dict(),feature_count=len(FEATURES))
    return out,audit
def purge_before(a,b):
    keys=set(zip(b.repository,b.head_sha))
    return a.loc[~pd.Series(list(zip(a.repository,a.head_sha)),index=a.index).isin(keys)].copy()
def split(d):
    d=d.sort_values(['created_at','run_id']).reset_index(drop=True)
    t1=d.created_at.iloc[int(.60*len(d))]; t2=d.created_at.iloc[int(.80*len(d))]
    # Labels of train/validation must be known before the next prediction period.
    tr=d[(d.created_at<t1)&(d.label_available_at<t1)].copy()
    va=d[(d.created_at>=t1)&(d.created_at<t2)&(d.label_available_at<t2)].copy()
    te=d[d.created_at>=t2].copy()
    va=purge_before(va,te);tr=purge_before(purge_before(tr,va),te)
    for x in (tr,va,te):
        if x.y.nunique()!=2:raise ValueError('Split has only one class.')
    return tr,va,te
def cv_indices(d):
    n=len(d); boundaries=[int(n*f) for f in (.40,.60,.80,1.0)]
    for i in range(3):
        cut=d.created_at.iloc[boundaries[i]]
        v=d.iloc[boundaries[i]:boundaries[i+1]]
        t=purge_before(d.iloc[:boundaries[i]].loc[lambda x:x.label_available_at<cut],v)
        # Index positions are needed, not original index values.
        if t.y.nunique()==2 and v.y.nunique()==2: yield d.index.get_indexer(t.index),d.index.get_indexer(v.index)
