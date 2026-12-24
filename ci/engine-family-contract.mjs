// Reviewed typed membership only; never creates an engine or infers a family.
export const engineFamilySection='engine-family-links';
const plain=x=>x!==null&&typeof x==='object'&&!Array.isArray(x)&&Object.getPrototypeOf(x)===Object.prototype;
const exact=(x,fields)=>plain(x)&&Object.keys(x).length===fields.length&&fields.every(k=>Object.hasOwn(x,k));
const text=x=>typeof x==='string'&&x.length>0&&x.length<=1000&&x.trim()===x&&!/[\u0000-\u001f\u007f\u202a-\u202e\u2066-\u2069]/u.test(x);
const id=x=>typeof x==='string'&&/^[A-Za-z0-9][A-Za-z0-9._:-]{0,159}$/.test(x);
const normal=x=>x.normalize('NFC').toLowerCase();
const literal=x=>text(x)&&!['unknown','n/a','na','none','not available','any','*','-','unspecified','tbd'].includes(normal(x));
const validYear=x=>Number.isInteger(x)&&x>=1886&&x<=2199;
function need(ok,msg){if(!ok)throw Error('engine-family-links: '+msg);}
function source(x){try{const u=new URL(x);return text(x)&&x.startsWith('https://')&&!u.username&&!u.password&&!u.port&&u.hostname.includes('.')&&u.pathname!=='/'&&!/\s|\\/.test(x);}catch{return false;}}
const fields=('recordType schemaVersion engineId engineName engineCode engineSource groupId make model modelYear manufacturerDesignation designationKind fuelType displacementCc powerKW referenceRegion engineMarketScope sourceIssuer sourceLocator evidenceAccess verifiedScope').split(' ');
const tupleKeys=('make model modelYear manufacturerDesignation designationKind fuelType displacementCc powerKW referenceRegion').split(' ');
const labels=r=>[r.en,r.ar,r.sv];
// Only known exact old scopes or canonical future reference tokens are accepted.
// Freely written markets are not proof; a new supported scope needs explicit review.
const scopes=new Map([
 ['SE/EU manufacturer documentation; availability varies','EU'],
 ['Europe; Volvo Netherlands support exact MY manufacturer reference; market availability varies; not proof of actual national-market sales','EU'],
 ['SE manufacturer reference; market availability varies; not national sales proof','SE'],
 ['EU manufacturer reference; market availability varies; not national sales proof','EU']
]);
// PROPOSAL ONLY: exact immutable Volvo legacy provenance literals, no fuzzy synonyms.
// Region marks manufacturer reference geography, never sale or actual fitted market.
const legacyVolvoScopes=new Map([
 ['Swedish manufacturer documentation; availability varies by market',['SE','se']],
 ['Swedish manufacturer documentation; availability varies by market; partial selection only',['SE','se']],
 ['Europe; Volvo Sweden support exact MY manufacturer reference; market availability varies; not proof of actual national-market sales',['EU','se']],
 ['Europe; Volvo Denmark support exact MY manufacturer reference; market availability varies; not proof of actual national-market sales',['EU','dk']],
 ['European manufacturer model-year reference; availability varies by market; verify actual vehicle',['EU','uk']]
]);
function allowedMarket(v,rowSource){
 if(scopes.get(v.engineMarketScope)===v.referenceRegion)return true;
 const scope=legacyVolvoScopes.get(v.engineMarketScope);
 if(!scope||v.make!=='Volvo'||scope[0]!==v.referenceRegion)return false;
 try{
  const e=new URL(v.engineSource),f=new URL(rowSource),parts=e.pathname.split('/');
  return e.hostname==='www.volvocars.com'&&f.hostname==='www.volvocars.com'&&parts[1]===scope[1]&&parts[2]==='support'&&parts[3]==='car'&&parts[4]===v.model.toLowerCase()&&parts[5]===String(v.modelYear)&&parts[6]==='article'&&!!parts[7]&&/^\/(?:se|intl|uk|de|it|fr)\/media\/press-releases\/[A-Za-z0-9]+\/$/.test(f.pathname);
 }catch{return false;}
}
const issuerDomains=new Map([
 ['Volvo',['volvocars.com']],
 ['Volkswagen',['volkswagen.de','volkswagen.se','volkswagen-newsroom.com']],
 ['Audi',['audi.de','audi.se','audi-mediacenter.com']],
 ['Škoda',['skoda-auto.com','skoda.se','skoda-storyboard.com']],
 ['SEAT',['seat.com','seat.se']],['BMW',['bmw.com','bmw.de','bmw.se','press.bmwgroup.com']],
 ['Ford',['ford.co.uk','ford.de','ford.se','media.ford.com']],
 ['Renault',['renault.com','renault.se','renault.fr','media.renault.com']],
 ['Toyota',['toyota.eu','toyota.co.uk','toyota.se','toyota-media.de']],
 ['Opel',['opel.de','opel.se','media.stellantis.com']],
 ['Honda',['honda.co.uk','honda.se','hondanews.eu']],
 ['Mercedes-Benz',['mercedes-benz.com','mercedes-benz.se','media.mercedes-benz.com']]
]);
function manufacturerSource(make,value){
 if(!source(value))return false;
 const hostname=new URL(value).hostname;
 return (issuerDomains.get(make)??[]).some(d=>hostname===d||hostname.endsWith('.'+d));
}
export function validateEngineFamilies(rows,engines){
 need(plain(rows)&&plain(engines),'invalid registry objects');
 const memberships=new Set(),groups=new Map(),tuples=new Map(),codes=new Set(),names=new Set();
 const engineRows=Object.values(engines);
 for(const [key,r] of Object.entries(rows)){
  need(exact(r,['id','en','ar','sv','source','values'])&&r.id===key&&id(key)&&labels(r).every(text),'invalid membership row');
  const v=r.values;
  need(exact(v,fields)&&v.recordType==='engine-family-membership'&&v.schemaVersion===1,'invalid membership type/fields');
  need(id(v.engineId)&&id(v.groupId)&&validYear(v.modelYear)&&Number.isInteger(v.displacementCc)&&v.displacementCc>0&&v.displacementCc<20000&&Number.isFinite(v.powerKW)&&v.powerKW>0&&v.powerKW<2000,'invalid identifiers/year/technical values');
  need(['engineName','engineCode','make','model','manufacturerDesignation','fuelType','sourceIssuer','sourceLocator','engineMarketScope'].every(k=>literal(v[k]))&&/^[A-Za-z0-9][A-Za-z0-9 ._/-]{0,79}$/.test(v.engineCode),'missing or invalid literal engine fields');
  need(['manufacturer-model-designation','manufacturer-engineering-family'].includes(v.designationKind)&&['EU','SE'].includes(v.referenceRegion)&&allowedMarket(v,r.source),'unverified market/designation');
  need(v.evidenceAccess==='public-manufacturer-reference'&&v.verifiedScope==='manufacturer-listed-alternative-not-installed-proof'&&v.sourceIssuer===v.make&&manufacturerSource(v.make,r.source)&&manufacturerSource(v.make,v.engineSource),'unverified evidence');
  need(Object.hasOwn(engines,v.engineId),'missing target');
  const e=engines[v.engineId],a=e?.values;
  need(e.id===v.engineId&&e.source===v.engineSource&&plain(a)&&a.make===v.make&&a.model===v.model&&a.name===v.engineName&&a.engineCode===v.engineCode&&a.fuelType===v.fuelType&&a.powerKW===v.powerKW,'target identity/technical mismatch');
  need(a.yearStart===v.modelYear&&a.yearEnd===v.modelYear,'target is not exact model year');
  const cc=['cc','displacementCC','displacementCc'].filter(k=>Object.hasOwn(a,k)).map(k=>a[k]);
  need(cc.length&&cc.every(x=>Number.isInteger(x)&&x===v.displacementCc),'target displacement absent/conflicting');
  const market=[a.marketScope,a.market].filter(x=>x!==undefined);
  need(market.length&&market.every(x=>x===v.engineMarketScope),'target market absent/conflicting');
  const contextRows=engineRows.filter(x=>x?.values?.make===v.make&&x.values.model===v.model&&x.values.yearStart<=v.modelYear&&x.values.yearEnd>=v.modelYear);
  const matches=contextRows.filter(x=>x.values.name===v.engineName);
  need(contextRows.filter(x=>typeof x.values.engineCode==='string'&&normal(x.values.engineCode)===normal(v.engineCode)).length===1,'code has multiple canonical variants');
  need(matches.length===1&&matches[0].id===v.engineId,'canonical name not uniquely resolved');
  const mb=JSON.stringify([v.engineId,v.modelYear]),gk=v.groupId,tk=JSON.stringify(tupleKeys.map(k=>typeof v[k]==='string'?normal(v[k]):v[k]));
  need(!memberships.has(mb),'duplicate engine membership');memberships.add(mb);
  need(!tuples.has(tk)||tuples.get(tk)===gk,'alias group ID');tuples.set(tk,gk);
  const old=groups.get(gk),identity=JSON.stringify([tk,labels(r),v.sourceIssuer]);
  need(!old||old.identity===identity,'group scope/labels/source mismatch');
  const ck=JSON.stringify([gk,normal(v.engineCode)]),nk=JSON.stringify([gk,normal(v.engineName)]);
  need(!codes.has(ck)&&!names.has(nk),'ambiguous duplicate code/name');codes.add(ck);names.add(nk);
  if(!old)groups.set(gk,{identity,members:[]});
  groups.get(gk).members.push(r);
 }
 return groups;
}
export function familyGroups(sections,context){
 if(!Object.hasOwn(sections,engineFamilySection))return [];
 const groups=validateEngineFamilies(sections[engineFamilySection],sections.engines);
 return [...groups.values()].map(g=>g.members).filter(ms=>ms.length>1&&ms[0].values.make===context.make&&ms[0].values.model===context.model&&ms[0].values.modelYear===Number(context.year));
}
