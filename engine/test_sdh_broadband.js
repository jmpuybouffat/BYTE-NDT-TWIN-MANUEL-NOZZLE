const assert=require('node:assert/strict'),fs=require('node:fs');
const S=require('./scalar_scattering'),B=require('./broadband_scattering');
global.computeBlockAcoustic=require('./block_acoustic_core');const compute=require('./sdh_broadband');
const input={length_mm:120,width_mm:40,thickness_mm:25,holes:[{id:'H1',x_mm:30,depth_mm:5,diameter_mm:3,length_mm:10}],x_mm:25,angle_deg:45,nominal_angle_deg:45,frequency_MHz:4,velocity_m_s:3240,reflections_before_target:0,probe_snapshot:{active_width_mm:8,active_height_mm:9}};
const result=compute(S,B,input,'H1');
assert.equal(result.model,'DIRECT_SCALAR_KIRCHHOFF_BROADBAND');
assert.equal(result.amplitude_percent,100*result.waveform.peak_amplitude);
assert(Math.abs(result.raw_amplitude/.05-result.waveform.peak_amplitude)<1e-12);
assert(Math.abs(result.time_us-2*result.sound_path_mm/3.24)<1.5);
assert.throws(()=>compute(S,B,{...input,reflections_before_target:1},'H1'));
for(const lang of ['FR','EN']){
 const html=fs.readFileSync(`assets/OUVRIR_TWIN_MANUEL_${lang}.html`,'utf8');
 assert(html.includes(fs.readFileSync('engine/broadband_scattering.js','utf8')));
 assert(html.includes(fs.readFileSync('engine/sdh_broadband.js','utf8')));
 assert(html.includes(fs.readFileSync('engine/sdh_broadband_ui.js','utf8')));
}
console.log('PASS direct SDH broadband kernel, amplitude units, time bounds, reflected path rejection, both delivered assets synchronized');
