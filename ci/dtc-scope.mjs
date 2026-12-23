// Manufacturer-specific definitions are never looked up by code alone.
export const scopedSection = 'dtc-oem';
const archived = new Set(["B1101", "B1102", "B1111", "B1112", "B1328", "B1329", "B1330", "B1333", "B1334", "B1335", "B1346", "B1347", "B1349", "B1352", "B1353", "B1355", "B1361", "B1362", "B1364", "B1367", "B1368", "B1370", "B1372", "B1378", "B1379", "B1380", "B1381", "B1382", "B1383", "B1384", "B1385", "B1400", "B1401", "B1402", "B1403", "B1404", "B1405", "B1409", "B1410", "B1511", "B1512", "B1513", "B1514", "B1620", "B1650", "B1655", "B1657", "B1661", "B2500", "P1123", "P1124", "P1127", "P1128", "P1140", "P1400", "P1510", "P1513", "P1552", "P1553", "P1586", "P1605", "P1606", "P1611", "P1613", "P1614", "P1624", "P1665", "P1670"]);
const norm = v => typeof v === 'string' ? v.trim().toLowerCase() : '';
const plain = v => v && typeof v === 'object' && !Array.isArray(v);
const text = v => typeof v === 'string' && v.trim() === v && v.length > 0 && v.length <= 512 && !/[\x00-\x1f\x7f\u202a-\u202e\u2066-\u2069]/u.test(v);
const nullableText = v => v === null || (text(v) && !['unknown','*','any'].includes(norm(v)));
const displacement = v => v === null || typeof v==='number' && Number.isFinite(v) && v>0 && v<=30;
const selectedDisplacement = v => {const match=String(v??'').match(/(?:^|[^0-9])(\d+[.,]\d+)(?:\s*[lL])?(?:$|[^0-9])/);return match?Number(match[1].replace(',','.')):null;};
const year = v => v === null || Number.isInteger(v) && v >= 1886 && v <= 2199;
const exact = (obj,keys) => plain(obj) && Object.keys(obj).length === keys.length && keys.every(k => Object.hasOwn(obj,k));
const assert = (ok,msg) => {if (!ok) throw Error(msg);};
const same = (a,b) => norm(a) !== '' && norm(a) === norm(b);
const codeOk = v => typeof v === 'string' && /^(?:P1[0-9A-F]{3}|[BCU][12][0-9A-F]{3}|D[0-9A-F]{4,8}|[0-9]{3,8})$/.test(v);
function safeSource(s) {
  try {const u = new URL(s);return text(s) && u.protocol === 'https:' && !!u.hostname && !u.username && !u.password && !/\s|\\/.test(s);}
  catch {return false;}
}
const identity = v => JSON.stringify([v.code,norm(v.make),norm(v.model),v.modelYear,norm(v.market),norm(v.engineCode),norm(v.engineVariant),v.engineDisplacementL,norm(v.ecu)]);
export function validateScoped(rows) {
  assert(plain(rows),'Invalid OEM DTC section');
  const seen = new Set();
  for (const [id,row] of Object.entries(rows)) {
    assert(exact(row,['id','en','ar','sv','source','values']) && id === row.id && /^[A-Za-z0-9][A-Za-z0-9._:-]{0,159}$/.test(id) && ['en','ar','sv'].every(l=>text(row[l])) && safeSource(row.source),'Invalid OEM DTC record');
    const v=row.values;
    assert(exact(v,['schemaVersion','code','make','model','modelYear','market','engineCode','engineVariant','engineDisplacementL','ecu']) && v.schemaVersion===1 && codeOk(v.code) && text(v.make) && text(v.model) && text(v.ecu) && [v.make,v.model,v.ecu].every(s=>nullableText(s)) && year(v.modelYear) && nullableText(v.market) && nullableText(v.engineCode) && nullableText(v.engineVariant) && displacement(v.engineDisplacementL),'Invalid OEM DTC scope');
    const key=identity(v);
    assert(!seen.has(key),'Duplicate OEM DTC scope');
    seen.add(key);
  }
  return rows;
}
export function scopedIndex(rows={}) {
  validateScoped(rows);
  const index = new Map();
  for (const row of Object.values(rows)) {
    const v=row.values;
    const record = {...row,code:v.code,system:v.code[0],scope:v};
    index.set(v.code,[...(index.get(v.code)??[]),record]);
  }
  return index;
}
function matches(r,v) {
  const s=r.scope;
  if (!same(s.make,v.make)||!same(s.model,v.model)) return false;
  if (s.modelYear !== null && Number(v.year)!==s.modelYear) return false;
  if (s.market !== null && v.market && !same(s.market,v.market)) return false;
  if (s.engineCode !== null && v.engineCode && !same(s.engineCode,v.engineCode)) return false;
  const liters=selectedDisplacement(v.engineName);
  if(s.engineDisplacementL!==null && liters!==null && Math.abs(liters-s.engineDisplacementL)>0.05)return false;
  if (v.ecu && !same(s.ecu,v.ecu)) return false;
  return true;
}
export function isExact(r,v) {
  const s=r.scope;
  // A reference with incomplete applicability remains a reference. A vehicle
  // selector does not establish a scanned ECU or the actual market.
  return matches(r,v)&&s.modelYear!==null&&s.market!==null&&same(s.market,v.market)&&same(s.ecu,v.ecu)&&(s.engineCode===null?s.engineVariant===null&&s.engineDisplacementL===null:same(s.engineCode,v.engineCode));
}
export function resolveDtc(code,v,generic,legacy,scoped=new Map()){
  const records = scoped.get(code)??[];
  if (archived.has(code)||records.length) {
    const candidates=records.filter(r=>matches(r,v));
    return {kind:candidates.length?'scoped':'scope-missing',candidates};
  }
  const row=generic.get(code)||legacy?.[code];
  if (!row) return {kind:'missing'};
  if (Array.isArray(row.makes)&&!row.makes.includes(v.make)) return {kind:'restricted',row};
  return {kind:'generic',row};
}
export function knownCodes(generic,scoped) {
  return [...new Set([...generic.keys(),...scoped.keys()])];
}
