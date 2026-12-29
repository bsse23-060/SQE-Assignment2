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

import {blockerSensitivity} from './model.mjs';
test('what-if endpoints match every binary completion pattern for small counts',()=>{
  for(let p=0;p<=4;p++) for(let f=0;f<=4;f++) for(let b=0;b<=7;b++){
    const s=blockerSensitivity(p,f,b);
    const known=Array(p).fill(1).concat(Array(f).fill(0));
    if(!known.length && !b){ assert.deepEqual(s,{attempted:0,coverage:null,min:null,max:null}); continue; }
    const outcomes=[];
    for(let mask=0;mask<2**b;mask++){
      const complete=known.concat(Array.from({length:b},(_,i)=>(mask>>i)&1));
      outcomes.push(complete.reduce((a,x)=>a+x,0)/complete.length);
    }
    assert.equal(s.min,Math.min(...outcomes)); assert.equal(s.max,Math.max(...outcomes));
    assert.equal(s.coverage,known.length/s.attempted); assert.equal(s.attempted,p+f+b);
  }
});
test('all-blocked, cap and invalid counts stay distinct from the completed-case decision',()=>{
  assert.deepEqual(blockerSensitivity(0,0,1000),{attempted:1000,coverage:0,min:0,max:1});
  assert.deepEqual(blockerSensitivity(500,500,0),{attempted:1000,coverage:1,min:.5,max:.5});
  assert.deepEqual(blockerSensitivity(29,0,71),{attempted:100,coverage:.29,min:.29,max:1});
  assert.equal(summarize(29,0,71).decision,'ACCEPTED');
  for(const args of [[0,0,1001],[0,-1,2],[1.5,0,0],[1,0,NaN]])assert.throws(()=>blockerSensitivity(...args),RangeError);
});
