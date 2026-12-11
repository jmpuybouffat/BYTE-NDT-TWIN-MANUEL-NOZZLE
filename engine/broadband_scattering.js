/* Direct, monostatic scalar Kirchhoff broadband transfer. mm, MHz, us.
   No elastic flaw scattering, wedge, or reflected propagation. */
const BroadbandScattering=(()=>{
 const PI=Math.PI,dot=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0);
 function calculate(source,surface,speed,frequency,{bandwidth=.5,reference=.05}={}){
  if(![speed,frequency,bandwidth,reference].every(v=>Number.isFinite(v)&&v>0))throw Error('Invalid broadband parameters');
  if(bandwidth>0.55)throw Error('Supported amplitude bandwidth fraction <= 0.55');
  const sigma=frequency*bandwidth/2.355,low=frequency-4*sigma,high=frequency+4*sigma;
  const nodes=[];let min=Infinity,max=0;
  for(const q of surface.points){let n=q.n.slice(),toSource=source.center.map((v,i)=>v-q.p[i]);if(q.twoSided&&dot(n,toSource)<0)n=n.map(v=>-v);if(dot(n,toSource)<=0)continue;
   const distances=[],weights=[],mus=[];
   for(const a of source.points){const d=q.p.map((v,i)=>v-a[i]),r=Math.hypot(...d);if(r<speed/frequency/2)continue;
    const emit=Math.max(0,dot(source.direction,d)/r),mu=Math.max(0,-dot(n,d)/r);if(!emit||!mu)continue;
    distances.push(r);weights.push(emit/r/source.points.length);mus.push(mu);min=Math.min(min,r);max=Math.max(max,r);
   }
   if(distances.length)nodes.push({distances,weights,mus,area:q.area});
  }
  if(!nodes.length)return null;
  const margin=6/(2*PI*sigma),start=Math.max(0,2*min/speed-margin),end=2*max/speed+margin,span=end-start;
  const nf=Math.max(65,Math.ceil((high-low)*2*span)+1);
  if(nf>513)throw Error('Broadband spectral window exceeds supported size');
  const df=(high-low)/(nf-1),spectra=[];let excitationSum=0;
  for(let i=0;i<nf;i++){
   const f=low+i*df,k=2*PI*f/speed,excitation=Math.exp(-.5*((f-frequency)/sigma)**2)*(i===0||i===nf-1?.5:1);excitationSum+=excitation;
   let re=0,im=0;
   for(const q of nodes){let ar=0,ai=0,br=0,bi=0;
    for(let j=0;j<q.distances.length;j++){const phase=k*q.distances[j],c=q.weights[j]*Math.cos(phase),s=q.weights[j]*Math.sin(phase);ar+=c;ai+=s;br+=q.mus[j]*c;bi+=q.mus[j]*s;}
    const factor=q.area*k/(2*PI);re-=factor*(ar*bi+ai*br);im+=factor*(ar*br-ai*bi);
   }
   spectra.push({frequency_mhz:f,re:re*excitation/reference,im:im*excitation/reference});
  }
  const dt=Math.min(.025,1/(8*high)),count=Math.ceil(span/dt)+1,rf=[],quadrature=[],envelope=[];let peak=0,peakIndex=0;
  if(count>4096)throw Error('Broadband temporal window exceeds supported size');
  for(let i=0;i<count;i++){const t=start+i*dt;let re=0,im=0;
   for(const h of spectra){const phase=2*PI*h.frequency_mhz*t,c=Math.cos(phase),s=Math.sin(phase);re+=h.re*c+h.im*s;im+=h.im*c-h.re*s;}
   re/=excitationSum;im/=excitationSum;const amp=Math.hypot(re,im);rf.push(re);quadrature.push(im);envelope.push(amp);if(amp>peak){peak=amp;peakIndex=i;}
  }
  return {schema:'BYTE_NDT_BROADBAND_DIRECT_V1',model:'DIRECT_SCALAR_KIRCHHOFF_BROADBAND',start_us:start,step_us:dt,rf,quadrature,envelope,
   peak_amplitude:peak,peak_time_us:start+peakIndex*dt,frequency_mhz:frequency,amplitude_bandwidth_fraction:bandwidth,
   spectra:spectra.map(h=>({...h,re:h.re/excitationSum,im:h.im/excitationSum})),
   source_normalization:'UNIT_PEAK_ANALYTIC_EXCITATION',fixed_reference_amplitude:reference,
   aperture_samples:source.points.length,surface_samples:nodes.length,scope:'DIRECT_HOMOGENEOUS_SCALAR_EFFECTIVE_APERTURE_NO_WEDGE_NO_WALL_BOUNCES',validated_elastic:false};
 }
 function value(event,t,component='envelope'){
  const w=event.waveform;if(!w)return component==='envelope'?event.amp*Math.exp(-.5*((t-event.t)/.6)**2):0;
  const x=(t-w.start_us)/w.step_us,i=Math.floor(x),a=w[component];if(!a||i<0||i>=a.length-1)return 0;return (a[i]+(a[i+1]-a[i])*(x-i))*(w.peak_amplitude>0?event.amp/w.peak_amplitude:1);
 }
 function total(events,t,component='envelope'){
  // Coherent sum of analytic RF where available; legacy envelopes stay separate.
  let re=0,im=0,legacy=0;
  for(const e of events){if(e.waveform){re+=value(e,t,'rf');im+=value(e,t,'quadrature');}else legacy+=value(e,t);}
  return component==='rf'?re:Math.hypot(re,im)+legacy;
 }
 return {calculate,value,total};
})();
if(typeof module!=='undefined')module.exports=BroadbandScattering;
