(function(root){
"use strict";
const headers=['asset','group','historical_risk','current_risk','anchor','candidate','historical_activity','current_activity','historical_activity2','current_activity2'];
const error=m=>{throw new Error(m)};
function csv(text){
 text=text.replace(/^\uFEFF/,''); let line=text.split(/\r?\n/,1)[0],sep=line.includes(';')&&!line.includes(',')?';':',';
 let rows=[],row=[],field='',quoted=false,closed=false;
 for(let i=0;i<text.length;i++){let z=text[i];
   if(quoted){if(z==='"'){if(text[i+1]==='"'){field+='"';i++}else{quoted=false;closed=true}}else field+=z;continue}
   if(closed&&z!==sep&&z!=='\n'&&z!=='\r')error('Unexpected character after closing CSV quote.');
   if(z==='"'){if(field)error('Unexpected CSV quote.');quoted=true}
   else if(z===sep){row.push(field);field='';closed=false}
   else if(z==='\r'||z==='\n'){if(z==='\r'&&text[i+1]==='\n')i++;row.push(field);rows.push(row);row=[];field='';closed=false}
   else field+=z;
 }
 if(quoted)error('Unclosed CSV quote.');
 if(field||row.length||closed){row.push(field);rows.push(row)}
 return rows;
}
function table(matrix){
 let m=matrix.filter(r=>r.some(x=>String(x??'').trim()!==''));
 if(m.length<2)error('A header and at least one asset row are required.');
 const head=m[0].map(x=>String(x??'').trim().toLowerCase());
 const h=headers.map(x=>head.indexOf(x));
 if(h.slice(0,6).some(x=>x<0))error('Use the template headers: '+headers.slice(0,6).join(', '));
 if([6,8].some(i=>(h[i]>=0)!==(h[i+1]>=0)))error('Optional activity columns must appear in historical/current pairs.');
 if(head.filter(Boolean).some((x,i,a)=>a.indexOf(x)!==i))error('Duplicate column header.');
 if(m.length>301)error('At most 300 asset rows.');
 function flag(s){s=String(s??'').trim().toLowerCase();if(['1','true','yes','y','x'].includes(s))return true;if(['0','false','no','n',''].includes(s))return false;error('List membership must be 1/0 or yes/no.')}
 return m.slice(1).map(r=>{let z={};headers.forEach((key,i)=>{let v=h[i]===-1?'':String(r[h[i]]??'').trim();z[key]=i===4||i===5?flag(v):v});return z});
}
const decoder=new TextDecoder('utf-8',{fatal:true});
const ld=(o,k)=>o?.elements?.filter(x=>x.type==='element'&&x.name.split(':').pop()===k)??[];
const one=(o,k)=>ld(o,k)[0];
function xml(s){
 if(/<!\s*(DOCTYPE|ENTITY)/i.test(s))error('Unsupported XML declarations.');
 const parser=typeof module!=='undefined'?require('xml-js'):root;
 if(!parser)error('Workbook reader unavailable.');
 return parser.xml2js(s,{compact:false,ignoreComment:true,ignoreDeclaration:true,ignoreInstruction:true});
}
function val(o){return (o?.elements??[]).filter(x=>x.type==='text'||x.type==='cdata').map(x=>x.text??x.cdata??'').join('')}
function texts(o){return (o?.elements??[]).map(e=>e.type==='element'?(e.name.split(':').pop()==='t'?val(e):texts(e)):'').join('')}
function zip(buf){
 const u=new Uint8Array(buf),dv=new DataView(u.buffer,u.byteOffset,u.byteLength);
 const get16=i=>dv.getUint16(i,true),get32=i=>dv.getUint32(i,true);
 if(u.length<22||u.length>5*1024*1024)error('Excel workbook must be a valid .xlsx under 5 MB.');
 let end=-1;for(let i=u.length-22;i>=Math.max(0,u.length-65557);i--)if(get32(i)===0x06054b50&&i+22+get16(i+20)===u.length){end=i;break}
 if(end<0||get16(end+4)!==0||get16(end+6)!==0)error('Unsupported ZIP structure.');
 let n=get16(end+10),at=get32(end+16),entries=new Map();
 if(n>300||at>=end)error('Workbook ZIP is too large or invalid.');
 for(let i=0;i<n;i++){
   if(at+46>end||get32(at)!==0x02014b50)error('Invalid workbook directory.');
   let flags=get16(at+8),method=get16(at+10),size=get32(at+24),packed=get32(at+20),len=get16(at+28),extra=get16(at+30),comment=get16(at+32),offset=get32(at+42);
   let name=decoder.decode(u.slice(at+46,at+46+len));if(entries.has(name))error('Duplicate workbook ZIP path.');
   entries.set(name,{flags,method,size,packed,offset});at+=46+len+extra+comment;
 }
 return async function read(name,optional=false){
   let e=entries.get(name);if(!e){if(optional)return null;error('Missing workbook part: '+name);}
   let {flags,method,size,packed,offset}=e;
   if(flags&1||size>4*1024*1024||offset+30>u.length||get32(offset)!==0x04034b50||![0,8].includes(method))error('Unsupported or oversized workbook part.');
   let start=offset+30+get16(offset+26)+get16(offset+28);
   if(start+packed>u.length)error('Truncated workbook part.');
   let bytes=u.slice(start,start+packed);
   if(method===8){let stream=new Blob([bytes]).stream().pipeThrough(new DecompressionStream('deflate-raw'));let reader=stream.getReader(),chunks=[],total=0;while(true){let {value,done}=await reader.read();if(done)break;total+=value.length;if(total>4*1024*1024||total>size){await reader.cancel();error('Oversized workbook XML.')}chunks.push(value)}bytes=new Uint8Array(total);let a=0;for(let x of chunks){bytes.set(x,a);a+=x.length}}
   if(bytes.length!==size)error('Workbook size mismatch.');
   return decoder.decode(bytes);
 };
}
function path(target){if(!target||/^[a-z]+:/i.test(target)||target.includes('\\'))error('Unsupported workbook relationship.');let parts=(target.startsWith('/')?target.slice(1):'xl/'+target).split('/'),out=[];for(let x of parts){if(x==='..'){if(!out.length)error('Invalid workbook path.');out.pop()}else if(x&&x!=='.')out.push(x)}return out.join('/')}
async function xlsx(buf){
 const read=zip(buf),work=one(xml(await read('xl/workbook.xml')),'workbook'),sheet=ld(one(work,'sheets'),'sheet')[0];
 if(!sheet)error('Workbook has no sheet.');
 const rid=sheet.attributes?.['r:id']??Object.entries(sheet.attributes??{}).find(([k])=>k.endsWith(':id'))?.[1];
 const rels=ld(one(xml(await read('xl/_rels/workbook.xml.rels')),'Relationships'),'Relationship');
 const rel=rels.find(x=>x.attributes?.Id===rid);
 if(!rel||rel.attributes?.TargetMode==='External'||!rel.attributes?.Type?.endsWith('/worksheet'))error('The first sheet must be a worksheet.');
 const part=one(xml(await read(path(rel.attributes.Target))),'worksheet');
 const sr=rels.find(x=>x.attributes?.Type?.endsWith('/sharedStrings'));
 const shared=sr?ld(one(xml(await read(path(sr.attributes.Target))),'sst'),'si').map(texts):[];
 const matrix=[];
 for(let row of ld(one(part,'sheetData'),'row')){
   let rr=[];
   for(const cell of ld(row,'c')){
     const a=cell.attributes??{},match=/^([A-Z]+)[0-9]+$/.exec(a.r??'');if(!match)error('Invalid Excel cell address.');
     let col=0;for(let c of match[1])col=col*26+c.charCodeAt(0)-64;col--;
     if(col>=100){if(one(cell,'v')||one(cell,'is')||one(cell,'f'))error('Use only the template columns.');continue;}
     if(one(cell,'f'))error('Formula cells are not accepted. Paste values before importing.');
     let v=val(one(cell,'v'));
     if(a.t==='s'){if(!/^\d+$/.test(v)||shared[Number(v)]===undefined)error('Invalid shared string.');v=shared[Number(v)]}
     else if(a.t==='inlineStr')v=texts(one(cell,'is'));
     else if(a.t==='e')error('Excel error cell: replace it with a valid value.');
     rr[col]=v;
   }
   matrix.push(rr);if(matrix.length>1000)error('Limit workbook to 300 asset rows plus header.');
 }
 return matrix;
}
async function file(f){if(f.size>5*1024*1024)error('File limit: 5 MB.');if(/\.csv$/i.test(f.name))return table(csv(await f.text()));if(/\.xlsx$/i.test(f.name))return table(await xlsx(await f.arrayBuffer()));error('Save your spreadsheet as .xlsx or .csv (not legacy .xls).')}
const api={headers,csv,table,xlsx,file};if(typeof module!=='undefined')module.exports=api;else root.R08Import=api;
})(typeof window!=='undefined'?window:this);
