const langs=['ar','en','sv'];
const plain=v=>v&&typeof v==='object'&&!Array.isArray(v);
const exact=(v,k)=>plain(v)&&Object.keys(v).length===k.length&&k.every(x=>Object.hasOwn(v,x));
const safeText=(v,max=1200)=>typeof v==='string'&&v.trim()===v&&v.length>0&&v.length<=max&&!/[\x00-\x1f\x7f\u202a-\u202e\u2066-\u2069]/u.test(v);
const loc=v=>exact(v,langs)&&langs.every(k=>safeText(v[k]));
const id=v=>typeof v==='string'&&/^[a-z][a-z0-9_-]{2,79}$/.test(v);
const url=v=>{try{let u=new URL(v);return safeText(v)&&u.protocol==='https:'&&!!u.hostname&&!u.username&&!u.password&&!/\s|\\/.test(v)}catch{return false}};
const ok=(condition,message)=>{if(!condition)throw Error(message)};
export function validateGuide(v){
 ok(exact(v,['schemaVersion','kind','symptomIds','scope','entry','steps','references'])&&v.schemaVersion===1&&v.kind==='guide'&&Array.isArray(v.symptomIds)&&v.symptomIds.length>0&&v.symptomIds.length<=12&&v.symptomIds.every(id)&&new Set(v.symptomIds).size===v.symptomIds.length&&v.scope==='generic_conventional_12v_ice'&&id(v.entry)&&plain(v.steps)&&Array.isArray(v.references)&&v.references.length>0&&v.references.length<=8&&v.references.every(url),'Invalid generic guide');
 const steps=Object.entries(v.steps);ok(steps.length>=2&&steps.length<=60&&Object.hasOwn(v.steps,v.entry),'Invalid step count or entry');
 for(const [key,step] of steps){ok(id(key)&&exact(step,['prompt','detail','options'])&&loc(step.prompt)&&loc(step.detail)&&Array.isArray(step.options)&&step.options.length<=8,'Invalid guide step');for(const opt of step.options)ok(exact(opt,['label','next'])&&loc(opt.label)&&id(opt.next)&&Object.hasOwn(v.steps,opt.next),'Invalid guide transition');for(const l of langs)ok(new Set(step.options.map(o=>o.label[l])).size===step.options.length,'Ambiguous options');}
 const done=new Set(),active=new Set();function visit(key){ok(!active.has(key),'Guide has a cycle');if(done.has(key))return;active.add(key);for(const opt of v.steps[key].options)visit(opt.next);active.delete(key);done.add(key);}visit(v.entry);ok(done.size===steps.length,'Unreachable step');return v;
}
const ui={ar:{title:'فحص مبدئي خطوة بخطوة',scope:'إرشاد عام لسيارة بنزين أو ديزل تقليدية ببطارية رصاص 12 فولت. ليس تشخيصاً نهائياً ولا تعليمات لإصلاح الجهد العالي.',back:'السؤال السابق',restart:'ابدأ من جديد',reference:'المصدر الفني',search:'بحث إضافي (يفتح عند الضغط فقط)',google:'بحث Google',youtube:'بحث YouTube'},en:{title:'Initial checks step by step',scope:'General guidance for a conventional petrol or diesel vehicle with a 12 V lead-acid starter battery. Not a confirmed diagnosis or high-voltage repair instruction.',back:'Previous question',restart:'Start again',reference:'Technical reference',search:'Additional search (opens only when clicked)',google:'Search Google',youtube:'Search YouTube'},sv:{title:'Grundkontroll steg för steg',scope:'Allmän vägledning för en vanlig bensin- eller dieselbil med ett 12 V blystartbatteri. Inte en fastställd diagnos eller instruktion för högvoltsreparation.',back:'Föregående fråga',restart:'Börja om',reference:'Teknisk källa',search:'Ytterligare sökning (öppnas först vid klick)',google:'Sök på Google',youtube:'Sök på YouTube'}};
const node=(tag,value,cls)=>{let n=document.createElement(tag);if(value!==undefined)n.textContent=value;if(cls)n.className=cls;return n};
function link(label,href){const a=node('a',label,'secondary');a.href=href;a.target='_blank';a.rel='noopener noreferrer';return a;}
const safeContext=v=>typeof v==='string'&&v.length<=65&&/^[\p{L}\p{N} ._+()-]+$/u.test(v)&&!/[A-HJ-NPR-Z0-9]{17}|\b[A-Z]{3}\s?\d{2}[A-Z0-9]\b/i.test(v)?v:'';
export function externalSymptomLinks(symptom,vehicle={},language='en'){
 const t=ui[language]??ui.en,root=node('section',undefined,'scope');root.dataset.symptomExternal='';
 const context=[safeContext(vehicle.make),safeContext(vehicle.model),/^\d{4}$/.test(String(vehicle.year))?String(vehicle.year):'',symptom[language]??symptom.en].filter(Boolean).join(' ');
 const google=new URL('https://www.google.com/search');google.searchParams.set('q',context);const yt=new URL('https://www.youtube.com/results');yt.searchParams.set('search_query',context);
 root.append(node('h3',t.search),link(t.google,google.href),link(t.youtube,yt.href));return root;
}
export function renderGuide(row,language='en'){
 const g=validateGuide(row.values),t=ui[language]??ui.en,l=langs.includes(language)?language:'en',root=node('section',undefined,'scope');root.dataset.symptomGuide=row.id;
 const heading=node('h3',t.title),scope=node('p',t.scope,'notice'),body=node('div');body.setAttribute('aria-live','polite');
 const nav=node('div');const back=node('button',t.back,'secondary'),reset=node('button',t.restart,'secondary');back.type=reset.type='button';nav.append(back,reset);root.append(heading,scope,body,nav);
 const refs=node('details');refs.append(node('summary',t.reference));for(const [i,r] of [...new Set([row.source,...g.references])].entries()){refs.append(link(t.reference+' '+(i+1),r));}root.append(refs);
 let trail=[];const paint=key=>{const step=g.steps[key];body.replaceChildren(node('h4',step.prompt[l]),node('p',step.detail[l]));body.dataset.symptomGuideStep=key;for(const opt of step.options){const b=node('button',opt.label[l],'secondary');b.type='button';b.dataset.guideNext=opt.next;b.onclick=()=>{trail.push(opt.next);paint(opt.next)};body.append(b);}back.disabled=trail.length<=1;reset.disabled=trail.length<=1;};
 back.onclick=()=>{if(trail.length>1){trail.pop();paint(trail.at(-1));}};reset.onclick=()=>{trail=[g.entry];paint(g.entry)};trail=[g.entry];paint(g.entry);return root;
}
