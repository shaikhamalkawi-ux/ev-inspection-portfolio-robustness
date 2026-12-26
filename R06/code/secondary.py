"""Post-primary descriptive four-week circular block bootstrap (seed fixed)."""
from pathlib import Path
import numpy as np,pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
r=Path(__file__).resolve().parents[1]; (r/'overleaf').mkdir(exist_ok=True); d=pd.read_csv(r/'results/origins.csv'); s=pd.read_csv(r/'results/summary.csv'); p=d[(d.label=='system_pile')&(d.b==5)&(d.c==2)]
rng=np.random.default_rng(20261227); B=5000;n=100; starts=rng.integers(0,n,(B,25)); ix=((starts[:,:,None]+np.arange(4))%n).reshape(B,n)
rows=[]
for m in ['energy_mean','fault_recent','recency','maximin','DDEO','pair_candidate']:
 for metric in ['worst','fault_share']:
    w=p.pivot(index='week',columns='method',values=metric);z=100*(w[m]-w['mean']).to_numpy();lo,hi=np.quantile(z[ix].mean(1),[.025,.975]);rows.append([m,metric,z.mean(),lo,hi,int((z>1e-6).sum()),int((z<-1e-6).sum())])
t=pd.DataFrame(rows,columns=['method','metric','mean_pp','lo','hi','win','loss']);t.to_csv(r/'results/secondary_block.csv',index=False);print(t.round(2).to_string(index=False))
# legible one-column legacy figure
legacy=r.parent/'R05/overleaf/figure1_source.csv'
if legacy.exists():
 f=pd.read_csv(legacy);fig,ax=plt.subplots(figsize=(3.45,2.7));labels=[]
 for i,row in f.iterrows():
     labels.append(row.city+' '+row.quarter);ax.scatter(row.delta_mean_pp,i,marker='o' if row.calibrated else 'D',s=19,color='#267c8c' if row.calibrated else '#9c8b76',zorder=3)
 ax.set_yticks(range(len(labels)),labels,fontsize=6.4);ax.invert_yaxis();ax.axvline(0,color='#666',lw=.7);ax.set_xlabel('DDEO minus mean (pp)',fontsize=8);ax.tick_params(axis='x',labelsize=8);ax.grid(axis='x',alpha=.18);fig.tight_layout();fig.savefig(r/'overleaf/external_differences.pdf');plt.close(fig)
# budget trade-offs for primary label with fixed caps specified
fig,ax=plt.subplots(figsize=(3.45,2.5));q=s[(s.label=='system_pile')&~((s.b==5)&(s.c==5))]
for m,c in [('energy_mean','#a7653c'),('mean','#305f75'),('fault_recent','#176f58'),('maximin','#6158a1'),('DDEO','#b15375')]:
    z=q[q.method==m].sort_values('b');ax.plot(z.b,100*z.fault_share,'o-',color=c,label=m.replace('_',' '),markersize=3,linewidth=1)
ax.set(xlabel='Visit budget (posts)',ylabel='Eligible fleet fault share (%)',xticks=[3,5,10,20]);ax.grid(alpha=.16);ax.legend(fontsize=6.6,ncol=2,loc='upper left');fig.tight_layout();fig.savefig(r/'overleaf/budget.pdf');plt.close(fig)
