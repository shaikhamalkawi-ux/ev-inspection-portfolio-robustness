from pathlib import Path
import pandas as pd,json,argparse
def main(root):
    r=root/'results';m=pd.read_csv(r/'metrics.csv');keys=['city','gate','h','quarter','budget','cap'];methods=['nominal','mean','recency','maximin','lower_tail','random100','switch_0.75','switch_1.0','switch_1.25','ddeo_0.75','ddeo_1.0','ddeo_1.25'];records=[]
    def val(x):return None if pd.isna(x) else round(float(x),7)
    for key,t in m.groupby(keys):
        t=t.set_index('method').loc[methods];d=t.loc['ddeo_1.0']
        records.append([str(key[0]),str(key[1]),int(key[2]),str(key[3]),int(key[4]),int(key[5]),int(d.units),int(d.groups),int(d.calibration_n),[[val(t.loc[k,'worst']),val(t.loc[k,'empirical_bound']),None if pd.isna(t.loc[k,'empirical_failure']) else bool(t.loc[k,'empirical_failure'])] for k in methods],val(d.cap_ratio_kwh),val(d.cap_ratio_count),val(d.replacement)])
    cov=pd.read_csv(r/'coverage.csv');coh=pd.read_csv(r/'cohorts.csv');sk=pd.read_csv(r/'solver_skips.csv')
    data={'version':'R04','methods':methods,'records':records,'coverage':[[row.city,row.gate,int(row.h),row.quarter,round(row.coverage,4),bool(row.pass_gate)] for row in cov.itertuples()], 'infeasible':int(sk.reason.eq('infeasible training cohort').sum()),'qa':json.loads((r/'qa_summary.json').read_text()),'cohort_empty':int(coh.units.eq(0).sum())}
    p=root/'public/docs/r04_data.js';data['records']=[]
    p.write_text('const EVR04='+json.dumps(data,separators=(',',':'),allow_nan=False)+';\n')
    for city in sorted(set(r[0] for r in records)):
        rr=[r for r in records if r[0]==city]
        (p.parent/('r04_'+city.lower().replace(' ','_')+'.js')).write_text('EVR04.records.push(...'+json.dumps(rr,separators=(',',':'),allow_nan=False)+');\n')
    print(len(records),p.stat().st_size)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);a=p.parse_args();main(a.root)
