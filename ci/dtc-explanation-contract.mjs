export const EXPLANATION_ROUTES=['dtc-explain-p','dtc-explain-b','dtc-explain-c','dtc-explain-u','dtc-explain-oem'];
export const explanationKey=x=>{const raw=String(x??'').trim().toUpperCase();return raw.replace(/[-:\s]/g,'');};
const langs=['ar','en','sv'], plain=x=>x&&typeof x==='object'&&!Array.isArray(x);
const exact=(x,keys)=>plain(x)&&Object.keys(x).length===keys.length&&keys.every(k=>Object.hasOwn(x,k));
const clean=(x,max=1400)=>typeof x==='string'&&x.trim()===x&&x.length>0&&x.length<=max&&!/[\x00-\x1f\x7f\u202a-\u202e\u2066-\u2069]/u.test(x);
const canon=x=>String(x??'').trim().toLowerCase();
const link=x=>{try{const u=new URL(x);return clean(x,800)&&u.protocol==='https:'&&!!u.hostname&&!u.username&&!u.password&&!/\\|\s/.test(x)}catch{return false}};
const assert=(c,m)=>{if(!c)throw Error(m)};
const fixed=new Set(['P0420','P0117','B108107','C00312F','U0100']);
const dynamic=new Set(['signal-low','signal-high','signal-erratic','communication-missing','mechanical-movement']);
const year=x=>Number.isInteger(x)&&x>=1886&&x<=2199;
const scopeValid=s=>exact(s,['make','models','from','to','ecu','market','engineCode'])&&clean(s.make,80)&&Array.isArray(s.models)&&s.models.length>0&&s.models.length<=30&&s.models.every(x=>clean(x,100))&&new Set(s.models.map(canon)).size===s.models.length&&year(s.from)&&year(s.to)&&s.from<=s.to&&clean(s.ecu,80)&&(s.market===null||clean(s.market,40))&&(s.engineCode===null||clean(s.engineCode,80))&&![s.make,s.ecu,...s.models].some(x=>['any','unknown','*'].includes(canon(x)));
const copyValid=c=>exact(c,langs)&&langs.every(l=>exact(c[l],['definition','meaning','detected','causes','note'])&&['definition','meaning','detected','note'].every(k=>clean(c[l][k]))&&Array.isArray(c[l].causes)&&c[l].causes.length>=1&&c[l].causes.length<=6&&c[l].causes.every(x=>clean(x)));
function diagramValid(d,key){
 if(d===null)return true;
 if(typeof d==='string')return fixed.has(d)&&d===key;
 return exact(d,['kind','component','receiver'])&&dynamic.has(d.kind)&&exact(d.component,langs)&&exact(d.receiver,langs)&&langs.every(l=>clean(d.component[l],80)&&clean(d.receiver[l],80));
}
export function validateExplanationData(d){
 assert(exact(d,['schemaVersion','records'])&&d.schemaVersion===1&&Array.isArray(d.records)&&d.records.length<=10000,'Invalid explanation release');
 const seen=new Map();
 for(const r of d.records){
  assert(plain(r)&&Object.keys(r).every(k=>['key','code','original','diagram','scope','sources','copy'].includes(k))&&clean(r.code,40)&&/^[A-Z0-9]+(?:[-:][A-Z0-9]+)*$/.test(r.code)&&/^(?:[PBCU][0-9A-F]{4}(?:[0-9A-F]{2})?|[A-Z0-9]{3,24})$/.test(r.key)&&explanationKey(r.code)===r.key&&clean(r.original)&&copyValid(r.copy)&&r.original===r.copy.en.definition,'Invalid explanation row');
  assert(Array.isArray(r.sources)&&r.sources.length>=1&&r.sources.length<=12&&r.sources.every(s=>exact(s,['label','url'])&&clean(s.label,180)&&link(s.url)),'Invalid evidence');
  assert(r.scope?scopeValid(r.scope):(!Object.hasOwn(r,'scope')||r.scope===null)&&/^(?:P[02][0-9A-F]{3}|[BCU]0[0-9A-F]{3})$/.test(r.key),'Missing precise manufacturer scope');
  assert(diagramValid(r.diagram,r.key),'Unapproved diagram');
  const prior=seen.get(r.key)||[];
  for(const p of prior){
   const a=p.scope,b=r.scope;
   assert(a&&b,'Generic and manufacturer duplicates');
   const compatible=(x,y)=>!x||!y||canon(x)===canon(y);
   const overlap=canon(a.make)===canon(b.make)&&canon(a.ecu)===canon(b.ecu)&&compatible(a.market,b.market)&&compatible(a.engineCode,b.engineCode)&&a.models.some(m=>b.models.some(n=>canon(m)===canon(n)))&&a.from<=b.to&&b.from<=a.to;
   // Distinct ECUs are retained; lookup refuses ambiguous matches when the scanner ECU is unknown.
   assert(!overlap,'Ambiguous manufacturer applicability');
  }
  prior.push(r);seen.set(r.key,prior);
 }
 return d.records;
}
export function explainRoute(r){return r.scope?'dtc-explain-oem':'dtc-explain-'+r.key[0].toLowerCase();}
export function explanationRowsFromSections(sections){
 const count=EXPLANATION_ROUTES.filter(k=>Object.hasOwn(sections,k)).length;
 if(!count)return null;
 assert(count===EXPLANATION_ROUTES.length,'Incomplete explanation registry');
 const records=[];
 for(const route of EXPLANATION_ROUTES){
  const table=sections[route];assert(plain(table),'Invalid explanation route');
  for(const [id,row] of Object.entries(table)){
   assert(exact(row,['id','en','ar','sv','source','values'])&&id===row.id&&/^[A-Za-z0-9][A-Za-z0-9._:-]{0,159}$/.test(id)&&exact(row.values,['schemaVersion','record'])&&row.values.schemaVersion===1,'Invalid explanation record envelope');
   const r=row.values.record;
   assert(plain(r)&&explainRoute(r)===route&&row.source===r.sources?.[0]?.url&&langs.every(l=>row[l]===r.copy?.[l]?.definition),'Scope/route/evidence mismatch');
   records.push(r);
  }
 }
 return validateExplanationData({schemaVersion:1,records});
}
export function findExplanation(rows,code,v){
 const candidates=rows.filter(r=>r.key===explanationKey(code));
 const matched=candidates.filter(r=>!r.scope||(canon(v.make)===canon(r.scope.make)&&r.scope.models.some(m=>canon(m)===canon(v.model))&&year(Number(v.year))&&Number(v.year)>=r.scope.from&&Number(v.year)<=r.scope.to&&(!v.ecu||canon(v.ecu)===canon(r.scope.ecu))&&(!r.scope.market||!v.market||canon(v.market)===canon(r.scope.market))&&(!r.scope.engineCode||!v.engineCode||canon(v.engineCode)===canon(r.scope.engineCode))));
 return matched.length===1?matched[0]:null;
}
