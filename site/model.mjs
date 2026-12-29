// One-sided Clopper-Pearson endpoint; binary inversion of the binomial survival probability.
function counts(...counts){if(counts.some(n=>typeof n!=='number'||!Number.isInteger(n)||n<0)||counts.reduce((a,b)=>a+b,0)>1000)throw new RangeError('Enter nonnegative integer counts totaling at most 1,000.');}
function tail(p,success,total){if(p<=0)return 0;if(p>=1)return 1;let lp=total*Math.log(p),logSum=lp;for(let k=total;k>success;k--){lp+=Math.log(k)-Math.log(total-k+1)+Math.log1p(-p)-Math.log(p);const hi=Math.max(logSum,lp);logSum=hi+Math.log(Math.exp(logSum-hi)+Math.exp(lp-hi));}return Math.min(1,Math.exp(logSum));}
export function summarize(passes,failures,blocked=0){counts(passes,failures,blocked);const completed=passes+failures;let lower=0;if(passes){let lo=0,hi=1;for(let i=0;i<70;i++){const mid=(lo+hi)/2;if(tail(mid,passes,completed)<.05)lo=mid;else hi=mid;}lower=(lo+hi)/2;}return {completed,passes,failures,blocked,rate:completed?passes/completed:null,lower,decision:lower>=.9?'ACCEPTED':completed<29?'INCONCLUSIVE':'NOT ACCEPTED'};}

// Planning only: search for the smallest number of additional PASS outcomes
// that would meet the fixed-sample criterion if there were no further failures.
export function additionalPasses(passes,failures,blocked=0){
 counts(passes,failures,blocked);
 const upper=1000-passes-failures-blocked;
 if(summarize(passes,failures,blocked).decision==='ACCEPTED')return 0;
 if(summarize(passes+upper,failures,blocked).decision!=='ACCEPTED')return null;
 let lo=1,hi=upper;
 while(lo<hi){
  const mid=Math.floor((lo+hi)/2);
  if(summarize(passes+mid,failures,blocked).decision==='ACCEPTED')hi=mid;else lo=mid+1;
 }
 return lo;
}

/** Descriptive sensitivity analysis, not an interval for a population parameter.
 * Each unresolved blocker is assigned either PASS or FAIL only in this what-if.
 * The original confidence rule remains conditional on completed observations.
 */
export function blockerSensitivity(passes, failures, blocked = 0) {
  counts(passes, failures, blocked);
  const completed = passes + failures;
  const attempted = completed + blocked;
  if (attempted === 0) return { attempted, coverage: null, min: null, max: null };
  return {
    attempted, coverage: completed / attempted,
    min: passes / attempted, max: (passes + blocked) / attempted,
  };
}
