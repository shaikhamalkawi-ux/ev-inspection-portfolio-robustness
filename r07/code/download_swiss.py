"""Download official repository objects; verify byte size and git blob SHA1."""
import urllib.request,json,concurrent.futures,hashlib,sys,time
from pathlib import Path
root=Path(sys.argv[1] if len(sys.argv)>1 else 'R07/intake');root.mkdir(exist_ok=True,parents=True)
def get(url):return urllib.request.urlopen(url,timeout=90).read()
base='https://api.github.com/repos/rudolphsanta/SwEVUL_dataset/contents/'
def listing(folder,name):
 p=root/name
 if not p.exists(): p.write_bytes(get(base+folder))
 return json.loads(p.read_text())
months=listing('Swiss-EVChg-Data_Parquet','swiss_months.json')
details=listing('Infrastructure-Digest/monthly_evse_details','swiss_details.json')
todo=[v for v in months if v['name'].startswith('2025-')]+[v for v in details if '2025-01' in v['name']]
def download(v):
 p=root/v['name']
 for attempt in range(3):
  try:
   if not p.exists() or p.stat().st_size!=v['size']:
    b=get(v['download_url']); assert len(b)==v['size']; p.write_bytes(b)
   b=p.read_bytes(); assert hashlib.sha1(('blob '+str(len(b))+'\0').encode()+b).hexdigest()==v['sha']
   return dict(name=p.name,size=len(b),sha256=hashlib.sha256(b).hexdigest(),git_blob=v['sha'],url=v['download_url'])
  except Exception as e:
   print('retry',v['name'],str(e),flush=True);time.sleep(2)
 raise RuntimeError(v['name'])
out=[]
with concurrent.futures.ThreadPoolExecutor(max_workers=5) as ex:
 for v in ex.map(download,todo):
  print(v['name'],v['size'],'verified',flush=True);out.append(v);(root/'swiss_download_manifest.json').write_text(json.dumps(out,indent=2))
