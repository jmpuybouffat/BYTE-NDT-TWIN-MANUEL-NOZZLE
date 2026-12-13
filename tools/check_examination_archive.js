const fs=require('fs'),assert=require('assert'),crypto=require('crypto'),A=require('../engine/examination_archive.js');
const path=process.argv[2]||'/workspace/exports/BRANCH_SHARED_WELD_EXAMINATION.json';
const raw=JSON.parse(fs.readFileSync(path,'utf8')),digest=x=>crypto.createHash('sha256').update(JSON.stringify(x)).digest('hex'),before=digest(raw);
const packed=A.pack(raw),serialized=JSON.stringify(packed),restored=A.unpack(JSON.parse(serialized));
try{assert.deepStrictEqual(restored,raw);}catch(e){throw Error('Archive structural round trip mismatch: '+e.message.slice(0,200));}
assert.strictEqual(digest(raw),before,'Packing mutated the examination');
assert.deepStrictEqual(A.pack(packed),packed,'Repeated packing changed the archive');
assert.deepStrictEqual(A.unpack(raw),raw,'Legacy archive changed');
assert(serialized.length<32*1024*1024,'The exported examination exceeds the import limit');
const output='/workspace/exports/BRANCH_SHARED_WELD_COMPACT.json';fs.writeFileSync(output,serialized);
console.log('PASS lossless JSON round trip, unchanged RF/calibration/trace, legacy compatibility and import size:',(Buffer.byteLength(serialized)/2**20).toFixed(2),'MiB');
