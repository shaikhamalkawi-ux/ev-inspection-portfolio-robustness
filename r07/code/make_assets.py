import sys
from pathlib import Path
import pandas as pd,numpy as np, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
root=Path(sys.argv[1]);out=Path(sys.argv[2]);S=pd.read_csv(root/'summary.csv');A=pd.read_csv(root/'setting_audit.csv');B=pd.read_csv(root/'block.csv')
names={'mean':'Balanced mean','activity':'Activity only','risk_recent':'Recent risk','risk_mean':'Mean risk','shrunk_rate':'Activity-scaled rate','maximin':'Maximin','forecast_risk':'Poisson risk','local1':'Local 1','local2':'Local 2','global_epsilon':'Global epsilon','sticky':'Sticky local 2','certificate_gate':'Certified gate','empirical_gate':'Residual gate'}
order=list(names)
def f(v):return f'{100*v:.1f}'
def tab(name,s): (out/name).write_text(s)
rows=[]
for m in order:
 x=S.query("label=='extended' & b==5 & method==@m").iloc[0];y=S.query("label=='outofservice' & b==5 & method==@m").iloc[0]
 rows.append(names[m]+' & '+' & '.join(f(z[j]) for z in [x,y] for j in ['worst','share','noninf','turnover'])+r'\\')
tab('primary.tex','\n'.join(rows))
rows=[]
for _,a in A.iterrows():
 d=S[(S.dataset==a.dataset)&(S.label==a.label)&(S.b==a.b)];m=d.set_index('method');rows.append(('CN' if a.dataset=='jiaxing' else 'CH')+' '+a.label+' & '+str(a.b)+'/'+str(a.c)+' & '+str(a.tested)+' & '+f(m.loc['mean','worst'])+' & '+f(m.loc['local1','worst'])+' & '+f(m.loc['local2','worst'])+' & '+f(m.loc['maximin','worst'])+' & '+f(m.loc['local2','share']-m.loc['mean','share'])+r'\\')
tab('sensitivity.tex','\n'.join(rows))
rows=[]
for z in ['extended','outofservice','onset']:
 a=A.query('label==@z & b==5').iloc[0];den=int(a.calibrated)*(9 if z=='extended' else 6)
 rows.append(z+' & '+str(int(a.calibrated))+' & '+str(int(a.breach_weeks))+' & '+str(int(a.drift_breaches))+'/'+str(den)+' & '+str(int(a.cert_switch))+' & '+str(int(a.emp_switch))+'/'+str(int(a.emp_available))+r'\\')
tab('gates.tex','\n'.join(rows))
plt.rcParams.update({'font.size':8,'pdf.fonttype':42,'font.family':'DejaVu Sans','axes.spines.top':False,'axes.spines.right':False})
colors=['#43668c','#719eae','#de9b48','#9465a5']
fig,ax=plt.subplots(figsize=(6.8,2.15));q=A.query("b==5 & label in ['extended','outofservice','onset']").set_index('label').loc[['extended','outofservice','onset']]
x=np.arange(3);w=.19
for j,(col,l) in enumerate(zip(['width','anchor','k1','k2'],['Uniform pair','Fixed anchor','1 addition','2 additions'])):
 bars=ax.bar(x+(j-1.5)*w,q[col],w,label=l,color=colors[j]);ax.bar_label(bars,fmt='%.2f',fontsize=7,padding=2)
ax.set_xticks(x,['China: coded events','Swiss: outage slots','Swiss: outage entries']);ax.set_ylabel('Mean bound (normalized score)');ax.set_ylim(0,1.40);ax.legend(ncol=4,loc='upper center',bbox_to_anchor=(.5,1.15),frameon=False);ax.grid(axis='y',alpha=.2);fig.tight_layout(pad=.7);fig.savefig(out/'bounds.pdf');plt.close(fig)
fig,axs=plt.subplots(1,3,figsize=(7.05,2.65),sharey=True)
ms=['maximin','local1','local2'];lab=['Maximin','Local 1','Local 2'];marks=['#43668c','#de9b48','#9465a5']
for ax,z,title in zip(axs,['extended','outofservice','onset'],['China: coded events','Swiss: outage slots','Swiss: outage entries']):
 d=B.query('label==@z & b==5 & metric in ["worst","fault_share"]')
 for j,m in enumerate(ms):
  for i,metric in enumerate(['worst','fault_share']):
   s=d[(d.method==m)&(d.metric==metric)].iloc[0];pos=2*j+i
   ax.errorbar(s.delta*100,pos,xerr=[[100*(s.delta-s.low)],[100*(s.high-s.delta)]],fmt='o' if i==0 else 's',markersize=4,color=marks[j],capsize=2)
 ax.axvline(0,color='gray',lw=.8);ax.grid(axis='x',alpha=.2);ax.set_title(title,fontsize=8);ax.set_xlim(-15,15);ax.set_xlabel('Paired change (pp)')
axs[0].set_yticks(range(6),[m+' '+k for m in lab for k in ['worst','share']]);axs[0].invert_yaxis();fig.tight_layout(pad=.6);fig.savefig(out/'paired.pdf');plt.close(fig)
