// Independent transmission directory: namespaced OEM designation once, many exact source-offering links.
const TYPES=new Set(['manual','automatic','cvt','dual-clutch','e-cvt','amt','single-speed']);
const plain=x=>x&&typeof x==='object'&&!Array.isArray(x);
const text=x=>typeof x==='string'&&x.trim()===x&&x.length>0&&x.length<=512&&!/[\x00-\x1f\x7f\u202a-\u202e\u2066-\u2069]/u.test(x);
const code=x=>text(x)&&/^[a-z0-9 ._+\/-]{1,50}$/i.test(x)&&!['unknown','any','n/a','*'].includes(x.toLowerCase());
const idText=x=>text(x)&&/^[a-z0-9][a-z0-9._:-]{0,159}$/i.test(x);
const norm=x=>String(x??'').normalize('NFC').trim().toLowerCase();
const exact=(v,required,optional)=>plain(v)&&required.every(k=>Object.hasOwn(v,k))&&Object.keys(v).every(k=>required.includes(k)||optional.includes(k));
const url=x=>{try{const u=new URL(x);return text(x)&&u.protocol==='https:'&&!!u.hostname&&!u.username&&!u.password&&!u.port}catch{return false}};
const texts=x=>Array.isArray(x)&&x.length<=20&&x.every(text);
const urls=x=>Array.isArray(x)&&x.length>0&&x.length<=20&&x.every(url);
const declared=x=>['gearbox-master','gearbox-fitment'].includes(x?.values?.recordType);
export function isGearboxDirectoryRow(row){return declared(row)}
function require(check,msg){if(!check)throw new Error('Gearbox directory: '+msg)}
export function validateGearboxDirectory(rows={},engines={}){
 require(plain(rows)&&plain(engines),'invalid transmissions/engines section');
 const catalog=new Map(),fitments=[],identities=new Set(),links=new Set();
 for(const [id,row] of Object.entries(rows)){
  if(!declared(row)){
   require(!row?.values?.recordType,'unknown tagged transmissions record');
   continue;
  }
  require(plain(row)&&row.id===id&&idText(id)&&['en','ar','sv'].every(k=>text(row[k]))&&url(row.source)&&row.values.schemaVersion===1,'invalid identity/source/version');
  const v=row.values;
  if(v.recordType==='gearbox-master'){
   require(exact(v,['recordType','schemaVersion','codeAuthority','gearboxCode','transmissionType','codeResolution','code','supplierConfirmed'],['family','speeds','classificationSource','supplier','variant'])&&text(v.codeAuthority)&&code(v.gearboxCode)&&v.code===v.gearboxCode&&TYPES.has(v.transmissionType)&&['oem-designation','family-group-ambiguous'].includes(v.codeResolution),'invalid master');
   require(typeof v.supplierConfirmed==='boolean'&&(!v.supplierConfirmed&&!Object.hasOwn(v,'supplier')||v.supplierConfirmed&&text(v.supplier)),'unconfirmed supplier');
   for(const k of ['family','variant'])if(Object.hasOwn(v,k))require(text(v[k]),'invalid '+k);
   if(Object.hasOwn(v,'classificationSource'))require(url(v.classificationSource),'invalid classification source');
   if(Object.hasOwn(v,'speeds'))require(Number.isInteger(v.speeds)&&v.speeds>=1&&v.speeds<=12,'invalid speeds');
   const k=[v.codeAuthority,v.gearboxCode,v.variant??''].map(norm).join('|');require(!identities.has(k),'duplicate master identity');identities.add(k);catalog.set(id,{id,source:row.source,...v});
  }else{
   const required=['recordType','schemaVersion','gearboxId','engineId','make','model','modelYear','yearBasis','engineName','gearboxCode','transmissionType','sourceTransmissionType','sourceMarketScope','conditions','alternativeConditions','sourceOfferings','supportingSources','sourceLocator','fitmentStatus'];
   require(exact(v,required,['engineCode','powerKW'])&&idText(v.gearboxId)&&idText(v.engineId)&&text(v.make)&&text(v.model)&&Number.isInteger(v.modelYear)&&v.modelYear>=1886&&v.modelYear<=2199&&text(v.yearBasis)&&!/(?:calendar.year|registration.year|production.interval|not claimed)/i.test(v.yearBasis)&&text(v.engineName)&&code(v.gearboxCode)&&TYPES.has(v.transmissionType)&&TYPES.has(v.sourceTransmissionType)&&text(v.sourceMarketScope)&&texts(v.conditions)&&Array.isArray(v.alternativeConditions)&&v.alternativeConditions.length<=20&&v.alternativeConditions.every(texts)&&texts(v.sourceOfferings)&&v.sourceOfferings.length>0&&urls(v.supportingSources)&&v.supportingSources.includes(row.source)&&text(v.sourceLocator)&&v.fitmentStatus==='manufacturer-listed candidate, verify gearbox label; not installed vehicle proof','invalid fitment');
   if(Object.hasOwn(v,'engineCode'))require(code(v.engineCode),'invalid engine code');
   if(Object.hasOwn(v,'powerKW'))require(typeof v.powerKW==='number'&&Number.isFinite(v.powerKW)&&v.powerKW>0,'invalid power');
   const e=engines[v.engineId]?.values;
   require(e&&norm(e.make)===norm(v.make)&&norm(e.model)===norm(v.model)&&e.name===v.engineName&&v.modelYear>=e.yearStart&&v.modelYear<=e.yearEnd&&(!Object.hasOwn(v,'engineCode')||e.engineCode===v.engineCode)&&(!Object.hasOwn(v,'powerKW')||e.powerKW===v.powerKW),'fitment does not match exact immutable engine');
   const k=[v.gearboxId,v.engineId,v.modelYear].join('|');require(!links.has(k),'duplicate fitment');links.add(k);
   fitments.push({id,source:row.source,...v});
  }
 }
 for(const f of fitments){
  const g=catalog.get(f.gearboxId);
  require(g&&g.gearboxCode===f.gearboxCode&&g.transmissionType===f.transmissionType,'orphan or mismatched master');
  require(f.sourceTransmissionType===f.transmissionType||(g.codeAuthority==='Volvo'&&g.gearboxCode==='MPS6'&&g.transmissionType==='dual-clutch'&&f.sourceTransmissionType==='automatic'&&url(g.classificationSource)),'unexplained source type conflict');
 }
 return {catalog,fitments};
}
export function gearboxOptionsFromDirectory(rows,engineRows,vehicle,selected){
 const {catalog,fitments}=validateGearboxDirectory(rows??{},engineRows??{});
 if(!selected||selected==='__manual__'||!vehicle.make||!vehicle.model||!vehicle.year)return [];
 const matches=Object.values(engineRows??{}).filter(r=>{const v=r.values;return norm(v.make)===norm(vehicle.make)&&norm(v.model)===norm(vehicle.model)&&v.name===selected&&Number(vehicle.year)>=v.yearStart&&Number(vehicle.year)<=v.yearEnd&&(!vehicle.engineCode||!v.engineCode||norm(v.engineCode)===norm(vehicle.engineCode))});
 if(matches.length!==1)return [];
 const out=new Map();
 for(const f of fitments){
  if(f.engineId!==matches[0].id||String(f.modelYear)!==String(vehicle.year))continue;
  const g=catalog.get(f.gearboxId);
  if(g.codeResolution!=='oem-designation')continue; // grouped or ambiguous designations must not populate the actual selected code.
  out.set(g.id,{id:g.id,code:g.gearboxCode,type:g.transmissionType,namespace:g.codeAuthority,...(g.supplierConfirmed?{manufacturer:g.supplier}:{}),...(g.family?{family:g.family}:{}),...(g.variant?{variant:g.variant}:{}),...(g.speeds?{speeds:g.speeds}:{}),referenceSource:f.source,conditions:f.conditions,alternativeConditions:f.alternativeConditions,sourceMarketScope:f.sourceMarketScope,sourceTransmissionType:f.sourceTransmissionType,referenceOnly:true});
 }
 return [...out.values()];
}
