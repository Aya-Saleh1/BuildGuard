"""Binary CART tree using only NumPy: exhaustive sorted split search + Gini."""
import numpy as np
class GiniTree:
    def __init__(self,max_depth=4,min_samples_leaf=5):
        self.max_depth=max_depth;self.min_samples_leaf=min_samples_leaf
    def fit(self,X,y):
        X=np.asarray(X,float);y=np.asarray(y,int)
        if not np.isfinite(X).all() or not np.isin(y,[0,1]).all():raise ValueError('Finite X and binary labels required')
        self.root_=self._grow(X,y,0);return self
    def _grow(self,X,y,depth):
        n=len(y);p=float(y.mean());node={'p':p,'n':n}
        if depth>=self.max_depth or p in (0,1) or n<2*self.min_samples_leaf:return node
        best=None; best_gain=1e-12; parent=2*p*(1-p)
        for j in range(X.shape[1]):
            order=np.argsort(X[:,j],kind='stable');v=X[order,j];z=y[order]
            k=np.arange(1,n);cs=np.cumsum(z)[:-1]
            valid=(k>=self.min_samples_leaf)&(n-k>=self.min_samples_leaf)&(v[:-1]<v[1:])
            a=cs/k;b=(z.sum()-cs)/(n-k)
            gain=parent-(k*2*a*(1-a)+(n-k)*2*b*(1-b))/n
            gain[~valid]=-np.inf;i=int(np.argmax(gain))
            if gain[i]>best_gain:
                best_gain=float(gain[i]);best=(j,float(v[i]+(v[i+1]-v[i])/2))
        if best is None:return node
        j,t=best;mask=X[:,j]<=t
        node.update(feature=j,threshold=t,left=self._grow(X[mask],y[mask],depth+1),right=self._grow(X[~mask],y[~mask],depth+1));return node
    def _one(self,row,node):
        while 'feature' in node:node=node['left'] if row[node['feature']]<=node['threshold'] else node['right']
        return node['p']
    def predict_proba(self,X):
        p=np.array([self._one(row,self.root_) for row in np.asarray(X,float)]);return np.column_stack([1-p,p])
    def predict(self,X):return (self.predict_proba(X)[:,1]>.5).astype(int)
