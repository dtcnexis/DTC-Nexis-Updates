import {validateGuide,renderGuide,externalSymptomLinks} from './symptom-guides.mjs';
export const symptomSection='symptom-diagnostics';
const lang=['ar','en','sv'];
const plain=v=>v&&typeof v==='object'&&!Array.isArray(v);
const keys=(v,ks)=>plain(v)&&Object.keys(v).length===ks.length&&ks.every(k=>Object.hasOwn(v,k));
const text=(v,max=1000)=>typeof v==='string'&&v.trim()===v&&v.length>0&&v.length<=max&&!/[\x00-\x1f\x7f\u202a-\u202e\u2066-\u2069]/u.test(v);
const localized=v=>keys(v,lang)&&lang.every(k=>text(v[k]));
const norm=v=>typeof v==='string'?v.normalize('NFKC').trim().toLocaleLowerCase('und'):'';
const equal=(a,b)=>norm(a)!==''&&norm(a)===norm(b);
const stable=v=>typeof v==='string'&&/^[a-z][a-z0-9_-]{2,79}$/.test(v);
function safeUrl(s){try{const u=new URL(s);return text(s)&&u.protocol==='https:'&&!!u.hostname&&!u.username&&!u.password&&!/\s|\\/.test(s)}catch{return false}}
const assert=(ok,message)=>{if(!ok)throw Error(message)};
const year=v=>Number.isInteger(v)&&v>=1886&&v<=2199;
const knownOrNull=v=>v===null||text(v)&&!['unknown','*','any'].includes(norm(v));
function validScope(s){return keys(s,['make','model','modelYear','market','engineCode'])&&['make','model'].every(k=>text(s[k])&&!['unknown','*','any'].includes(norm(s[k])))&&knownOrNull(s.market)&&knownOrNull(s.engineCode)&&year(s.modelYear)}
const privacySafe = s=>text(s)&&!/@|\b[A-HJ-NPR-Z0-9]{17}\b|\b(?:\d[ ()+.-]*){9,}\b/i.test(s);
export function validateSymptoms(rows,components={}){
 assert(plain(rows),'Invalid symptom catalogue');
 const groups=new Set(),symptoms=new Set(),caseKeys=new Set(),guideKeys=new Set();
 const all=Object.entries(rows);
 for(const [id,r] of all){
  assert(keys(r,['id','en','ar','sv','source','values'])&&r.id===id&&stable(id)&&lang.every(k=>text(r[k]))&&safeUrl(r.source),'Invalid symptom row');
  const v=r.values;assert(plain(v)&&v.schemaVersion===1,'Invalid symptom schema');
  if(v.kind==='group'){
   assert(keys(v,['schemaVersion','kind','order'])&&Number.isInteger(v.order)&&v.order>=0&&v.order<=999,'Invalid symptom group');
   assert(!groups.has(id),'Duplicate group');groups.add(id);
  }else if(v.kind==='symptom'){
   assert(keys(v,['schemaVersion','kind','groupId','synonyms'])&&stable(v.groupId)&&keys(v.synonyms,lang)&&lang.every(k=>Array.isArray(v.synonyms[k])&&v.synonyms[k].length<=20&&v.synonyms[k].every(a=>text(a,120))),'Invalid symptom option');
   symptoms.add(id);
  }else if(v.kind==='guide'){validateGuide(v);for(const key of v.symptomIds){assert(!guideKeys.has(key),'Duplicate generic guide symptom');guideKeys.add(key);}}else{
   assert(v.kind==='case'&&keys(v,['schemaVersion','kind','symptomId','scope','confirmedRepair','scopeLevel','caseContext','confirmationDate','findings','successfulFix','componentIds','codes'])&&stable(v.symptomId)&&validScope(v.scope)&&v.confirmedRepair===true&&['engine','vehicle'].includes(v.scopeLevel)&&(v.scopeLevel==='engine'?v.scope.engineCode!==null:v.scope.engineCode===null)&&localized(v.caseContext)&&/^\d{4}-\d{2}-\d{2}$/.test(v.confirmationDate)&&!Number.isNaN(Date.parse(v.confirmationDate))&&localized(v.findings)&&localized(v.successfulFix)&&lang.every(k=>[r[k],v.caseContext[k],v.findings[k],v.successfulFix[k]].every(privacySafe))&&Array.isArray(v.componentIds)&&v.componentIds.length<=30&&v.componentIds.every(stable)&&Array.isArray(v.codes)&&v.codes.length<=30&&v.codes.every(c=>typeof c==='string'&&/^(?:[PBCUD][0-9A-F]{4,8}|[0-9]{3,8})$/.test(c)),'Invalid confirmed case');
   assert(new Set(v.componentIds).size===v.componentIds.length&&new Set(v.codes).size===v.codes.length,'Duplicate case links');
   const key=JSON.stringify([v.symptomId,v.scope,v.findings.en,v.successfulFix.en]);assert(!caseKeys.has(key),'Duplicate repair case');caseKeys.add(key);
  }
 }
 for(const [,r] of all){const v=r.values;if(v.kind==='symptom')assert(groups.has(v.groupId),'Unknown symptom group');
 if(v.kind==='guide')for(const sym of v.symptomIds)assert(symptoms.has(sym),'Unknown guide symptom');
 if(v.kind==='case'){assert(symptoms.has(v.symptomId),'Unknown case symptom');if(v.scopeLevel==='vehicle')assert(['chassis_brakes','lighting_comfort','electrical_charging'].includes(rows[v.symptomId].values.groupId),'Engine data required for powertrain case');for(const id of v.componentIds)assert(components[id]?.values?.kind==='type','Unknown case component identity');}}
 return rows;
}
export function symptomIndex(rows={},components={}){
 validateSymptoms(rows,components);
 const groups=[],symptoms=[],cases=[],guides=[];
 for(const row of Object.values(rows)){const kind=row.values.kind;if(kind==='group')groups.push(row);else if(kind==='symptom')symptoms.push(row);else if(kind==='guide')guides.push(row);else cases.push(row);}
 groups.sort((a,b)=>a.values.order-b.values.order||a.id.localeCompare(b.id));
 return {groups,symptoms,cases,guides};
}
export function matchSymptoms(catalog,{groupId='',symptomId='',query='',vehicle={},language='en'}){
 const q=norm(query).slice(0,200);
 const choices=catalog.symptoms.filter(r=>!groupId||r.values.groupId===groupId);
 // Exact preset or exact phrase/whole-word inclusion; no AI or speculative matching.
 const wordBoundary=(hay,phrase)=>{let at=hay.indexOf(phrase);const word=/[\p{L}\p{N}]/u;while(at>=0){const before=hay[at-1]??'',after=hay[at+phrase.length]??'';if(!word.test(before)&&!word.test(after))return true;at=hay.indexOf(phrase,at+1)}return false};
 const found=choices.filter(r=>symptomId?r.id===symptomId:q&&[r[language],...(r.values.synonyms[language]??[])].map(norm).some(p=>p&&wordBoundary(q,p)));
 const ids=new Set(found.map(r=>r.id));
 const cases=catalog.cases.filter(r=>{const s=r.values.scope;return ids.has(r.values.symptomId)&&equal(s.make,vehicle.make)&&equal(s.model,vehicle.model)&&s.modelYear===Number(vehicle.year)&&(s.market===null||equal(s.market,vehicle.market))&&(s.engineCode===null||equal(s.engineCode,vehicle.engineCode))});
 return {symptoms:found,cases,guides:(catalog.guides??[]).filter(r=>r.values.symptomIds.some(id=>ids.has(id)))};
}
export const symptomCard={id:'symptom-diagnosis',section:'guide',title:{ar:'تشخيص الأعطال حسب الأعراض',en:'Diagnosis by symptoms',sv:'Feldiagnos efter symptom'},query:'vehicle symptom diagnostics',art:'assets/cards/vehicleSystems.webp',localAction:'symptom-diagnosis'};
export const symptomDescription={ar:'اختر العَرَض أو صف المشكلة، واتبع الفحوص الأولية عند توفرها. الحالات المؤكدة الخاصة بالسيارة تُعرض بشكل منفصل.',en:'Select a symptom or describe the problem to follow available initial checks and see separate matching repair cases.',sv:'Välj symptom eller beskriv problemet för att följa tillgängliga grundkontroller och se matchande reparationsfall separat.'};
const ui={
 ar:{group:'مجموعة الأعراض',any:'جميع المجموعات',symptom:'العَرَض',choose:'اختر عَرَضاً',query:'وصف المشكلة (اختياري)',search:'بحث في المكتبة',noVehicle:'الفحوص العامة متاحة دون اختيار سيارة؛ اختر السيارة وسنتها لعرض الحالات الخاصة بها.',noMatch:'لا توجد حالياً حالة إصلاح مؤكدة تطابق السيارة والعَرَض.',chooseSymptom:'اختر عَرَضاً أو اكتب وصفاً للبحث.',noTerm:'لم يتم التعرف على عَرَض موثّق من الوصف. اختر من القائمة.',found:'الأعراض المطابقة',cases:'حالات الإصلاح المؤكدة',findings:'نتائج الفحص',fix:'الإصلاح الناجح',source:'المرجع',scope:'هذه حالة موثّقة، وليست تشخيصاً مؤكداً لسيارتك.'},
 en:{group:'Symptom group',any:'All groups',symptom:'Symptom',choose:'Choose symptom',query:'Describe the problem (optional)',search:'Search the library',noVehicle:'General checks are available without a vehicle. Select the vehicle and year to match specific repair cases.',noMatch:'No confirmed repair case currently matches this vehicle and symptom.',chooseSymptom:'Select a symptom or describe the problem.',noTerm:'No documented symptom phrase matched. Select from the list.',found:'Matching symptoms',cases:'Confirmed repair cases',findings:'Findings',fix:'Successful repair',source:'Reference',scope:'A documented case, not a confirmed diagnosis of your vehicle.'},
 sv:{group:'Symptomgrupp',any:'Alla grupper',symptom:'Symptom',choose:'Välj symptom',query:'Beskriv problemet (valfritt)',search:'Sök i biblioteket',noVehicle:'Allmänna kontroller är tillgängliga utan fordonsval. Välj fordon och årsmodell för matchande reparationsfall.',noMatch:'Inget bekräftat reparationsfall matchar ännu fordonet och symptomet.',chooseSymptom:'Välj ett symptom eller beskriv problemet.',noTerm:'Ingen dokumenterad symptomfras matchade. Välj från listan.',found:'Matchande symptom',cases:'Bekräftade reparationsfall',findings:'Kontrollresultat',fix:'Lyckad reparation',source:'Referens',scope:'Ett dokumenterat fall, inte en bekräftad diagnos av ditt fordon.'}
};
const node=(tag,value,cls)=>{let n=document.createElement(tag);if(value!==undefined)n.textContent=value;if(cls)n.className=cls;return n};
const opt=(v,l)=>{const o=node('option',l);o.value=v;return o};
export function symptomPanel(catalog,vehicle,language,actions={}){
 const t=ui[language]??ui.en,root=node('section');root.dataset.symptomPanel='';
 const summary=[vehicle.make,vehicle.model,vehicle.year,vehicle.engineCode].filter(Boolean).join(' · ');
 if(summary)root.append(node('p',summary,'hint'));
 if(!vehicle.make||!vehicle.model||!vehicle.year)root.append(node('p',t.noVehicle,'notice'));
 const group=node('select');group.id='symptomGroup';group.setAttribute('aria-label',t.group);
 group.append(opt('',t.any),...catalog.groups.map(r=>opt(r.id,r[language])));
 const symptoms=node('select');symptoms.id='symptomChoice';symptoms.setAttribute('aria-label',t.symptom);
 const refresh=()=>{symptoms.replaceChildren(opt('',t.choose),...catalog.symptoms.filter(r=>!group.value||r.values.groupId===group.value).map(r=>opt(r.id,r[language])));};
 refresh();group.addEventListener('change',refresh);
 const query=node('input');query.type='search';query.id='symptomDescription';query.maxLength=200;query.addEventListener('input',()=>{if(query.value.trim())symptoms.value='';});symptoms.addEventListener('change',()=>{if(symptoms.value)query.value='';});query.setAttribute('aria-label',t.query);
 const field=(label,control)=>{const n=node('label');n.append(node('span',label),control);return n};
 const search=node('button',t.search,'secondary');search.type='button';search.id='symptomSearch';
 const result=node('div');result.dataset.symptomResults='';result.setAttribute('aria-live','polite');
 root.append(field(t.group,group),field(t.symptom,symptoms),field(t.query,query),search,result);
 const render=()=>{
  result.replaceChildren();
  if(!symptoms.value&&!query.value.trim()){result.append(node('p',t.chooseSymptom,'notice'));return;}
  const matched=matchSymptoms(catalog,{groupId:group.value,symptomId:symptoms.value,query:query.value,vehicle,language});
  if(!matched.symptoms.length){result.append(node('p',t.noTerm,'notice'));return;}
  result.append(node('h3',t.found));for(const s of matched.symptoms)result.append(node('p',s[language]));
  for(const guide of matched.guides)result.append(renderGuide(guide,language));
  if(!matched.cases.length)result.append(node('p',t.noMatch,'notice'));
  if(matched.cases.length){
  result.append(node('h3',t.cases),node('p',t.scope,'hint'));
  for(const row of matched.cases){
   const section=node('article',undefined,'scope');section.append(node('h3',row[language]),node('p',row.values.caseContext[language],'hint'),node('p',row.values.confirmationDate,'hint'),node('b',t.findings),node('p',row.values.findings[language]),node('b',t.fix),node('p',row.values.successfulFix[language]));
   if(row.values.codes.length){const codes=node('p');for(const code of row.values.codes){if(actions.openFaultCode){const extended=/^[PBCU][0-3][0-9A-F]{5}$/.test(code),base=extended?code.slice(0,5):code;const label=extended?code+' · '+({ar:'تعريف الكود الأساسي',en:'base definition',sv:'grunddefinition'})[language]:code;const b=node('button',label,'secondary');b.type='button';b.onclick=()=>actions.openFaultCode(base);codes.append(b);}else codes.append(document.createTextNode(code+' '));}section.append(codes);}
   if(row.values.componentIds.length&&actions.openComponent){const parts=node('p');for(const id of row.values.componentIds){const name=actions.componentName?.(id);if(!name)continue;const b=node('button',name,'secondary');b.type='button';b.onclick=()=>actions.openComponent(id,name,vehicle);parts.append(b);}section.append(parts);}
   const a=node('a',t.source);a.href=row.source;a.target='_blank';a.rel='noopener noreferrer';section.append(a);result.append(section);
  }}
  for(const matchedSymptom of matched.symptoms)result.append(externalSymptomLinks(matchedSymptom,vehicle,language));
 };
 search.onclick=render;query.addEventListener('keydown',e=>{if(e.key==='Enter'){e.preventDefault();render()}});
 // A typed description is local and never stored or sent externally.
 return root;
}
