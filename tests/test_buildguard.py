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

def test_six_models_and_csv():
    from app import app, BUNDLE, DEFAULTS
    import io
    client=app.test_client()
    assert len(BUNDLE['models'])==6
    for name in BUNDLE['models']:
        r=client.post('/api/predict',query_string={'model':name},json=DEFAULTS).get_json()[0]
        assert r['model']==name
        assert r['predicted_class']==int(r['failure_risk_score']>=r['threshold'])
        assert r['prediction']==['Success','Failure'][r['predicted_class']]
        page=client.post('/predict',data=dict(DEFAULTS,model=name))
        assert ('Class '+str(r['predicted_class'])).encode() in page.data
    csv=client.post('/batch',data={'csv':(io.BytesIO(client.get('/example').data),'sample.csv')})
    assert csv.status_code==200 and b'predicted_class' in csv.data
    assert client.post('/api/predict',json=dict(DEFAULTS,prior_failures=99999)).status_code==400

def test_replay():
    from app import predictions,ROOT
    data=pd.read_csv(ROOT/'results/test_manifest.csv')
    expected=pd.read_csv(ROOT/'results/test_predictions.csv')
    assert set(expected.prediction)=={0,1}
    np.testing.assert_array_equal(predictions(data).predicted_class,expected.prediction)
