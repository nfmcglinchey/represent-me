const assert=require('node:assert/strict'),t=require('../docs/transfer.js');
class Storage{constructor(o={}){this.o=new Map(Object.entries(o))}get length(){return this.o.size}key(i){return [...this.o.keys()][i]}getItem(k){return this.o.get(k)??null}setItem(k,v){this.o.set(k,v)}removeItem(k){this.o.delete(k)}}
const old=new Storage({rcChoices3:'{"119-s4668-house-amendments":"Yes","hr2347":"No"}',rmWatchUS:'{"s4668":"2026-12-21"}',rmLessons:'{"0":1}',rmDistrict119:'KY-06','rollcheck-ky22':'{"d":5,"v":["Yes",null]}','rmPoll3-KY-06-119-s4668-house-amendments':'[4,2]',sessionToken:'never export'});
const backup=t.snapshot(old);assert(!backup.includes('sessionToken'));
const fresh=new Storage();t.apply(fresh,t.plan(fresh,backup));assert.equal(t.snapshot(fresh),backup);
const conflict=new Storage({rcChoices3:'{"119-s4668-house-amendments":"No","future":"Yes"}'});
const p=t.plan(conflict,backup);assert.equal(p.conflicts.length,1);t.apply(conflict,p);assert.deepEqual(JSON.parse(conflict.getItem('rcChoices3')),{'119-s4668-house-amendments':'No',future:'Yes',hr2347:'No'});
t.apply(conflict,t.plan(conflict,backup,true));assert.equal(JSON.parse(conflict.getItem('rcChoices3'))['119-s4668-house-amendments'],'Yes');
for(const data of ['{}','{"format":"represent-me-private-history","version":1,"records":{"__proto__":"x"}}','{"format":"represent-me-private-history","version":1,"records":{"rcChoices3":"{\\"constructor\\":\\"Yes\\"}"}}'])assert.throws(()=>t.plan(fresh,data));
console.log('Private history round trip, merge, conflicts, and unknown record rejection passed');
