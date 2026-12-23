// Canonical component identities and source-backed reference/fitment records.
export const componentSection='component-directory';
const plain=v=>v&&typeof v==='object'&&!Array.isArray(v);
const keys=(v,ks)=>plain(v)&&Object.keys(v).length===ks.length&&ks.every(k=>Object.hasOwn(v,k));
const text=(v,max=512)=>typeof v==='string'&&v.trim()===v&&v.length>0&&v.length<=max&&!/[\x00-\x1f\x7f\u202a-\u202e\u2066-\u2069]/u.test(v);
const languages=['ar','en','sv'];
const localized=v=>keys(v,languages)&&languages.every(k=>text(v[k]));
const norm=v=>typeof v==='string'?v.trim().toLocaleLowerCase('und'):'';
const equal=(a,b)=>norm(a)!==''&&norm(a)===norm(b);
const stable=v=>typeof v==='string'&&/^[a-z][a-z0-9_]{2,63}$/.test(v);
function safeSource(s){try{const u=new URL(s);return text(s)&&u.protocol==='https:'&&!!u.hostname&&!u.username&&!u.password&&!/\s|\\/.test(s)}catch{return false}}
const assert=(ok,message)=>{if(!ok)throw Error(message)};
const year=v=>Number.isInteger(v)&&v>=1886&&v<=2199;
function validScope(s){return keys(s,['make','model','modelYear','market','engineCode'])&&['make','model','market','engineCode'].every(k=>text(s[k])&&!['unknown','*','any'].includes(norm(s[k])))&&year(s.modelYear)}
export function validateComponentDirectory(rows){
 assert(plain(rows),'Invalid component directory');
 const types=new Set(),aliasOwner=new Map(),fitmentKeys=new Set();
 const all=Object.entries(rows);
 for(const [id,r] of all){
  assert(keys(r,['id','en','ar','sv','source','values'])&&r.id===id&&/^[A-Za-z0-9][A-Za-z0-9._:-]{0,159}$/.test(id)&&languages.every(k=>text(r[k]))&&safeSource(r.source),'Invalid component row');
  const v=r.values;assert(plain(v)&&v.schemaVersion===1&&stable(v.componentId),'Invalid component identity');
  if(v.kind==='type'){
   assert(keys(v,['schemaVersion','kind','componentId','names','aliases'])&&id===v.componentId&&localized(v.names)&&keys(v.aliases,languages)&&languages.every(k=>Array.isArray(v.aliases[k])&&v.aliases[k].length<=30&&v.aliases[k].every(a=>text(a,120))),'Invalid component type');
   assert(!types.has(id),'Duplicate component type');types.add(id);
   for(const a of [...Object.values(v.names),...Object.values(v.aliases).flat()]){
    const alias=norm(a);assert(!aliasOwner.has(alias)||aliasOwner.get(alias)===id,'Ambiguous component alias');aliasOwner.set(alias,id);
   }
  }else{
   assert(v.kind==='fitment'&&keys(v,['schemaVersion','kind','componentId','scope','location','partNumber','imagePath'])&&validScope(v.scope)&&localized(v.location)&&(v.partNumber===null||text(v.partNumber))&&(v.imagePath===null||/^assets\/[A-Za-z0-9_-]+(?:\/[A-Za-z0-9_-]+)*\.(?:png|webp|svg|jpg)$/.test(v.imagePath)),'Invalid component fitment');
   const s=v.scope,key=JSON.stringify([v.componentId,norm(s.make),norm(s.model),s.modelYear,norm(s.market),norm(s.engineCode)]);
   assert(!fitmentKeys.has(key),'Duplicate or ambiguous component fitment');fitmentKeys.add(key);
  }
 }
 for(const [,r] of all)if(r.values.kind==='fitment')assert(types.has(r.values.componentId),'Unknown component identity for fitment');
 return rows;
}
export function componentIndex(rows={}){
 validateComponentDirectory(rows);
 const types=new Map(),fitments=new Map();
 for(const row of Object.values(rows)){
  const v=row.values;
  if(v.kind==='type')types.set(v.componentId,row);
  else fitments.set(v.componentId,[...(fitments.get(v.componentId)??[]),row]);
 }
 return {types,fitments};
}
export function componentFitment(index,id,v){
 // No guesses, broad market inference, or universal part-number fallbacks.
 const candidates=(index.fitments.get(id)??[]).filter(r=>{
  const s=r.values.scope;
  return equal(s.make,v.make)&&equal(s.model,v.model)&&s.modelYear===Number(v.year)&&equal(s.market,v.market)&&equal(s.engineCode,v.engineCode);
 });
 return candidates.length===1?candidates[0]:null;
}
export const componentAliases=index=>[...index.types.values()].map(r=>({id:r.values.componentId,phrases:[...Object.values(r.values.names),...Object.values(r.values.aliases).flat()]}));
const ui={
 ar:{title:'معلومات القطعة',close:'إغلاق',function:'الوظيفة العامة',missing:'لا يوجد شرح فني موثّق لهذه القطعة بعد.',scope:'مرجع عام، لا يثبت تطابقها مع سيارتك.',vehicle:'السيارة المختارة',location:'الموقع في السيارة',part:'رقم القطعة',unavailable:'لا توجد معلومات مؤكدة عن موقع القطعة أو شكلها للسيارة المحددة بعد.',imageMissing:'لا توجد صورة مطابقة موثّقة بعد.',source:'المصدر الفني',search:'بحث خارجي إضافي'},
 en:{title:'Component information',close:'Close',function:'General function',missing:'No documented component description is available yet.',scope:'General reference; vehicle fitment is not established.',vehicle:'Selected vehicle',location:'Vehicle location',part:'Part number',unavailable:'No verified component location or image for this vehicle yet.',imageMissing:'No verified matching image yet.',source:'Technical source',search:'Additional external search'},
 sv:{title:'Komponentinformation',close:'Stäng',function:'Allmän funktion',missing:'Ingen dokumenterad komponentbeskrivning finns ännu.',scope:'Allmän referens; passform för fordonet är inte fastställd.',vehicle:'Valt fordon',location:'Placering i fordonet',part:'Artikelnummer',unavailable:'Ingen verifierad placering eller bild finns för detta fordon ännu.',imageMissing:'Ingen verifierad matchande bild ännu.',source:'Teknisk källa',search:'Ytterligare extern sökning'}
};
const node=(tag,value,cls)=>{let n=document.createElement(tag);if(value!==undefined)n.textContent=value;if(cls)n.className=cls;return n};
const link=(label,url)=>{const a=node('a',label);a.href=url;a.target='_blank';a.rel='noopener noreferrer';return a};
export function openComponentDialog(index,id,caption,v,lang,externalUrl){
 const t=ui[lang]??ui.en,record=index.types.get(id),fit=componentFitment(index,id,v);
 let dialog=document.getElementById('componentInformation');
 if(!dialog){dialog=node('dialog');dialog.id='componentInformation';dialog.setAttribute('aria-labelledby','componentInformationTitle');document.body.append(dialog);}
 dialog.replaceChildren();
 const heading=node('div',undefined,'ecu-dialog-heading'),title=node('h2',record?.values.names[lang]??caption),close=node('button',t.close);title.id='componentInformationTitle';close.type='button';close.onclick=()=>dialog.close();heading.append(title,close);dialog.append(heading);
 const context=[v.make,v.model,v.year,v.engineName,v.engineCode].filter(Boolean).join(' · ');
 if(context)dialog.append(node('p',t.vehicle+': '+context,'hint'));
 if(record){dialog.append(node('h3',t.function),node('p',record[lang]),node('p',t.scope,'hint'),link(t.source,record.source));}else dialog.append(node('p',t.missing,'notice warning'));
 if(fit){const f=fit.values;dialog.append(node('h3',t.location),node('p',f.location[lang]));if(f.partNumber)dialog.append(node('p',t.part+': '+f.partNumber));if(f.imagePath){const img=node('img');img.src=f.imagePath;img.alt=record?.values.names[lang]??caption;img.width=240;img.onerror=()=>img.replaceWith(node('p',t.imageMissing,'hint'));dialog.append(img)}else dialog.append(node('p',t.imageMissing,'hint'));dialog.append(link(t.source,fit.source));}
 else dialog.append(node('p',t.unavailable,'notice'));
 if(externalUrl)dialog.append(link(t.search,externalUrl));
 if(!dialog.open)dialog.showModal();
 return dialog;
}
