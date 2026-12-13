const assert=require('assert');const T=require('./elastic_transaction.js');
const state=T.create();state.setInput({pose:{z:0}},{active:true});const a=state.next();assert(a);state.setInput({pose:{z:1}},{active:true});assert(!state.receive({...a,rf:{pose:{z:0}}}));assert(!state.ready);const b=state.next();assert(b);assert(!state.receive({...a,rf:{pose:{z:0}}}));assert(state.receive({...b,rf:{pose:{z:1},rf_displacement_m:[1,2]}}));const snapshot=state.snapshot();snapshot.rf_displacement_m[0]=99;assert.strictEqual(state.snapshot().rf_displacement_m[0],1);state.setInput({pose:{z:2}},{active:true});assert.throws(()=>state.snapshot());const c=state.next();state.receive({...c,error:'outside domain'});assert(!state.next());state.retry();assert(state.next());process.stdout.write('Elastic pose/RF transaction checks passed\n');

const config=T.create();config.setInput({pose:{z:0}},{active:true,wall:false});const old=config.next();config.cancel();config.setInput({pose:{z:0}},{active:true,wall:true});const fresh=config.next();assert(fresh);assert(!config.receive({...old,rf:{wrong:true}}));assert(config.receive({...fresh,rf:{correct:true}}));assert(config.snapshot().correct);

const recovery=T.create();recovery.setInput({pose:{z:0}},{active:true});const interrupted=recovery.next();recovery.retry();const repeated=recovery.next();assert(repeated.request_id!==interrupted.request_id);assert(!recovery.receive({...interrupted,rf:{stale:true}}));assert(recovery.receive({...repeated,rf:{resumed:true}}));

// A new pose must be sent without waiting for an obsolete computation.
const latest=T.create();latest.setInput({pose:{z:0}},{active:true});const obsolete=latest.next();
latest.setInput({pose:{z:1}},{active:true});const priority=latest.next();assert(priority);
assert(priority.request_id!==obsolete.request_id);assert(!latest.receive({...obsolete,rf:{stale:true}}));
assert(latest.pending);assert(latest.receive({...priority,rf:{pose:{z:1}}}));
assert.strictEqual(latest.snapshot().pose.z,1);
// Return to a completed pose even when the intermediate pose was never sent.
latest.setInput({pose:{z:2}},{active:true});latest.setInput({pose:{z:1}},{active:true});
assert(latest.next());
// A malformed matching reply is an explicit error, not an endless pending state.
const malformed=T.create();malformed.setInput({pose:{z:0}},{active:true});const req=malformed.next();
assert(!malformed.receive({...req,fingerprint:'wrong',rf:{}}));
assert.strictEqual(malformed.error,'RF_RESPONSE_FINGERPRINT_MISMATCH');
process.stdout.write('Latest-pose priority, return-to-pose and malformed-response checks passed\n');
