"""Import the real compact two-surface dossier and re-export it through the UI."""
import asyncio,json,os
from pathlib import Path
from playwright.async_api import async_playwright


async def main():
 path=Path('/workspace/exports/BRANCH_SHARED_WELD_COMPACT.json');original=json.loads(path.read_text())
 async with async_playwright() as p:
  b=await p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']);page=await b.new_page(ignore_https_errors=True,viewport={'width':1550,'height':1250});errors=[]
  page.on('pageerror',lambda e:errors.append(str(e)));await page.goto(os.environ.get('BYTE_NDT_TEST_URL','http://127.0.0.1:8513'))
  label='Reprendre un dossier JSON / Resume an examination JSON'
  for _ in range(160):
   root=None
   for candidate in page.frames:
    if await candidate.get_by_text(label,exact=True).count():root=candidate;break
   if root:break
   await page.wait_for_timeout(500)
  assert root;await root.get_by_text(label,exact=True).click()
  await root.locator('input[type=file]').first.set_input_files(str(path))
  await root.get_by_role('button',name='Reprendre ce dossier / Resume this dossier',exact=True).click()
  for _ in range(240):
   f=next((x for x in page.frames if x.name=='twinFrame'),None)
   try:
    if f and await f.evaluate("typeof samples!=='undefined' && samples.length===2 && !!document.getElementById('probeAccessSurface') && C.manual_scan?.active_surface==='BRANCH'"):break
   except Exception:pass
   await page.wait_for_timeout(500)
  else:raise AssertionError(errors or 'Compact dossier did not load')
  await page.wait_for_timeout(1500);f=next(x for x in page.frames if x.name=='twinFrame')
  assert await f.evaluate("!!C.manual_scan_band_plan && !!C.manual_scan_band_plans.MAIN && !!C.manual_scan_band_plans.BRANCH")
  assert await f.evaluate('C.manual_scan_band_plan.configurations[5].routes[0].pose_frame!==undefined')
  for i,sample in enumerate(original['manual_scan']['samples']):
   assert await f.evaluate('(i)=>samples[i].elastic_3d_rf.rf_displacement_m',i)==sample['elastic_3d_rf']['rf_displacement_m']
   assert await f.evaluate('(i)=>samples[i].calibration_id',i)==sample['calibration_id']
  await f.evaluate("BYTE_NDT.manualWorkflow.show('report')")
  await f.locator('#reviewPoint').select_option('1')
  assert 'Second tube' in await f.locator('#reviewMeta').inner_text()
  async with page.expect_download() as downloaded:await f.evaluate("document.getElementById('download').click()")
  exported=await downloaded.value;out=Path('/workspace/exports/BRANCH_SHARED_WELD_REOPENED.json');await exported.save_as(out)
  data=json.loads(out.read_text());assert out.stat().st_size<32*1024*1024
  assert data['examination_archive']['schema']=='BYTE_NDT_EXAMINATION_ARCHIVE_DEDUP_V1'
  assert data['manual_scan']['active_surface']=='BRANCH'
  for actual,expected in zip(data['manual_scan']['samples'],original['manual_scan']['samples']):assert actual['elastic_3d_rf']['rf_displacement_m']==expected['elastic_3d_rf']['rf_displacement_m']
  assert not errors,errors
  Path('/workspace/exports/ARCHIVE_RESUME_BROWSER_CHECKS.json').write_text(json.dumps({'tested_url':os.environ.get('BYTE_NDT_TEST_URL','http://127.0.0.1:8513'),'two_accesses_restored':True,'RF_and_calibration_unchanged':True,'active_plan_restored':True,'reexport_below_import_limit':True,'export_bytes':out.stat().st_size,'errors':errors},indent=2))
  print('PASS compact dossier import, both surfaces, unchanged RF/calibration, review and re-export:',round(out.stat().st_size/2**20,2),'MiB',flush=True)
  await b.close()


if __name__=='__main__':asyncio.run(main())
