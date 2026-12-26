from pathlib import Path
import numpy as np,pandas as pd,matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
root=Path(__file__).resolve().parents[1]; d=pd.read_csv(root/'results/origins.csv'); a=pd.read_csv(root/'results/audit.csv'); s=pd.read_csv(root/'results/summary.csv'); o=root/'overleaf'; o.mkdir(exist_ok=True)
p=s[(s.label=='system_pile')&(s.b==5)&(s.c==2)].set_index('method')
names={'mean':'Balanced mean','energy_mean':'Energy mean','fault_mean':'Fault mean','fault_recent':'Recent fault','recency':'Recency','shrunk_rate':'Shrunk rate','maximin':'Maximin','DDEO':'DDEO','pair_candidate':'Paired candidate','sharp_gate':'Sharp gate','empirical_gate':'Residual gate'}
def fmt(v):return f'{100*v:.2f}'
def row(x):return ' & '.join(map(str,x))+r' \\'
def table(file,caption,label,cols,header,rows):
    (o/file).write_text(r'\begin{table}[t]'+'\n'+r'\centering\caption{'+caption+'}\n'+r'\label{'+label+'}\n'+r'\footnotesize\begin{tabular}{'+cols+'}'+r'\toprule'+'\n'+row(header)+r'\midrule'+'\n'+'\n'.join(row(x) for x in rows)+'\n'+r'\bottomrule\end{tabular}'+'\n'+r'\end{table}'+'\n')
table('primary_table.tex','Primary five-post policy, 100 origins. Mean worst-family, energy, session and fault retention, and eligible-cohort fault share (percent).','tab:primary','@{}lrrrrr@{}',['Policy','Worst','Energy','Sess.','Fault','Share'],[[names[m]]+[fmt(p.loc[m,j]) for j in ['worst','energy','sessions','fault','fault_share']] for m in names])
settings=[('system_pile',3,2),('system_pile',5,2),('system_pile',10,2),('system_pile',20,3),('system_pile',5,5),('all_abnormal',5,2)]
r=[]; g=[]
for lab,b,c in settings:
    q=s[(s.label==lab)&(s.b==b)&(s.c==c)].set_index('method')
    k=a[(a.label==lab)&(a.b==b)&(a.c==c)]
    label='Broad' if lab=='all_abnormal' else 'System/pile'
    r.append([label,f'{b}/{c}',fmt(q.loc['mean','worst']),fmt(q.loc['DDEO','worst']),fmt(q.loc['maximin','worst']),fmt(q.loc['mean','fault_share']),fmt(q.loc['fault_recent','fault_share'])])
    g.append([label,f'{b}/{c}',int(k.ddeo_bound.count()),int((k.ddeo_bound>k.ddeo_actual+1e-8).sum()),int((k.pair_bound>k.pair_actual+1e-8).sum()),f'{int((k.empirical_lower>k.ddeo_min_pair+1e-8).sum())}/{int(k.q90.count())}',f"{int(q.loc['sharp_gate','switches'])}/{int(q.loc['empirical_gate','switches'])}"])
table('sensitivity_table.tex','All settings, 100 origins each. Worst family (mean, DDEO, maximin) and eligible fault share (mean, recent fault), percent.','tab:sens','@{}lrrrrrr@{}',['Label','$b/c$','Mean','DDEO','Max.','Share M','Share R'],r)
table('gate_table.tex','Calibration and gate audit. Abs.: absolute bound failures; Pair: signed paired bound failures; Resid.: residual lower-bound failures/available; switches sharp/residual.','tab:gate','@{}lrrrrrr@{}',['Label','$b/c$','Cal.','Abs.','Pair','Resid.','Switch'],g)
plt.rcParams.update({'font.size':9,'axes.spines.top':False,'axes.spines.right':False,'pdf.fonttype':42})
fig,ax=plt.subplots(figsize=(3.45,2.75)); ax.plot([0,100],[0,100],color='#acacad',lw=.75,ls='--')
offset={'mean':(5,-8),'energy_mean':(-70,5),'fault_recent':(6,7),'maximin':(6,6),'DDEO':(6,7)}
for m in offset:
    x,y=100*p.loc[m,['energy','fault']]; ax.scatter(x,y,s=27,c='#1b6d85' if m in ['mean','DDEO','maximin'] else '#ba6341',zorder=4);ax.annotate(names[m] if m!='pair_candidate' else 'Paired', (x,y),xytext=offset[m],textcoords='offset points',fontsize=7)
ax.set(xlim=(25,100),ylim=(0,80),xlabel='Mean energy retention (%)',ylabel='Mean fault retention (%)');ax.grid(alpha=.16);fig.tight_layout();fig.savefig(o/'tradeoff.pdf');plt.close(fig)
k=a[(a.label=='system_pile')&(a.b==5)&(a.c==2)].copy();k.week=pd.to_datetime(k.week)
fig,ax=plt.subplots(2,1,figsize=(7.05,3.35),sharex=True)
ax[0].plot(k.week,100*k.ddeo_actual,label='Realized worst family',color='#146c83',lw=1);ax[0].plot(k.week,100*k.ddeo_bound,label='Estimated absolute envelope',color='#bf7840',lw=1.2)
m=k.ddeo_bound>k.ddeo_actual+1e-8;ax[0].scatter(k.week[m],100*k.ddeo_bound[m],color='#a82020',marker='x',label='Exceedance',zorder=5)
ax[0].set_ylabel('Retention (%)');ax[0].legend(ncol=3,fontsize=7,loc='upper right');ax[0].grid(alpha=.15)
ax[1].plot(k.week,100*k.ddeo_min_pair,label='Realized minimum paired change',color='#146c83',lw=1);ax[1].plot(k.week,100*k.empirical_lower,label='Rolling lower bound',color='#bf7840',lw=1.0);ax[1].axhline(0,color='#555',ls='--',lw=.7);ax[1].set_ylabel('Paired change (pp)');ax[1].legend(ncol=2,fontsize=7,loc='lower left');ax[1].grid(alpha=.15);fig.autofmt_xdate(rotation=0);fig.tight_layout();fig.savefig(o/'calibration.pdf');plt.close(fig)
print('settings',len(settings),'origins',len(a),'rows',len(d));print('calls',int(a.tuple_solves.sum()+a.pair_tuple_solves.sum()+len(a)));print(g)
