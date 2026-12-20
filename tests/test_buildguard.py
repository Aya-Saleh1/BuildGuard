import numpy as np
import pandas as pd
from sklearn.tree import DecisionTreeClassifier
from src.scratch_tree import GiniTree
from src.data import prepare,split,FEATURES
def test_scratch_tree():
    X=np.array([[0,1],[1,1],[2,0],[3,0],[4,1],[5,1]],float);y=np.array([0,0,0,1,1,1])
    s=GiniTree(2,1).fit(X,y);l=DecisionTreeClassifier(max_depth=2,min_samples_leaf=1,criterion='gini',random_state=42).fit(X,y)
    np.testing.assert_array_equal(s.predict(X),l.predict(X));np.testing.assert_allclose(s.predict_proba(X),l.predict_proba(X))
def test_temporal_split():
    d,a=prepare();assert len(d)>=2000 and len(FEATURES)>=10
    tr,va,te=split(d)
    assert tr.label_available_at.max()<va.created_at.min()
    assert va.label_available_at.max()<te.created_at.min()
    gs=[set(zip(x.repository,x.head_sha)) for x in (tr,va,te)]
    assert not (gs[0]&gs[1] or gs[0]&gs[2] or gs[1]&gs[2])
    assert 'conclusion' not in FEATURES and 'updated_at' not in FEATURES
def test_app():
    from app import app,DEFAULTS
    client=app.test_client()
    assert client.get('/').status_code==200
    assert client.get('/example').status_code==200
    r=client.post('/api/predict',json=DEFAULTS)
    assert r.status_code==200 and 0<=r.json[0]['failure_risk_score']<=1
    assert client.post('/api/predict',json={'wrong':1}).status_code==400
    assert client.post('/predict',data=DEFAULTS).status_code==200
