"""Optional synthetic ML pipeline demonstration; not production validation."""
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, brier_score_loss

rng = np.random.default_rng(42)
n = 3000
# Generate predictors first, then labels from an explicitly assumed mechanism.
loc = rng.lognormal(4, 1, n)
files = rng.poisson(3, n) + 1
warnings = rng.poisson(1, n)
severity = rng.integers(0, 4, n)
X = np.column_stack([np.log1p(loc), files, warnings, severity])
logits = -5.5 + .30*X[:,0] + .16*files + .40*warnings + .45*severity
p = 1/(1+np.exp(-logits))
y = rng.binomial(1,p)
train, rest = train_test_split(np.arange(n), test_size=.4, random_state=42, stratify=y)
cal, test = train_test_split(rest,test_size=.5,random_state=42,stratify=y[rest])
print('SYNTHETIC DATA ONLY — assumed relationships; no real code or LLM outputs')
print(f'Train/calibration/test: {len(train)}/{len(cal)}/{len(test)}; test positives: {sum(y[test])}/{len(test)}')
print('Average precision is the chosen precision-recall summary (higher is better); Brier lower is better.')
for name, cols in [('Change and static signals',[0,1,2]),('Simulated LLM severity only',[3]),('Combined',[0,1,2,3])]:
    Z=X[:,cols]
    model=make_pipeline(StandardScaler(),LogisticRegression(max_iter=1000))
    model.fit(Z[train],y[train])
    calibrator=LogisticRegression(C=1e6,max_iter=1000)
    calibrator.fit(model.decision_function(Z[cal]).reshape(-1,1),y[cal])
    raw=model.predict_proba(Z[test])[:,1]
    calibrated=calibrator.predict_proba(model.decision_function(Z[test]).reshape(-1,1))[:,1]
    print(f'{name:26} AP={average_precision_score(y[test],raw):.4f}; Brier raw={brier_score_loss(y[test],raw):.4f}; calibrated={brier_score_loss(y[test],calibrated):.4f}')
print('Calibration is not guaranteed to improve held-out performance. No routing threshold validated.')
