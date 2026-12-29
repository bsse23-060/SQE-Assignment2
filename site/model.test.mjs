import test from 'node:test';import assert from 'node:assert/strict';import {summarize} from './model.mjs';
test('assignment reference acceptance and zero/blocked sample',()=>{for(const [p,f,ref] of [[29,0,.901855],[45,1,.900976],[59,2,.900365]]){const r=summarize(p,f);assert.equal(r.decision,'ACCEPTED');assert.ok(Math.abs(r.lower-ref)<1e-6);}assert.equal(summarize(0,0,3).rate,null);assert.equal(summarize(10,0,4).completed,10);assert.equal(summarize(10,0,4).decision,'INCONCLUSIVE');assert.equal(summarize(28,1).decision,'NOT ACCEPTED');});
test('invalid counts rejected',()=>{for(const n of [-1,NaN,1.5,Infinity,1001,'3'])assert.throws(()=>summarize(n,0));});

test('large samples preserve analytically known boundary values',()=>{assert.ok(Math.abs(summarize(1000,0).lower-Math.pow(.05,.001))<1e-12);assert.ok(Math.abs(summarize(1,999).lower-(1-Math.pow(.95,.001)))<1e-12);assert.equal(summarize(0,1000).lower,0);});

import {additionalPasses} from './model.mjs';
test('planning estimates honor fixed-sample thresholds and blocked count capacity',()=>{
 for(const [p,f,b,n] of [[0,0,0,29],[28,0,0,1],[29,0,0,0],[44,1,0,1],[58,2,0,1],[10,0,4,19],[28,0,972,null],[0,1000,0,null]]){
  assert.equal(additionalPasses(p,f,b),n);
  if(n!==null){
   assert.equal(summarize(p+n,f,b).decision,'ACCEPTED');
   if(n>0)assert.notEqual(summarize(p+n-1,f,b).decision,'ACCEPTED');
  }
 }
 assert.throws(()=>additionalPasses(1,-1));assert.throws(()=>additionalPasses(1000,0,1));
});
