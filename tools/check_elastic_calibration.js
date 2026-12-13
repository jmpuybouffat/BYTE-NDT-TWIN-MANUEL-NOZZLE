const assert=require('node:assert/strict');const E=require('../engine/elastic_calibration.js');
const config={steel_density:7850,steel_longitudinal:5920,wedge_density:1050,wedge_longitudinal:2362.2,wedge_shear:1100,wedge_source_height:8,engine_revision:'CHECK'};
const material={density_kg_m3:7850,longitudinal_m_s:5920,shear_m_s:3240};const probe={frequency_MHz:4,refracted_angle_deg:45,probe_id:'MWB'};
const p={schema:'BYTE_NDT_ELASTIC_SDH_CALIBRATION_V1',id:'TEST',active:true,source_engine_revision:'CHECK',probe,material,source_configuration:config,target_displacement_m:2e-12,transfer:{correction_db:0,method:'NUMERICAL_TEST'},references:[{id:'H1',peak_time_us:10,peak_displacement_m:1e-12},{id:'H2',peak_time_us:20,peak_displacement_m:.5e-12}]};
const raw={configuration:config,material,probe,model:'FINITE_3D_CRACK_WEDGE_SINGLE_TRANSMISSION_RADIATIVE_PORT_V1',analytic_force_peak_N:1,time_us:[9,10,15,20,21],rf_displacement_m:[-1e-12,-1e-12,-1e-12,-.5e-12,-1e-12],envelope_displacement_m:[1e-12,1e-12,1e-12,.5e-12,1e-12]};
const original=JSON.stringify(raw),out=E.apply(raw,p);assert.equal(out.status,'NUMERICAL_ELASTIC_GAIN_APPLIED');assert.equal(JSON.stringify(raw),original);
assert.deepEqual(out.supported,[false,true,true,true,false]);assert.equal(out.rf_displacement_m[0],null);assert.equal(out.rf_displacement_m[4],null);
assert.ok(Math.abs(out.envelope_displacement_m[1]-2e-12)<1e-25);assert.ok(Math.abs(out.envelope_displacement_m[3]-2e-12)<1e-25);assert.ok(out.rf_displacement_m[2]<0);
assert.ok(Math.abs(out.gain_db[2]-9.030899869919436)<1e-12);
assert.equal(E.apply(raw,{...p,probe:{...probe,probe_id:'OTHER'}}).status,'PROBE_MISMATCH');
assert.equal(E.apply(raw,{...p,source_engine_revision:'STALE'}).status,'ENGINE_REVISION_MISMATCH');
assert.equal(E.apply(raw,{...p,active:false}).status,'NOT_ENABLED');
assert.equal(E.apply({...raw,analytic_force_peak_N:2},p).status,'FORCE_NORMALIZATION_MISMATCH');
assert.equal(E.apply(raw,{...p,references:p.references.toReversed()}).status,'INVALID_ELASTIC_REFERENCE_KNOTS');
assert.equal(E.apply({...raw,time_us:[1,2,3,4,5]},p).status,'OUTSIDE_ELASTIC_REFERENCE_TIME_RANGE');
const transferred=E.apply(raw,{...p,transfer:{correction_db:6.020599913279624,method:'NUMERICAL_TEST'}});
assert.ok(Math.abs(transferred.rf_displacement_m[1]-2*out.rf_displacement_m[1])<1e-24);
const sample={elastic_3d_rf:raw,calibration_analysis:out};assert.equal(E.view(sample).elastic_3d_rf.corrected_display,true);assert.equal(JSON.stringify(raw),original);
console.log('PASS elastic calibration: immutable raw, knot targets, dB interpolation, transfer, no extrapolation, provenance guards and saved view');

const amplified=E.apply(raw,p,6.020599913279624);assert.ok(Math.abs(amplified.rf_displacement_m[1]-2*out.rf_displacement_m[1])<1e-24);assert.equal(E.apply(raw,p,61).status,'INVALID_EXAMINATION_GAIN');

assert.equal(E.apply({...raw,model:'FINITE_3D_CRACK_WEDGE_DIRECT_PLUS_THREE_WALL_REFLECTIONS_PER_LEG_V1'},p).status,'NUMERICAL_ELASTIC_GAIN_APPLIED');
