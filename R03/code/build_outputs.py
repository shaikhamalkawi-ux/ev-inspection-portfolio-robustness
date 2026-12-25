import argparse,json,math
from pathlib import Path
import numpy as np,pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
plt.rcParams['pdf.fonttype']=42
def write(p,s): p.write_text(s+'\n')
def texrow(xs):return ' & '.join(map(str,xs))+r' \\'
def f(x): return f'{100*x:.2f}'
def n(x): return str(int(x))
def safe(x):
    if isinstance(x,(np.integer,)):return int(x)
    if isinstance(x,(np.floating,float)):return None if not math.isfinite(x) else float(x)
    if isinstance(x,(np.bool_,)):return bool(x)
    return x
def clean(d):return {k:safe(v) for k,v in d.items()}
def main(root):
    out=root/'results';ms=root/'manuscript';docs=root/'docs'
    inputs=[('quarterly',out),('monthly',out/'monthly')]
    summaries=[];allmeta=[];app=[];loss=[];byperiod=[];calstats=[];allskip=[]
    for label,p in inputs:
        a=pd.read_csv(p/'summary.csv');m=pd.read_csv(p/'metrics.csv');h=pd.read_csv(p/'portfolios.csv');c=pd.read_csv(p/'cohorts.csv');d=pd.read_csv(p/'drift.csv')
        allmeta.append(json.loads((p/'metadata.json').read_text()))
        a['track']=label;summaries.append(a);gkeys=['city','quarter','budget','cap']
        pp=m.pivot(index=gkeys,columns='method',values='worst').reset_index()
        for kind in ['maximin','switch_1.0','nominal','random100','switch_0.75','switch_1.25']:
            pp[kind+'_minus_mean']=pp[kind]-pp['mean']
        pp['track']=label
        loss.append(pp)
        hg=h.groupby(gkeys+['method']);cg=c.groupby(['city','quarter'])
        for (city,q,b,cap),mm in m.groupby(gkeys):
            ch=cg.get_group((city,q)).iloc[0].to_dict()
            row={'track':city+(' — monthly locations' if label=='monthly' else ' — quarterly'),'quarter':q,'budget':int(b),'cap':int(cap),'cohort':clean(ch),'methods':{}}
            for rr in mm.to_dict('records'):
                method=rr['method'];ix=hg.get_group((city,q,b,cap,method)) if method!='random100' else h.iloc[:0]
                keep=['selected','calibrated','retention_kwh','retention_count','worst','mean','unrestricted_worst','cap_ratio_kwh','cap_ratio_count','replacement','empirical_bound','empirical_failure','exact_bound']
                z={k:safe(rr[k]) for k in keep};z['portfolio']=sorted(ix.unit.tolist());row['methods'][method]=z
            app.append(row)
        for (city,q),z in pp.groupby(['city','quarter']):
            byperiod.append(dict(track=label,city=city,period=q,configs=len(z),maximin_mean_pp=100*z.maximin_minus_mean.mean(),maximin_min_pp=100*z.maximin_minus_mean.min(),maximin_max_pp=100*z.maximin_minus_mean.max(),switch_mean_pp=100*z['switch_1.0_minus_mean'].mean(),switch_min_pp=100*z['switch_1.0_minus_mean'].min(),switch_max_pp=100*z['switch_1.0_minus_mean'].max()))
        for city,z in d.groupby('city'):
            known=z.empirical_delta.notna();calstats.append(dict(track=label,city=city,known_directional_cells=int(known.sum()),primary_exceedances=int(z.exceeds.eq(True).sum())))
        sk=pd.read_csv(p/'skipped.csv');sk['track']=label;allskip.append(sk)
    s=pd.concat(summaries,ignore_index=True);pair=pd.concat(loss,ignore_index=True);period=pd.DataFrame(byperiod);cal=pd.DataFrame(calstats)
    pair.to_csv(out/'paired_losses.csv',index=False);period.to_csv(out/'period_comparisons.csv',index=False);cal.to_csv(out/'threshold_breaches.csv',index=False)
    pd.concat(allskip).to_csv(out/'all_skipped.csv',index=False)
    # Reusable exact loss-to-oracle table; random is mean of per-draw minimum loss.
    for p in [out,out/'monthly']:
        t=pd.read_csv(p/'metrics.csv');t['loss_to_oracle']=1-t.worst;t.to_csv(p/'loss_to_oracle.csv',index=False)
    # Compact JSON transport with named fields reconstructed in browser; full precision retained in CSV.
    cohortkeys=['units','groups','newly_observed_units','unobserved_eligible_units','changed_group_records']
    methods=['nominal','mean','maximin','random100','switch_0.75','switch_1.0','switch_1.25']
    fields=['selected','calibrated','retention_kwh','retention_count','worst','unrestricted_worst','cap_ratio_kwh','cap_ratio_count','replacement','empirical_bound','empirical_failure','portfolio']
    def rounded(x): return round(x,8) if isinstance(x,float) else x
    raw=[[r['track'],r['quarter'],r['budget'],r['cap'],[r['cohort'][k] for k in cohortkeys],[[rounded(r['methods'][m][k]) for k in fields] for m in methods]] for r in app]
    payload=json.dumps(raw,separators=(',',':'),allow_nan=False)
    mapping='const RK='+json.dumps(cohortkeys)+', MK='+json.dumps(methods)+', FK='+json.dumps(fields)+';'
    decoder='const R03={version:"R03",records:'+payload+'.map(r=>({track:r[0],quarter:r[1],budget:r[2],cap:r[3],cohort:Object.fromEntries(RK.map((k,i)=>[k,r[4][i]])),methods:Object.fromEntries(MK.map((k,i)=>[k,Object.fromEntries(FK.map((f,j)=>[f,r[5][i][j]]))]))}))};'
    write(docs/'r03_data.js',mapping+decoder)
    # figures: heatmaps of paired effects by period / configuration, mark unavailable blank.
    tracks=[(a,b) for a,b in [('quarterly','Palo Alto'),('quarterly','Boulder'),('monthly','Norway')] if len(pair[(pair.track==a)&(pair.city==b)])]
    fig,axes=plt.subplots(len(tracks),2,figsize=(8.5,2.25*len(tracks)),squeeze=False,layout='constrained')
    vmax=max(5,float(np.nanmax(abs(pair[['maximin_minus_mean','switch_1.0_minus_mean']].to_numpy()))*100))
    from matplotlib.colors import TwoSlopeNorm
    cmap=plt.get_cmap('RdBu').copy();cmap.set_bad('#b9b9b9')
    for i,(label,city) in enumerate(tracks):
        z=pair[(pair.track==label)&(pair.city==city)].copy();z['policy']=z.budget.map(str)+'/'+z.cap.map(str);ix=sorted(z.policy.unique(),key=lambda x:tuple(map(int,x.split('/'))));ts=[str(t) for t in pd.period_range(min(z.quarter),max(z.quarter),freq=('M' if label=='monthly' else 'Q'))]
        for j,(col,title) in enumerate([('maximin_minus_mean','Maximin − mean'),('switch_1.0_minus_mean','Switch − mean')]):
            ax=axes[i,j];grid=z.pivot(index='policy',columns='quarter',values=col).reindex(index=ix,columns=ts)*100
            im=ax.imshow(np.ma.masked_invalid(grid.to_numpy()),aspect='auto',cmap=cmap,norm=TwoSlopeNorm(vmin=-vmax,vcenter=0,vmax=vmax),interpolation='none')
            ax.set_title(city+' '+('months' if label=='monthly' else 'quarters')+': '+title,fontsize=10);ax.set_yticks(range(len(ix)),ix,fontsize=7);ax.set_ylabel('Budget/cap',fontsize=8)
            ticks=np.arange(0,len(ts),max(1,len(ts)//7));ax.set_xticks(ticks,[ts[k] for k in ticks],rotation=35,ha='right',fontsize=7)
    fig.colorbar(im,ax=axes.ravel().tolist(),label='Paired difference (pp)',shrink=.9)
    fig.savefig(ms/'paired.pdf');fig.savefig(out/'paired.png',dpi=170);plt.close(fig)
    def get(city,method,label='quarterly'):return s[(s.city==city)&(s.method==method)&(s.track==label)].iloc[0]
    pa=get('Palo Alto','maximin');bo=get('Boulder','maximin');no=get('Norway','maximin','monthly')
    sp=get('Palo Alto','switch_1.0');sb=get('Boulder','switch_1.0');ns=get('Norway','switch_1.0','monthly')
    nums={'QuarterConfigs':int(pa.configs+bo.configs),'MonthlyConfigs':int(no.configs),'PaloWins':int(pa.wins),'PaloN':int(pa.configs),'BoulderWins':int(bo.wins),'BoulderN':int(bo.configs),'SwitchCount':int(sp.switched+sb.switched),'QuarterFailures':int(sp.empirical_failures+sb.empirical_failures),'QuarterCalibrated':int(sp.calibrated_configs+sb.calibrated_configs),'ExactChecks':sum(x['exact_bounds_checked'] for x in allmeta),'MaxGap':r'\ensuremath{'+f"{max(x['max_solver_gap'] for x in allmeta):.1e}".replace('e- ',r'\times10^{-')+'}'}
    nums['MaxGap']=r'\ensuremath{'+f"{max(x['max_solver_gap'] for x in allmeta):.2e}".split('e')[0]+r'\times10^{'+str(int(f"{max(x['max_solver_gap'] for x in allmeta):.2e}".split('e')[1]))+'}}'
    write(ms/'numbers.tex','\n'.join(r'\newcommand{\%s}{%s}'%(k,v) for k,v in nums.items()))
    write(ms/'source_rows.tex','\n'.join(texrow([city,f"{v['raw_rows']:,}",f"{v['duplicates']:,}",f"{v['positive_valid']:,}"]) for city,v in allmeta[0]['sources'].items()))
    sr=[];cr=[]
    for label,city in tracks:
        for method,name in [('mean','Mean'),('maximin','Maximin'),('nominal','Nominal'),('random100','Random'),('switch_1.0','Switch')]:
            z=get(city,method,label);sr.append(texrow([city+(' (month)' if label=='monthly' else ''),name,n(z.configs),f(z.mean_worst),f(z.minimum_worst),n(z.wins),n(z.ties),n(z.losses)]))
        for mul in ['0.75','1.0','1.25']:
            z=get(city,'switch_'+mul,label);cr.append(texrow([city+(' (M)' if label=='monthly' else ''),mul,n(z.calibrated_configs),n(z.switched),n(z.empirical_failures)]))
    write(ms/'summary_rows.tex','\n'.join(sr));write(ms/'cal_rows.tex','\n'.join(cr))
    findings=[]
    for label,city in tracks:
        z=get(city,'maximin',label);w=get(city,'switch_1.0',label);me=get(city,'mean',label);r=pair[(pair.track==label)&(pair.city==city)]
        worst=r.loc[r.maximin_minus_mean.idxmin()]; best=r.loc[r.maximin_minus_mean.idxmax()]
        cb=cal[(cal.track==label)&(cal.city==city)].iloc[0]
        findings.append(f"{city}{' (monthly locations)' if label=='monthly' else ''}: maximin vs mean wins/ties/losses {int(z.wins)}/{int(z.ties)}/{int(z.losses)}, mean paired change {100*z.mean_diff_vs_mean:+.2f} pp; range {100*worst.maximin_minus_mean:+.2f} to {100*best.maximin_minus_mean:+.2f} pp. The primary switch chooses maximin in {int(w.switched)} settings, with {int(w.wins)}/{int(w.ties)}/{int(w.losses)} paired wins/ties/losses and {int(w.empirical_failures)}/{int(w.calibrated_configs)} calibrated setting failures. Directional threshold exceedances: {int(cb.primary_exceedances)}/{int(cb.known_directional_cells)} lag-family cells.")
    nq=pair[(pair.track=='quarterly')&(pair.city=='Norway')]
    findings.append(f"The Norwegian quarterly design has {len(nq)} feasible monitored budget-policy settings; the monthly analysis is separately labelled and smaller budgets are not a station-level validation.")
    write(ms/'findings.tex','\n\n'.join(findings))
    (out/'build_metrics.json').write_text(json.dumps({'numbers':nums,'findings':findings,'tracks':tracks},indent=2))
    # SI per-period rows
    for label,city in tracks:
        z=period[(period.track==label)&(period.city==city)]
        fname=('palo' if city=='Palo Alto' else ('boulder' if city=='Boulder' else 'norway'))+'_period.tex'
        write(ms/fname,'\n'.join(texrow([r.period,r.configs,f"{r.maximin_mean_pp:+.2f}",f"{r.maximin_min_pp:+.2f}",f"{r.maximin_max_pp:+.2f}",f"{r.switch_mean_pp:+.2f}",f"{r.switch_min_pp:+.2f}",f"{r.switch_max_pp:+.2f}"]) for r in z.itertuples()))
    ref=pd.read_csv(out/'r02_reproduction.csv');write(ms/'r02_rows.tex','\n'.join(texrow([r.city,r.holdout,r.method.replace('_',r'\_'),f(r.archived),f(r.reproduced),f'{r.absolute_difference:.1e}']) for r in ref.itertuples()))
    qas=[]
    for label,p in inputs:
        if not (p/'independent_qa.json').exists():
            print('Independent QA still running; SI QA table not emitted',flush=True);return
        qa=json.loads((p/'independent_qa.json').read_text());qas.append(qa)
    write(ms/'qa_rows.tex','\n'.join(texrow([key.replace('_',' '),n(qas[0][key]),n(qas[1][key])]) for key in qas[0]))
    print(json.dumps({'numbers':nums,'findings':findings,'app_records':len(app)},indent=2))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('root',type=Path);main(p.parse_args().root)
