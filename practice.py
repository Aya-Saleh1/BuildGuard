"""Edit K or THRESHOLD before running python practice.py."""
from src.train import pipeline,metrics,score
from src.data import ROOT,FEATURES
import pandas as pd
K=11
THRESHOLD=0.5
train=pd.read_csv(ROOT/'results/train_manifest.csv')
valid=pd.read_csv(ROOT/'results/validation_manifest.csv')
model=pipeline('KNN',params={'model__n_neighbors':K})
model.fit(train[FEATURES],train.y)
for label,frame in [('Training',train),('Validation',valid)]:
    print(label,metrics(frame.y,score(model,frame[FEATURES]),THRESHOLD))
