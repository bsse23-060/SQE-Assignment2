import {summarize,additionalPasses,blockerSensitivity} from './model.mjs';
const $=id=>document.getElementById(id),inputIds=['pass','fail','blocked'];
const pct=n=>n===null?'N/A':`${(100*n).toFixed(3)}%`;
function clearResults(decision,message=''){
 $('decision').textContent=decision;
 for(const id of ['completed','rate','lower','excluded','additional','coverage','sensitivity'])$(id).textContent='-';
 $('error').textContent=message;
}
function render(){
 try{
  const r=summarize(...inputIds.map(k=>$(k).valueAsNumber));
  $('decision').textContent=r.decision;$('completed').textContent=r.completed;
  $('rate').textContent=pct(r.rate);$('lower').textContent=pct(r.lower);
  $('excluded').textContent=r.blocked;$('error').textContent='';
  const s=blockerSensitivity(r.passes,r.failures,r.blocked);
  $('coverage').textContent=s.attempted ? `${r.completed} / ${s.attempted} (${pct(s.coverage)})` : 'No attempts';
  $('sensitivity').textContent=s.attempted ? (s.min===s.max ? pct(s.min) : `${pct(s.min)} to ${pct(s.max)}`) : 'N/A';
  const remaining=additionalPasses(r.passes,r.failures,r.blocked);
  $('additional').textContent=remaining===null?'Not reachable within 1,000 total':String(remaining);
 }catch(e){clearResults('Invalid input',e.message);}
}
$('experiment').addEventListener('submit',e=>{e.preventDefault();render();});
for(const id of inputIds)$(id).addEventListener('input',()=>clearResults('Not calculated'));
for(const b of document.querySelectorAll('[data-example]'))b.addEventListener('click',()=>{
 const v=b.dataset.example.split(',');inputIds.forEach((k,i)=>$(k).value=v[i]);render();
});
render();
