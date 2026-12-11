const assert=require('node:assert/strict'),S=require('./scalar_scattering'),B=require('./broadband_scattering');
function result(res=3){const c=3.24,f=4,lambda=c/f,n=[-Math.SQRT1_2,0,Math.SQRT1_2],direction=n.map(x=>-x),source=S.aperture([0,0,0],direction,[0,1,0],[Math.SQRT1_2,0,Math.SQRT1_2],8,9,lambda,res),surface=S.rectangle([20,0,-20],n,[0,1,0],6,3,lambda,res);return B.calculate(source,surface,c,f);}
const a=result(3),b=result(4),c=result(5);
assert(Math.abs(a.peak_time_us-2*Math.hypot(20,20)/3.24)<.4);
assert(a.rf.some(v=>v<0)&&a.rf.some(v=>v>0));assert(a.envelope.every(Number.isFinite));
assert(Math.abs(b.peak_amplitude/c.peak_amplitude-1)<.01);
const t=a.peak_time_us,e={waveform:a,amp:a.peak_amplitude,t};
assert(Math.abs(B.total([e],t)-B.value(e,t))<1e-10);
const inverted={...e,waveform:{...a,rf:a.rf.map(v=>-v),quadrature:a.quadrature.map(v=>-v)}};
assert(B.total([e,inverted],t)<1e-10);
assert.equal(B.value(e,-1),0);
assert(Math.abs(B.value({amp:2,t:1},1)-2)<1e-12);
console.log('PASS broadband: travel time, signed RF, quadrature convergence, coherent cancellation, legacy replay');
console.log(JSON.stringify({peak_us:a.peak_time_us,amplitudes:[a,b,c].map(x=>x.peak_amplitude),spectral_samples:a.spectra.length}));
