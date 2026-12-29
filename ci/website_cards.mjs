import {engineFamilySection,validateEngineFamilies} from './engine-family-contract.mjs';
import {EXPLANATION_ROUTES,explanationRowsFromSections} from './dtc-explanation-contract.mjs';
import {validateGearboxDirectory} from './gearbox-catalog.mjs';
import {symptomSection,validateSymptoms} from './symptom-diagnostics.mjs';
import {componentSection,validateComponentDirectory} from './component-directory.mjs';
import {scopedSection,validateScoped} from './dtc-scope.mjs';
const string=x=>typeof x==='string'&&x.trim()===x&&x.length>0&&x.length<=4000;
const list=x=>Array.isArray(x)&&x.length>0&&x.length<=100&&x.every(string);
const year=x=>Number.isInteger(x)&&x>=1886&&x<=2199;
const number=x=>typeof x==='number'&&Number.isFinite(x);
const positive=x=>number(x)&&x>0;
const enumOf=(...xs)=>x=>xs.includes(x);
const objectKeys=(o,ks)=>o&&typeof o==='object'&&!Array.isArray(o)&&Object.keys(o).length===ks.length&&ks.every(k=>Object.hasOwn(o,k));
const measurement=x=>objectKeys(x,['minimum','maximum','unit'])&&number(x.minimum)&&number(x.maximum)&&x.minimum<=x.maximum&&string(x.unit);
const torqueStages=x=>Array.isArray(x)&&x.length>0&&x.length<=20&&x.every(s=>objectKeys(s,['value','unit'])&&positive(s.value)&&['Nm','deg'].includes(s.unit));
const fields={text:string,steps:list,positive,number,measurement,torqueStages};
// Fields are stored as source-language technical data, not translated or converted.
// A row is one typed fact/document/procedure; choose exact component and configuration.
const contracts={
 vehicleInfo:['vehicle-identification',[],{attribute:'text',value:'text'}],
 vehicleEngine:['engine-specification',['engineCode'],{parameter:'text',value:'text',unit:'text',conditions:'text'}],
 vehicleTransmission:['transmission-specification',['gearboxCode'],{parameter:'text',value:'text',unit:'text',conditions:'text'}],
 vehicleSystems:['system-reference',[],{system:'text',module:'text',description:'text'}],
 vehicleFuse:['fuse-relay-assignment',[],{box:'text',position:'text',component:'text',circuit:'text',rating:'text'}],
 vehicleMaintenance:['maintenance-interval',['engineCode'],{task:'text',interval:'text',conditions:'text'}],
 wiring_diagrams:['wiring-document',[],{system:'text',diagramId:'text',revision:'text',connectorView:'text'}],
 remote_key_maintenance:['remote-key-reference',['part'],{operation:'text',keyType:'text',conditions:'text',steps:'steps'}],
 timing_belt_chain:['timing-procedure',['engineCode'],{driveType:enumOf('belt','chain','gear'),tools:'steps',marks:'text',steps:'steps',conditions:'text'}],
 torque_specifications:['fastener-torque',['part'],{fastener:'text',threadCondition:'text',reuseRule:'text',sequence:'steps',stages:'torqueStages'}],
 ecu_list:['ecu-reference',['ecu'],{designation:'text',system:'text',variant:'text',connector:'text'}],
 vehicleStartmycar:['relay-diagram',[],{box:'text',relay:'text',circuit:'text',diagramId:'text'}],
 vehiclePdf:['workshop-document',[],{documentTitle:'text',edition:'text',chapter:'text'}],
 serviceReset:['oil-service-reset',['engineCode'],{method:'text',prerequisites:'steps',steps:'steps',confirmation:'text'}],
 resetBrake:['brake-service-reset',['part'],{system:'text',prerequisites:'steps',steps:'steps',confirmation:'text'}],
 resetBattery:['battery-registration',['part'],{technology:'text',prerequisites:'steps',steps:'steps',confirmation:'text'}],
 resetDpf:['dpf-regeneration',['engineCode'],{method:'text',prerequisites:'steps',steps:'steps',abortConditions:'steps',confirmation:'text'}],
 resetThrottle:['throttle-adaptation',['engineCode'],{system:'text',prerequisites:'steps',steps:'steps',confirmation:'text'}],
 resetTpms:['tpms-reset',[],{system:'text',prerequisites:'steps',steps:'steps',confirmation:'text'}],
 serviceVideo:['service-video-reference',[],{title:'text',operation:'text',timestamp:'text'}],
 doorSystems:['door-component',['position','part'],{operation:'text',component:'text',variant:'text',steps:'steps'}],
 'wheel-0':['brake-component',['position','part'],{operation:'text',component:'text',variant:'text',steps:'steps'}],
 'wheel-1':['suspension-component',['position','part'],{operation:'text',component:'text',variant:'text',steps:'steps'}],
 'wheel-2':['wheel-bearing',['position','part'],{operation:'text',component:'text',variant:'text',steps:'steps'}],
 electrical:['electrical-measurement',[],{circuit:'text',testPoint:'text',referencePoint:'text',conditions:'text',expected:'measurement'}],
 sensorTests:['sensor-measurement',['part'],{sensor:'text',connector:'text',terminal:'text',referencePoint:'text',signal:'text',conditions:'text',expected:'measurement'}],
 networkTests:['network-test',['ecu'],{protocol:enumOf('CAN','LIN','OBD2','FTB','ECU'),testPoint:'text',conditions:'text',expected:'measurement'}],
 vehicleLighting:['lighting-reference',['position','part'],{technology:'text',function:'text',connector:'text',conditions:'text'}],
 trailer:['trailer-connector',[],{connectorStandard:'text',pin:'text',function:'text',view:'text',conditions:'text'}],
 multimedia:['multimedia-reference',['part'],{unitVariant:'text',system:'text',connector:'text',conditions:'text'}]
};
export const contractFor=id=>Object.hasOwn(contracts,id)?contracts[id]:null;
export const contractIds=()=>Object.keys(contracts);
export const sectionFor=id=>'card-'+id.toLowerCase().replaceAll('_','-');
const scopeKeys=['fastenerGroup','productionMonth','trim','bodyStyle','subaruConfiguration','displacement','make','model','modelYear','market','generation','engineCode','engineName','gearboxCode','transmissionType','fuelType','drivetrain','ecu','position','part','headlampType','fuelHeater','factoryTrailerWiring','audioAmplifier','startStop','steeringPosition','headlampWasher','autoStopMode'];
const base=['make','model','modelYear','market'];
const exact=(obj,keys)=>obj&&typeof obj==='object'&&!Array.isArray(obj)&&Object.keys(obj).length===keys.length&&keys.every(k=>Object.hasOwn(obj,k));
function require(ok,msg){if(!ok)throw Error(msg);}
export function validSource(s){try{const u=new URL(s);return u.protocol==='https:'&&u.hostname.includes('.')&&u.pathname!=='/'&&!u.username&&!u.password&&!u.port;}catch{return false;}}

const identityFields={vehicleInfo:['attribute'],vehicleEngine:['parameter'],vehicleTransmission:['parameter'],vehicleSystems:['system','module'],vehicleFuse:['box','position'],vehicleMaintenance:['task','conditions'],wiring_diagrams:['system','diagramId','revision'],remote_key_maintenance:['operation','keyType'],timing_belt_chain:['driveType'],torque_specifications:['fastener','threadCondition'],ecu_list:['designation','variant','connector'],vehicleStartmycar:['box','relay'],vehiclePdf:['documentTitle','edition','chapter'],serviceReset:['method'],resetBrake:['system'],resetBattery:['technology'],resetDpf:['method'],resetThrottle:['system'],resetTpms:['system'],serviceVideo:['title','operation','timestamp'],doorSystems:['operation','component','variant'],'wheel-0':['operation','component','variant'],'wheel-1':['operation','component','variant'],'wheel-2':['operation','component','variant'],electrical:['circuit','testPoint','referencePoint','conditions'],sensorTests:['sensor','connector','terminal','referencePoint','signal','conditions'],networkTests:['protocol','testPoint','conditions'],vehicleLighting:['technology','function','connector'],trailer:['connectorStandard','pin','view'],multimedia:['unitVariant','system','connector']};

const systems=new Set('engine transmission transfer hybrid inverter hv_battery fuel_pump engine_cooling charging abs steering awd suspension parking_brake tpms damping airbag occupant radar body climate cluster driver_door passenger_door driver_seat tailgate lighting sunroof parking trailer gateway immobilizer keyless telematics infotainment radio navigation amplifier display'.split(' '));
const required='make model modelYear market engineCode fuelType drivetrain steeringPosition ecu'.split(' ');
const allowed=new Set([...required,...'generation engineName transmissionType gearboxCode audioAmplifier factoryTrailerWiring subaruConfiguration displacement productionMonth trim bodyStyle'.split(' ')]);

const registry=["dtc", "makes", "models", "years", "engines", "fuel-types", "transmissions", "sensors-multimeter", "fuses-relays", "can-bus", "obd2", "trailer-7-pin", "trailer-13-pin"];
const torqueGroups=["engine", "transmission", "wheels", "brakes", "suspension", "steering", "body"];
const genericEcu=["abs", "abs / esc", "abs / esc brakes", "adaptiv st\u00f6td\u00e4mpning", "adaptive damping", "air suspension / leveling", "airbag", "airbag / srs", "all-wheel drive", "amplifier", "audio amplifier", "awd", "belysningsstyrenhet", "body", "body control / bcm", "br\u00e4nslepumpstyrning", "can gateway", "can-gateway", "central display", "centraldisplay", "charging", "climate", "climate control / hvac", "cluster", "damping", "display", "driver door controller", "driver seat controller", "driver-assistance radar", "driver_door", "driver_seat", "d\u00e4cktrycks\u00f6vervakning", "elbakluckans styrenhet", "electronic parking brake", "elektrisk parkeringsbroms", "elektrisk servostyrning", "engine", "engine cooling control", "engine ecu / ecm", "engine_cooling", "fuel pump control", "fuel_pump", "fyrhjulsdrift", "f\u00f6rard\u00f6rrstyrenhet", "f\u00f6rarstolstyrenhet", "f\u00f6rarst\u00f6d radar", "f\u00f6rdelningsl\u00e5da", "gateway", "high-voltage battery bms", "hv_battery", "hybrid", "hybrid powertrain", "hybridstyrenhet", "h\u00f6gvoltsbatteriets bms", "immobilizer", "infotainment", "infotainment / multimedia", "instrument cluster", "instrumentpanel", "inverter", "inverter / power electronics", "karossstyrenhet / bcm", "keyless", "keyless access", "klimatstyrenhet", "kraftelektronik", "lighting", "lighting controller", "ljudf\u00f6rst\u00e4rkare", "luftfj\u00e4dring / niv\u00e5reglering", "motorkylning", "motorstyrenhet", "navigation", "navigation unit", "navigationsenhet", "nyckelfritt tilltr\u00e4de", "occupant", "ombordladdare", "on-board charger", "parkeringshj\u00e4lp", "parking", "parking assistance", "parking_brake", "passageraravk\u00e4nning", "passagerard\u00f6rrstyrenhet", "passenger door controller", "passenger_door", "power steering / eps", "power tailgate controller", "radar", "radio", "radio head unit", "radioenhet", "seat occupancy detection", "sl\u00e4pvagnsstyrenhet", "startsp\u00e4rr", "steering", "sunroof", "sunroof controller", "suspension", "tailgate", "takluckestyrenhet", "telematics", "telematics / communication", "telematik", "tire pressure monitoring", "tpms", "trailer", "trailer module", "transfer", "transfer case", "transmission", "transmission / tcm", "v\u00e4xell\u00e5dsstyrenhet", "\u0625\u062f\u0627\u0631\u0629 \u0627\u0644\u0628\u0637\u0627\u0631\u064a\u0629 \u0639\u0627\u0644\u064a\u0629 \u0627\u0644\u062c\u0647\u062f", "\u0628\u0648\u0627\u0628\u0629 \u0634\u0628\u0643\u0629 can", "\u0643\u0634\u0641 \u0648\u062c\u0648\u062f \u0627\u0644\u0631\u0627\u0643\u0628", "\u0643\u0645\u0628\u064a\u0648\u062a\u0631 abs \u0648\u0627\u0644\u062b\u0628\u0627\u062a", "\u0643\u0645\u0628\u064a\u0648\u062a\u0631 \u0625\u0644\u0643\u062a\u0631\u0648\u0646\u064a\u0627\u062a \u0627\u0644\u0642\u062f\u0631\u0629", "\u0643\u0645\u0628\u064a\u0648\u062a\u0631 \u0627\u0644\u0625\u0636\u0627\u0621\u0629", "\u0643\u0645\u0628\u064a\u0648\u062a\u0631 \u0627\u0644\u0627\u062a\u0635\u0627\u0644\u0627\u062a", "\u0643\u0645\u0628\u064a\u0648\u062a\u0631 \u0627\u0644\u0628\u0627\u0628 \u0627\u0644\u062e\u0644\u0641\u064a", "\u0643\u0645\u0628\u064a\u0648\u062a\u0631 \u0627\u0644\u062a\u0639\u0644\u064a\u0642 \u0648\u0627\u0644\u062a\u0633\u0648\u064a\u0629", "\u0643\u0645\u0628\u064a\u0648\u062a\u0631 \u0627\u0644\u062a\u0643\u064a\u064a\u0641", "\u0643\u0645\u0628\u064a\u0648\u062a\u0631 \u0627\u0644\u062a\u0648\u062c\u064a\u0647 \u0627\u0644\u0643\u0647\u0631\u0628\u0627\u0626\u064a", "\u0643\u0645\u0628\u064a\u0648\u062a\u0631 \u0627\u0644\u062f\u062e\u0648\u0644 \u062f\u0648\u0646 \u0645\u0641\u062a\u0627\u062d", "\u0643\u0645\u0628\u064a\u0648\u062a\u0631 \u0627\u0644\u062f\u0641\u0639 \u0627\u0644\u0631\u0628\u0627\u0639\u064a", "\u0643\u0645\u0628\u064a\u0648\u062a\u0631 \u0627\u0644\u0631\u0627\u062f\u064a\u0648", "\u0643\u0645\u0628\u064a\u0648\u062a\u0631 \u0627\u0644\u0634\u0627\u0634\u0629 \u0627\u0644\u0645\u0631\u0643\u0632\u064a\u0629", "\u0643\u0645\u0628\u064a\u0648\u062a\u0631 \u0627\u0644\u0645\u062d\u0631\u0643", "\u0643\u0645\u0628\u064a\u0648\u062a\u0631 \u0627\u0644\u0645\u0633\u0627\u0639\u062f\u0627\u062a \u0627\u0644\u0645\u062a\u0643\u064a\u0641\u0629", "\u0643\u0645\u0628\u064a\u0648\u062a\u0631 \u0627\u0644\u0645\u0633\u0627\u0639\u062f\u0629 \u0639\u0644\u0649 \u0627\u0644\u0631\u0643\u0646", "\u0643\u0645\u0628\u064a\u0648\u062a\u0631 \u0627\u0644\u0645\u0642\u0637\u0648\u0631\u0629", "\u0643\u0645\u0628\u064a\u0648\u062a\u0631 \u0627\u0644\u0645\u0644\u0627\u062d\u0629", "\u0643\u0645\u0628\u064a\u0648\u062a\u0631 \u0627\u0644\u0646\u0638\u0627\u0645 \u0627\u0644\u0647\u062c\u064a\u0646", "\u0643\u0645\u0628\u064a\u0648\u062a\u0631 \u0627\u0644\u0647\u064a\u0643\u0644", "\u0643\u0645\u0628\u064a\u0648\u062a\u0631 \u0627\u0644\u0648\u0633\u0627\u0626\u062f \u0627\u0644\u0647\u0648\u0627\u0626\u064a\u0629", "\u0643\u0645\u0628\u064a\u0648\u062a\u0631 \u0627\u0644\u0648\u0633\u0627\u0626\u0637 \u0627\u0644\u0645\u062a\u0639\u062f\u062f\u0629", "\u0643\u0645\u0628\u064a\u0648\u062a\u0631 \u0628\u0627\u0628 \u0627\u0644\u0631\u0627\u0643\u0628", "\u0643\u0645\u0628\u064a\u0648\u062a\u0631 \u0628\u0627\u0628 \u0627\u0644\u0633\u0627\u0626\u0642", "\u0643\u0645\u0628\u064a\u0648\u062a\u0631 \u0631\u0627\u062f\u0627\u0631 \u0627\u0644\u0645\u0633\u0627\u0639\u062f\u0629", "\u0643\u0645\u0628\u064a\u0648\u062a\u0631 \u0634\u0627\u062d\u0646 \u0627\u0644\u0633\u064a\u0627\u0631\u0629", "\u0643\u0645\u0628\u064a\u0648\u062a\u0631 \u0639\u0644\u0628\u0629 \u0627\u0644\u062a\u062d\u0648\u064a\u0644", "\u0643\u0645\u0628\u064a\u0648\u062a\u0631 \u0641\u062a\u062d\u0629 \u0627\u0644\u0633\u0642\u0641", "\u0643\u0645\u0628\u064a\u0648\u062a\u0631 \u0641\u0631\u0627\u0645\u0644 \u0627\u0644\u062a\u0648\u0642\u0641", "\u0643\u0645\u0628\u064a\u0648\u062a\u0631 \u0644\u0648\u062d\u0629 \u0627\u0644\u0639\u062f\u0627\u062f\u0627\u062a", "\u0643\u0645\u0628\u064a\u0648\u062a\u0631 \u0645\u0627\u0646\u0639 \u0627\u0644\u062a\u0634\u063a\u064a\u0644", "\u0643\u0645\u0628\u064a\u0648\u062a\u0631 \u0645\u0636\u062e\u0645 \u0627\u0644\u0635\u0648\u062a", "\u0643\u0645\u0628\u064a\u0648\u062a\u0631 \u0645\u0642\u0639\u062f \u0627\u0644\u0633\u0627\u0626\u0642", "\u0643\u0645\u0628\u064a\u0648\u062a\u0631 \u0646\u0627\u0642\u0644 \u0627\u0644\u062d\u0631\u0643\u0629", "\u0645\u0631\u0627\u0642\u0628\u0629 \u0636\u063a\u0637 \u0627\u0644\u0625\u0637\u0627\u0631\u0627\u062a", "\u0648\u062d\u062f\u0629 \u062a\u0628\u0631\u064a\u062f \u0627\u0644\u0645\u062d\u0631\u0643", "\u0648\u062d\u062f\u0629 \u0645\u0636\u062e\u0629 \u0627\u0644\u0648\u0642\u0648\u062f"];
const plain=x=>x!==null&&typeof x==='object'&&!Array.isArray(x)&&Object.getPrototypeOf(x)===Object.prototype;
const safe=x=>string(x)&&!/[\u0000-\u001f\u007f\u202a-\u202e\u2066-\u2069]/u.test(x);
const norm=x=>String(x).normalize('NFC').trim().toLowerCase();
const routes=new Map(contractIds().map(id=>[sectionFor(id),id]));
const clean=x=>typeof x==='string'?safe(x):x&&typeof x==='object'?Object.values(x).every(clean):true;
const compatible=(a,b)=>Object.keys(a).every(k=>!Object.hasOwn(b,k)||norm(a[k])===norm(b[k]));
function verify(id,key,row){
 const [type,needed,fields]=contractFor(id);
 require(plain(row)&&exact(row,['id','en','ar','sv','source','values'])&&row.id===key&&
  /^[A-Za-z0-9][A-Za-z0-9._:-]{0,159}$/.test(key)&&!['constructor','prototype'].includes(key)&&
  ['en','ar','sv','source'].every(k=>safe(row[k]))&&/^https:\/\/[^\s\\]+$/u.test(row.source)&&validSource(row.source),'Missing text or source');
 const v=row.values;
 require(plain(v)&&exact(v,['cardId','schemaVersion','contentType','scope','content','locator','fitmentVerified','publish'])&&
   v.cardId===id&&v.contentType===type&&v.schemaVersion===1&&v.fitmentVerified===true&&v.publish===true&&safe(v.locator),'Invalid release status');
 const s=v.scope,c=v.content;
 require(plain(s)&&[...base,...needed].every(k=>Object.hasOwn(s,k))&&Object.entries(s).every(([k,x])=>
  scopeKeys.includes(k)&&(k==='modelYear'?year(x):safe(x)&&x.length<=512&&!['unknown','any','*','n/a'].includes(norm(x)))),'Missing or invalid applicability');
 require(plain(c)&&exact(c,Object.keys(fields))&&Object.entries(fields).every(([k,f])=>
  (typeof f==='string'?({text:string,steps:list,measurement,torqueStages,positive,number})[f]:f)(c[k]))&&clean(c),'Invalid typed content');
 if(s.productionMonth)require(/^\d{4}-(0[1-9]|1[0-2])$/.test(s.productionMonth),'Invalid build month');
 if(s.steeringPosition)require(['lhd','rhd'].includes(s.steeringPosition),'Invalid steering');
 if(id==='doorSystems')require(['FL','FR','RL','RR','TAIL'].includes(s.position),'Invalid door');
 if(id.startsWith('wheel-'))require(['Front left','Front right','Rear left','Rear right'].includes(s.position),'Invalid wheel');
 if(id==='wheel-2')require(norm(s.part)==='wheel bearing','Invalid bearing');
 if(id==='vehicleLighting')require(['Left','Right'].includes(s.position),'Invalid lamp side');
 if(id==='torque_specifications'){
  require(torqueGroups.includes(s.fastenerGroup)&&s.part===c.fastener&&
   (s.fastenerGroup!=='engine'||s.engineCode)&&(s.fastenerGroup!=='transmission'||s.gearboxCode),'Incomplete torque scope');
 }else require(!s.fastenerGroup,'Unexpected fastener');
 if(['networkTests','ecu_list'].includes(id))require(s.ecu.length<=80&&!genericEcu.includes(norm(s.ecu)),'Exact ECU required');
 if(id==='ecu_list'){
  require(systems.has(c.system)&&s.ecu===c.designation&&required.every(k=>Object.hasOwn(s,k))&&
   Object.keys(s).every(k=>allowed.has(k))&&['lhd','rhd'].includes(s.steeringPosition)&&
   (!['transmission','transfer'].includes(c.system)||s.transmissionType&&s.gearboxCode)&&
   (c.system!=='amplifier'||s.audioAmplifier==='yes')&&(c.system!=='trailer'||s.factoryTrailerWiring==='yes')&&
   [row.source,row.ar,row.en,row.sv,v.locator,...Object.values(c)].every(t=>t.length<=512),'Invalid ECU');
 }
 const {ecu,...car}=s;
 return [JSON.stringify([id,...base.map(k=>norm(s[k])),...(id==='ecu_list'?[norm(c.system)]:identityFields[id].map(k=>norm(c[k])))]),id==='ecu_list'?car:s];
}
export function checkSections(sections){
 require(plain(sections)&&registry.every(k=>plain(sections[k])),'Missing base registry');
 validateGearboxDirectory(sections.transmissions,sections.engines);
 const hasScoped=Object.hasOwn(sections,scopedSection);
 if(hasScoped)validateScoped(sections[scopedSection]);
 const hasComponents=Object.hasOwn(sections,componentSection);
 if(hasComponents)validateComponentDirectory(sections[componentSection]);
 const hasSymptoms=Object.hasOwn(sections,symptomSection);
 if(hasSymptoms)validateSymptoms(sections[symptomSection],sections[componentSection]??{});
 const hasFamilies=Object.hasOwn(sections,engineFamilySection);
 if(hasFamilies)validateEngineFamilies(sections[engineFamilySection],sections.engines);
 const explanations=explanationRowsFromSections(sections);
 const count=Object.keys(sections).length-Number(hasScoped)-Number(hasComponents)-Number(hasSymptoms)-Number(hasFamilies)-(explanations===null?0:EXPLANATION_ROUTES.length);
 require(count===registry.length||count===registry.length+routes.size,'Incomplete card registry');
 const seen=new Map();
 for(const [section,rows] of Object.entries(sections)){
  if(registry.includes(section)||section===scopedSection||section===componentSection||section===symptomSection||section===engineFamilySection||EXPLANATION_ROUTES.includes(section))continue;
  const id=routes.get(section);
  require(id&&plain(rows),'Unregistered route');
  for(const [key,row] of Object.entries(rows)){
   const [identity,scope]=verify(id,key,row);
   const other=seen.get(identity)??[];
   require(!other.some(old=>compatible(old,scope)),'Ambiguous or duplicate card data');
   other.push(scope);seen.set(identity,other);
  }
 }
}
if(typeof process!=='undefined'&&process.argv[1]?.replaceAll('\\','/').endsWith('/website_cards.mjs')){
 const {readFileSync}=await import('node:fs');
 checkSections(JSON.parse(readFileSync(0,'utf8')));
 process.stdout.write('VALID');
}

