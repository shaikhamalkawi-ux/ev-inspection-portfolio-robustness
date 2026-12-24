"""Postprocess outputs; verify retention arithmetic and generate app data / plots."""
from pathlib import Path
import pandas as pd,numpy as np,json
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
R=Path(__file__).resolve().parent; D=R/"results"
s=pd.read_csv(D/"summary.csv"); v=pd.read_csv(D/"scenario_results.csv"); p=pd.read_csv(D/"portfolios.csv")
assert np.allclose(v.retention,v.utility/v.oracle) and (v.retention.between(0,1+1e-8)).all()
keys=["dataset","budget","cap","method","split"]
assert np.allclose(s.set_index(keys).worst.sort_index(),v.groupby(keys).retention.min().sort_index())
assert (p.groupby(["dataset","budget","cap","method"]).size().reset_index(name="n").eval("n == budget")).all()
assert (p.groupby(["dataset","budget","cap","method","group"]).size().reset_index(name="n").eval("n <= cap")).all()
assert (s.primary_gap.dropna()<=1e-5).all()
t=s[s.split=="train"].pivot(index=["dataset","budget","cap"],columns="method",values="worst")
assert (t.maximin+1e-5>=t.nominal).all() and (t.maximin+1e-5>=t.family_mean).all()
# Independent ratio to unconstrained oracle, comparing different caps without denominator error.
uncon=v[v.cap==v.budget].drop_duplicates(["dataset","budget","scenario"])[["dataset","budget","scenario","oracle"]].rename(columns={"oracle":"unconstrained_oracle"})
q=v.merge(uncon,on=["dataset","budget","scenario"],validate="many_to_one")
q["unconstrained_retention"]=q.utility/q.unconstrained_oracle
q.groupby(keys).unconstrained_retention.min().rename("worst_unconstrained_retention").reset_index().to_csv(D/"absolute_tradeoff.csv",index=False)
app={"summary":json.loads(s.to_json(orient="records")),"scenarios":json.loads(v[["dataset","budget","cap","method","split","scenario","family","retention"]].to_json(orient="records",double_precision=8))}
(R/"docs/data.js").write_text("const DATA="+json.dumps(app,separators=(",",":"))+";")
# Plot all cap sweeps for representative budget, no unsupported extrapolation.
fig,ax=plt.subplots(1,2,figsize=(7.1,2.9),layout="constrained")
for a,(dataset,b,split) in zip(ax,[("Dubai",10,"train"),("Palo Alto",5,"test")]):
    subset=s[(s.dataset==dataset)&(s.budget==b)&(s.split==split)]
    for m,label,marker in [("nominal","Nominal","o"),("family_mean","Family mean","s"),("maximin","Maximin","^")]:
        w=subset[subset.method==m].sort_values("cap");a.plot(w.cap,100*w.worst,marker=marker,label=label)
    a.set_title(f"{dataset}: budget {b}");a.set_xticks(sorted(subset.cap.unique()));a.set_xlabel("Maximum per group");a.set_ylabel("Worst retention (%)");a.grid(alpha=.25)
ax[0].legend(fontsize=7,loc="best");fig.savefig(D/"retention_profiles.pdf");fig.savefig(D/"retention_profiles.png",dpi=170);plt.close(fig)
(D/"qa.json").write_text(json.dumps({"summary_rows":len(s),"scenario_rows":len(v),"portfolio_rows":len(p),"retention_identity":"PASS","group_cap_and_budget":"PASS","train_dominance_within_tolerance":"PASS","worst_recomputed":"PASS","max_solver_gap":float(s.primary_gap.max())},indent=2))
print((D/"qa.json").read_text())
