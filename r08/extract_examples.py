"""Re-extract the two R08 examples from untouched R07 combined origin CSVs.
Usage: python extract_examples.py PATH_TO_EXACT_RESULTS OUTPUT_DIR
No raw IDs or records are read or released.
"""
import csv, json, sys
from pathlib import Path
from math import isclose

def extract(src):
    result=[]
    for name,label,method,selection in [
        ('jiaxing','extended','local2','First evaluated origin using a trained forecast'),
        ('swiss','outofservice','maximin','First evaluable origin')]:
        with (src/f'{name}_origins.csv').open(newline='') as f:
            rows=[r for r in csv.DictReader(f) if r['label']==label and r['b']=='5' and r['c']=='2']
        dates=[r['week'] for r in rows if r['method']==method and (name!='jiaxing' or r['forecast_trained']=='1')]
        week=min(dates)
        selected={r['method']:r for r in rows if r['week']==week}
        def pack(m):
            r=selected[m]
            nums={k:float(r[k]) if r[k] else None for k in ('eligible_risk','selected_risk','fault_share','worst','activity','second_activity','risk','min_activity_gain')}
            nums.update({k:int(r[k]) for k in ('cohort','b','c','noninferior','reference_replacements','forecast_trained')})
            assert isclose(nums['selected_risk']/nums['eligible_risk'],nums['fault_share'],abs_tol=1e-12)
            return dict(method=m,**nums)
        base,alt,gate,residual=map(pack,['mean',method,'certificate_gate','empirical_gate'])
        assert all(d['cohort']==base['cohort'] and d['eligible_risk']==base['eligible_risk'] for d in (alt,gate,residual))
        assert gate['reference_replacements']==residual['reference_replacements']==0
        assert gate['selected_risk']==residual['selected_risk']==base['selected_risk']
        result.append(dict(dataset=name,week=week,outcome=label,selection=selection,reference=base,alternative=alt,certificate_gate=gate,empirical_gate=residual))
    return result
if __name__=='__main__':
    out=Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True)
    cases=extract(Path(sys.argv[1]))
    (out/'worked_examples.json').write_text(json.dumps(cases,indent=2)+'\n')
    with (out/'worked_examples.csv').open('w',newline='') as f:
        rr=[{'dataset':c['dataset'],'week':c['week'],'outcome':c['outcome'],'selection':c['selection'],**c[key]} for c in cases for key in ('reference','alternative','certificate_gate','empirical_gate')]
        w=csv.DictWriter(f,fieldnames=rr[0].keys());w.writeheader();w.writerows(rr)
    print('Verified two chronological real examples, 8 original policy-origin rows.')
