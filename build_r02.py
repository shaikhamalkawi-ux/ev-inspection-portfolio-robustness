"""Independent table consistency check and explorer-data generation."""
from pathlib import Path
import json
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
R=Path(__file__).resolve().parent; D=R/'results'
s=pd.read_csv(D/'r02_summary.csv'); v=pd.read_csv(D/'r02_scenarios.csv'); p=pd.read_csv(D/'r02_portfolios.csv'); d=pd.read_csv(D/'r02_drift.csv')
k=['dataset','fold','budget','cap','method','split']; kp=k[:-1]
assert not s.duplicated(k).any()
assert np.allclose(v.retention,v.utility/v.oracle,atol=1e-12)
assert np.allclose(v.unrestricted_retention,v.utility/v.unrestricted_oracle,atol=1e-12)
assert (v.unrestricted_retention<=v.retention+1e-10).all()
assert np.allclose(s.set_index(k).worst.sort_index(),v.groupby(k).retention.min().sort_index())
assert np.allclose(s.set_index(k).worst_unrestricted.sort_index(),v.groupby(k).unrestricted_retention.min().sort_index())
assert (p.groupby(kp).size().reset_index(name='n').eval('n == budget')).all()
assert (p.groupby(kp+['group']).size().reset_index(name='n').eval('n <= cap')).all()
assert (s.primary_gap.dropna()<=1e-5).all()
t=s[s.split=='train'].pivot(index=k[:4],columns='method',values='worst')
assert (t.maximin+1e-5>=t.nominal).all() and (t.maximin+1e-5>=t.family_mean).all()
assert (d.actual+1e-10>=d.lower_bound).all() and (d.lower_bound>=-1e-10).all()
check=d.merge(v[v.split=='test'][kp+['scenario','retention']],on=kp+['scenario'],validate='one_to_one')
assert np.allclose(check.actual,check.retention)
res={'summary_rows':len(s),'scenario_rows':len(v),'portfolio_rows':len(p),'directional_certificate_rows':len(d),'configurations':len(t),'max_solver_gap':float(s.primary_gap.max()),'minimum_certificate_slack':float(d.slack.min()),'all_checks':'PASS'}
(D/'r02_qa.json').write_text(json.dumps(res,indent=2))
# Thin app payload, aggregated and scenario-level outputs only; no session records.
cols=kp+['split','scenario','retention','unrestricted_retention']
a=v[cols].merge(d[kp+['scenario','lower_bound','nearest_directional_drift']],on=kp+['scenario'],how='left',validate='one_to_one')
app={'summary':json.loads(s.to_json(orient='records',double_precision=8)),'scenarios':json.loads(a.to_json(orient='split',double_precision=8))}
(R/'docs/r02_data.js').write_text('const DATA='+json.dumps(app,separators=(',',':'))+';\nDATA.scenarios=DATA.scenarios.data.map(v=>Object.fromEntries(DATA.scenarios.columns.map((k,i)=>[k,v[i]])));\n')
# Cross-window effect standardized as paired method difference (not independent tests).
t=s[s.dataset.ne('Dubai')].pivot(index=['dataset','fold','budget','cap'],columns=['split','method'],values='worst')
t['train_gain_pp']=100*(t[('train','maximin')]-t[('train','nominal')])
t['test_gain_pp']=100*(t[('test','maximin')]-t[('test','nominal')])
q=t[['train_gain_pp','test_gain_pp']].copy();q.columns=['train_gain_pp','test_gain_pp'];q.reset_index().to_csv(D/'r02_transfer.csv',index=False)
fig,ax=plt.subplots(figsize=(6.6,3.2),layout='constrained')
for city,color,mark in [('Palo Alto','#075985','o'),('Boulder','#a34c22','s')]:
 z=q.reset_index().query('dataset==@city');ax.scatter(z.train_gain_pp,z.test_gain_pp,marker=mark,s=38,alpha=.78,c=color,label=city)
ax.axhline(0,c='#777',lw=.8);ax.axvline(0,c='#777',lw=.8);ax.set_xlabel('Training maximin − nominal (percentage points)');ax.set_ylabel('Holdout difference (pp)');ax.grid(alpha=.17);ax.legend();fig.savefig(D/'r02_transfer.pdf');fig.savefig(D/'r02_transfer.png',dpi=180)
print(json.dumps(res,indent=2))
