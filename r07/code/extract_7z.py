"""Use libarchive's streaming API to unpack exactly one .parquet member."""
import ctypes as C,ctypes.util
from pathlib import Path
a=C.CDLL(ctypes.util.find_library('archive'))
def bind(name,restype,args):
 f=getattr(a,name);f.restype=restype;f.argtypes=args;return f
p=C.c_void_p;i=C.c_int;sz=C.c_size_t
new=bind('archive_read_new',p,[]); filt=bind('archive_read_support_filter_all',i,[p]);fmt=bind('archive_read_support_format_all',i,[p]);opn=bind('archive_read_open_filename',i,[p,C.c_char_p,sz]);nxt=bind('archive_read_next_header',i,[p,C.POINTER(p)]);path=bind('archive_entry_pathname',C.c_char_p,[p]);rd=bind('archive_read_data',C.c_ssize_t,[p,p,sz]);free=bind('archive_read_free',i,[p]);err=bind('archive_error_string',C.c_char_p,[p])
def extract(src,dest):
 x=new();filt(x);fmt(x)
 try:
  if opn(x,str(src).encode(),1<<20)!=0:raise RuntimeError(err(x))
  e=p();found=0
  while nxt(x,C.byref(e))==0:
   name=path(e).decode()
   if not name.endswith('.parquet'):continue
   found+=1;buf=C.create_string_buffer(1<<20)
   with open(dest,'wb') as f:
    while True:
     n=rd(x,buf,len(buf))
     if n<0:raise RuntimeError(err(x))
     if n==0:break
     f.write(buf.raw[:n])
  if found!=1:raise ValueError('expected one parquet')
 finally:free(x)
if __name__=='__main__':
 import sys
 extract(Path(sys.argv[1]),Path(sys.argv[2]))
