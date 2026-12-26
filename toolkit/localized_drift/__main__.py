import json,argparse
from . import audit_case
p=argparse.ArgumentParser(description="Retrospective exact local-drift audit from JSON")
p.add_argument("case",help="JSON case from examples or your own schema")
p.add_argument("--output",help="Optional output JSON file")
a=p.parse_args()
try:
    with open(a.case,encoding="utf-8") as f: r=audit_case(json.load(f))
    out=json.dumps(r,indent=2,allow_nan=False)
    if a.output:
        with open(a.output,"w",encoding="utf-8") as f:f.write(out+"\n")
    else:print(out)
except (ValueError,KeyError,TypeError,OverflowError) as ex:p.error(str(ex))
