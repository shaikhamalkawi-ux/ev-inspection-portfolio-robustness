"""Restore pinned archives and generate private intermediates; never publish the intake."""
from pathlib import Path
import sys,json,urllib.request,hashlib,concurrent.futures
from swiss_aggregate import one,panel
def download(x,root):
 p=root/x['name']
 if not p.exists():
  with urllib.request.urlopen(urllib.request.Request(x['url'],headers={'User-Agent':'Mozilla/5.0'}),timeout=180) as r:
   with p.open('wb') as f:
    for b in iter(lambda:r.read(1024*1024),b''): f.write(b)
 with p.open('rb') as f: h=hashlib.file_digest(f,'sha256').hexdigest()
 assert p.stat().st_size==x['size'] and h==x['sha256'],f'Checksum mismatch: {p}'
 print('verified',p.name,flush=True)
def process_task(task):
 root,mo,ids=task
 a=one(task)
 p=Path(root)/f'{mo}.parquet'
 if p.exists():p.unlink()
 return a
def main():
 root=Path(sys.argv[1]);root.mkdir(parents=True,exist_ok=True)
 manifest=json.load(open(Path(__file__).with_name('swiss_download_manifest.json')))
 todo=[x for x in manifest if x['name'].startswith('2025-') or x['name']=='evse_details_2025-01.csv']
 assert len(todo)==13
 with concurrent.futures.ThreadPoolExecutor(max_workers=5) as e:list(e.map(lambda x:download(x,root),todo))
 m=panel(root);m.to_csv(root/'panel_private.csv',index=False)
 tasks=[(str(root),f'2025-{i:02d}',m.EvseID.tolist()) for i in range(1,13)]
 with concurrent.futures.ProcessPoolExecutor(max_workers=3) as e:audit=list(e.map(process_task,tasks))
 for k in ['source_rows','filtered_rows','unique_slots','duplicate_rows','conflicting_slots']:print(k,sum(x[k] for x in audit),flush=True)
if __name__=='__main__':main()
