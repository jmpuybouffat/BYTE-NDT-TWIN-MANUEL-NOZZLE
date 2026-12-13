"""Independent Python/JS Fermat comparison including axial, azimuth and heading changes."""
import json,subprocess,math
from pathlib import Path
from acoustics.wedge_paths import cylinder_paths,incident_angle_deg
from acoustics.elastic_interface import Solid
import numpy as np
steel=Solid(7850,5920,3240);wedge=2362.2;R=200;target=np.array([190*math.cos(math.radians(-50)),190*math.sin(math.radians(-50)),-90])
cases=[]
for az,z,heading in [(-50,-100,0),(-50,-99,0),(-49.5,-100,0),(-50,-100,5),(-50,-100,-5),(-48,-98,10)]:
 a,h=np.radians([az,heading]);n=np.array([np.cos(a),np.sin(a),0]);along=np.cos(h)*np.array([0,0,1])+np.sin(h)*np.array([-n[1],n[0],0]);s=208*n+np.array([0,0,z])-8*math.tan(math.radians(incident_angle_deg(45,wedge,3240)))*along
 for mode,c in [('P',5920),('T',3240)]:
  paths=cylinder_paths(steel,s,target,wedge,mode=mode,outer_radius_mm=200,thickness_mm=20);assert paths
  cases.append({'s':s.tolist(),'t':target.tolist(),'c':c/1000,'expected':paths[0]})
js="const S=require('./engine/elastic_section.js');const fs=require('fs');const a=JSON.parse(fs.readFileSync(0,'utf8'));process.stdout.write(JSON.stringify(a.map(x=>S.path(x.s,x.t,200,20,2.3622,x.c))))"
r=json.loads(subprocess.check_output(['node','-e',js],input=json.dumps(cases).encode()))
for a,b in zip(cases,r):
 assert b
 for k in ['time_us','incidence_deg','refracted_deg']:assert abs(a['expected'][k]-b[k])<1e-6,(k,a,b)
 assert np.linalg.norm(np.array(a['expected']['entry_mm'])-b['entry_mm'])<1e-5
print('PASS 12 independent cylinder path comparisons: Z, azimuth and heading; entry, angles and times')
