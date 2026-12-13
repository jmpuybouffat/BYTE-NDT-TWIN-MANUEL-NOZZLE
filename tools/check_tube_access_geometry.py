"""Independent checks of the common weld frame and branch barrel planning."""
import copy
import json
import subprocess
from pathlib import Path
import numpy as np
from tube_access import frame,to_local,to_world,pose_geometry,branch_access
from scan_band_geometry import build
from nozzle_domain import Domain

ROOT=Path(__file__).resolve().parents[1]


def main():
    case=json.loads((ROOT/'assets/BYTE_NDT_WELD_GUIDANCE_DEMO.json').read_text())
    original=copy.deepcopy(case);g=case['geometry']
    points=np.array([[200,0,-100],[167,77,49],[0,0,0],[-13,17,321.]])
    for angle in (30,63,90):
        for offset in (0,25):
            geometry={**g,'axis_angle_deg':angle,'offset_mm':offset}
            for surface in ('MAIN','BRANCH'):
                f=frame(geometry,surface)
                np.testing.assert_allclose(f['rotation'].T@f['rotation'],np.eye(3),atol=1e-14)
                np.testing.assert_allclose(np.linalg.det(f['rotation']),1,atol=1e-14)
                np.testing.assert_allclose(to_world(to_local(points,f),f),points,atol=1e-12)
                for az,z,h in ((0,250,0),(90,300,45),(-50,275,180)):
                    pose=pose_geometry(geometry,dict(azimuth_deg=az,z_mm=z,heading_deg=h),surface)
                    np.testing.assert_allclose(pose['normal']@pose['along'],0,atol=1e-14)
                    self_local=to_local(pose['entry_mm'],f)
                    np.testing.assert_allclose(np.linalg.norm(self_local[:2]),f['radius_mm'],atol=1e-12)
                    np.testing.assert_allclose(self_local[2],z,atol=1e-12)
    primary=build(case);secondary=build(case,access_surface='BRANCH')
    np.testing.assert_array_equal([s['target_mm'] for s in primary['samples']],[s['target_mm'] for s in secondary['samples']])
    assert case==original,'Access selection changed the examination'
    accepted=[]
    for cfg in secondary['configurations']:
        for route in cfg['routes']:
            target=secondary['samples'][route['target_id']]['target_mm']
            np.testing.assert_allclose(route['points_mm'][-1],target,atol=1e-7)
            np.testing.assert_allclose(route['points_mm'][0],pose_geometry(g,route,'BRANCH')['entry_mm'],atol=1e-7)
            actual=sum(np.linalg.norm(np.array(b)-a) for a,b in zip(route['points_mm'][:-1],route['points_mm'][1:]))
            np.testing.assert_allclose(actual,route['sound_path_mm'],atol=1e-7)
            if route['access_status']=='NINE_POINT_FOOTPRINT_CHECK_PASSED':accepted.append(route)
    assert accepted,'No branch-access test route'
    blocked=copy.deepcopy(accepted[0]);blocked['z_mm']=0
    assert branch_access(case,blocked)!='NINE_POINT_FOOTPRINT_CHECK_PASSED'
    excluded=copy.deepcopy(case);r=accepted[0];excluded['scan_zones'].append(dict(access_surface='BRANCH',assessment='INACCESSIBLE',azimuth_start_deg=r['azimuth_deg']-.001,azimuth_end_deg=r['azimuth_deg']+.001,z_start_mm=r['z_mm']+1,z_end_mm=r['z_mm']+1.01))
    assert branch_access(excluded,r)=='DECLARED_EXCLUDED_ZONE'
    assert not secondary['complete_volume_coverage_proven']
    domain=Domain(case)
    assert domain.contains([-190,0,0])
    assert not domain.contains([0,0,-300])
    assert domain.segment_covered([190,0,-300],[190,0,-250])
    assert not domain.segment_covered([190,0,-300],[-190,0,-300])
    assert not domain.contains(to_world([0,0,300],domain.branch))
    assert domain.free_surface(to_world([0,80,300],domain.branch),[0,1,0])
    assert not domain.free_surface(to_world([0,80,200],domain.branch),[0,1,0])
    assert domain.free_surface(to_world([0,68,300],domain.branch),[0,-1,0])
    assert all(domain.contains(s['target_mm']) for s in secondary['samples'])
    for route in accepted:assert domain.geometric_route_valid(route)
    fixtures=[]
    for route in accepted[::max(1,len(accepted)//12)]:
        value=pose_geometry(g,route,'BRANCH')
        fixtures.append(dict(pose={k:route[k] for k in ('azimuth_deg','z_mm','heading_deg')},entry=value['entry_mm'].tolist(),normal=value['normal'].tolist(),along=value['along'].tolist(),allowed=branch_access(case,route)))
    check="""const fs=require('fs'),assert=require('assert'),A=require('./engine/tube_access.js');const d=JSON.parse(fs.readFileSync(0,'utf8'));for(const x of d.fixtures){const p=A.pose(d.case.geometry,x.pose,'BRANCH');for(const k of ['entry','normal','along'])assert(Math.hypot(...p[k].map((v,i)=>v-x[k][i]))<1e-8);assert.strictEqual(A.footprint(d.case,x.pose).reason,x.allowed);}console.log('PASS browser/backend access frames and footprint agreement');"""
    subprocess.run(['node','-e',check],cwd=ROOT,input=json.dumps({'case':case,'fixtures':fixtures}).encode(),check=True)
    print('PASS rigid frames, local normals, unchanged shared weld, world-registered branch paths, finite-barrel/excluded-zone guards',flush=True)
    print('Branch material-checked geometry:',secondary['sampled_targets_with_accessible_ray'],'accessible target samples of',secondary['sampled_targets'],'; not full joint coverage',flush=True)


if __name__=='__main__':main()
