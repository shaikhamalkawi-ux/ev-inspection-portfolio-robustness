"""Derive publication tables from run outputs. All percentages are percentage points."""
from pathlib import Path
import json, numpy as np,pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import argparse
def main(root):
    r=root/'results';m=pd.read_csv(r/'metrics.csv');key=['city','gate','h','quarter','budget','cap'];p=m.pivot(index=key,columns='method',values='worst').reset_index()
    d=m[m.method.eq('ddeo_1.0')].merge(m[m.method.eq('switch_1.0')][key+['empirical_bound','worst']],on=key,suffixes=('','_switch')).merge(m[m.method.eq('mean')][key+['worst','empirical_bound']],on=key,suffixes=('','_mean'))
    d['delta_mean_pp']=100*(d.worst-d.worst_mean);d['delta_switch_pp']=100*(d.worst-d.worst_switch);d['certificate_gain_pp']=100*(d.empirical_bound-d.empirical_bound_switch)
    d['delta_cert_mean_pp']=100*(d.empirical_bound-d.empirical_bound_mean)
    d['regret']=1-d.worst
    d.to_csv(r/'decision_comparison.csv',index=False)
    rows=[]
    for (city,gate,h),t in d.groupby(['city','gate','h']):
        for subset,q in [('all',t),('b5_uncapped',t[(t.budget==5)&(t.cap==5)]),('b5_uncapped_calibrated',t[(t.budget==5)&(t.cap==5)&t.calibrated]),('b2_uncapped_monthly',t[(t.budget==2)&(t.cap==2)])]:
            if q.empty:continue
            a=q.delta_mean_pp; c=q[q.calibrated]; late=q.sort_values('quarter').tail(2) if subset.startswith('b5') and not q.empty else q.iloc[:0]
            rows.append(dict(city=city,gate=gate,h=h,subset=subset,configs=len(q),origins=q.quarter.nunique(),calibrated=len(c),mean_retention=100*q.worst.mean(),mean_retention_mean=100*q.worst_mean.mean(),mean_retention_switch=100*q.worst_switch.mean(),mean_diff_pp=a.mean(),median_diff_pp=a.median(),min_diff_pp=a.min(),max_diff_pp=a.max(),worst_retention=100*q.worst.min(),wins=int((a>1e-4).sum()),ties=int((abs(a)<=1e-4).sum()),losses=int((a<-1e-4).sum()),mean_diff_switch_pp=q.delta_switch_pp.mean(),mean_cert_gain_pp=c.certificate_gain_pp.mean(),max_cert_gain_pp=c.certificate_gain_pp.max(),cert_gain_count=int((c.certificate_gain_pp>1e-4).sum()),family_failures=int(c.empirical_failure.eq(True).sum()),scalar_failures=int(c.scalar_failure.eq(True).sum()),zero_certificates=int(c.zero_certificate.eq(True).sum()),mean_replacement=q.replacement.mean(),late_two_mean_diff_pp=late.delta_mean_pp.mean()))
    summary=pd.DataFrame(rows);summary.to_csv(r/'summary.csv',index=False)
    summary_methods=[]
    for grp,t in p.groupby(['city','gate','h']):
        q=t[t.budget.eq(t.cap)&t.budget.eq(2 if grp[0]=='Norway' else 5)]
        if q.empty:continue
        for method in [x for x in p.columns if x not in key]:
            a=100*(q[method]-q['mean']);summary_methods.append(dict(city=grp[0],gate=grp[1],h=grp[2],method=method,origins=len(q),mean_worst_pct=100*q[method].mean(),min_worst_pct=100*q[method].min(),mean_diff_pp=a.mean(),wins=int((a>1e-4).sum()),ties=int((abs(a)<=1e-4).sum()),losses=int((a<-1e-4).sum())))
    pd.DataFrame(summary_methods).to_csv(r/'primary_method_summary.csv',index=False)
    # Contiguous calendar-quarter blocks of four, descriptive only, legacy eligible networks.
    rng=np.random.default_rng(20261226);bs=[]
    for (city,gate),t in d[(d.h==4)&(d.budget==5)&(d.cap==5)&d.city.ne('Norway')].groupby(['city','gate']):
        t=t.sort_values('quarter');n=len(t)
        if n<12:continue
        ords=[pd.Period(x,'Q').ordinal for x in t.quarter]
        blocks=[t.delta_mean_pp.iloc[i:i+4].to_numpy() for i in range(n-3) if ords[i+3]-ords[i]==3]
        if not blocks:continue
        vals=[np.concatenate([blocks[j] for j in rng.integers(0,len(blocks),mathceil(n/4))])[:n].mean() for _ in range(2000)]
        bs.append(dict(city=city,gate=gate,n=n,blocks=len(blocks),draws=2000,lower_pp=np.quantile(vals,.025),upper_pp=np.quantile(vals,.975)))
    pd.DataFrame(bs).to_csv(r/'block_bootstrap.csv',index=False)
    # Compact figure primary all eligible settings, independent sources, not pooled.
    labels=[('Caltech','strict80'),('JPL','strict80'),('SFU','strict80'),('Utrecht','weekday80')]
    fig,ax=plt.subplots(2,2,figsize=(7.0,4.5),sharey=True)
    for a,(city,gate) in zip(ax.flat,labels):
        t=d[(d.city==city)&(d.gate==gate)&(d.h==4)&(d.budget==5)&(d.cap==5)].sort_values('quarter')
        i=np.arange(len(t));a.axhline(0,color='#888',lw=.8);a.scatter(i,t.delta_mean_pp,c=np.where(t.calibrated,'#174d70','#e69f00'),s=23,zorder=3)
        a.set_title(f'{city} ({gate})',fontsize=10);a.set_xticks(i,t.quarter,rotation=50,ha='right',fontsize=7);a.grid(axis='y',alpha=.2);a.set_ylabel('DDEO − mean (pp)',fontsize=8)
    fig.tight_layout();fig.savefig(root/'tex'/'external_differences.pdf');plt.close(fig)
    # Metrics audit
    old=pd.concat([pd.read_csv(root/'legacy/R03/results/metrics.csv'),pd.read_csv(root/'legacy/R03/results/monthly/metrics.csv')])
    old=old[old.method.isin(['mean','nominal','maximin','switch_0.75','switch_1.0','switch_1.25'])]
    k=['city','quarter','budget','cap','method'];re=m[m.gate.eq('legacy')].merge(old,on=k,suffixes=('_new','_old'));re['abs_error_worst']=abs(re.worst_new-re.worst_old)
    re[k+['worst_new','worst_old','abs_error_worst']].to_csv(r/'legacy_replay.csv',index=False)
    assert len(re)==len(old)==2814 and re.abs_error_worst.max()<1e-6
    runtime=pd.read_csv(r/'runtime.csv');sk=pd.read_csv(r/'solver_skips.csv');ind=pd.read_csv(r/'independent.csv')
    stats={'settings_all':len(p),'method_rows':len(m),'settings_legacy':len(p[p.gate.eq('legacy')]),'settings_external_all_sensitivity':len(p[~p.gate.eq('legacy')]),'strict_external_h4':len(p[(p.gate=='strict80')&(p.h==4)]),'weekday80_external_h4':len(p[(p.gate=='weekday80')&(p.h==4)]),'legacy_replay_rows':len(re),'legacy_max_abs_error':re.abs_error_worst.max(),'real_enumeration_vs_milp_checks':len(ind),'real_enumeration_max_gap':ind.gap.max(),'max_optimization_gap':(m.objective_upper-m.objective_lower).max(),'max_milp_absolute_gap':runtime.max_milp_absolute_gap.max(),'milp_calls':int(runtime.milp_calls.sum()),'runtime_seconds_sum':runtime.optimization_seconds.sum(),'runtime_seconds_max':runtime.optimization_seconds.max(),'infeasible_settings':int(sk.reason.eq('infeasible training cohort').sum()),'optimization_withheld':int(sk.reason.str.startswith('optimization withheld').sum()),'calibrated_all':int(d.calibrated.sum()),'calibrated_certificate_dominance_checks':int(d.calibrated.sum()),'positive_cert_gain_settings':int((d.certificate_gain_pp>1e-4).sum()),'dominance_violations_gt_3e6':int((d.certificate_gain_pp<-3e-4).sum())}
    (r/'qa_summary.json').write_text(json.dumps(stats,indent=2));print(json.dumps(stats,indent=2))
    print(summary[(summary.h==4)&(summary.subset=='b5_uncapped')&summary.gate.isin(['legacy','strict80','weekday80'])].to_string(index=False))
def mathceil(x):return int(np.ceil(x))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);a=p.parse_args();main(a.root)
