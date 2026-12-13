"""Check circumferential motion across the branch azimuth seam, without RF."""
import asyncio,os,math
from playwright.async_api import async_playwright


async def main():
 async with async_playwright() as p:
  b=await p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']);page=await b.new_page(ignore_https_errors=True)
  await page.goto(os.environ.get('BYTE_NDT_TEST_URL','http://127.0.0.1:8513'))
  label='Ouvrir le cas soudure — vue et palpage guidé / Open weld case — view and guided scan'
  for _ in range(160):
   root=None
   for candidate in page.frames:
    if await candidate.get_by_role('button',name=label).count():root=candidate;break
   if root:break
   await page.wait_for_timeout(500)
  assert root;await root.get_by_role('button',name=label).click()
  for _ in range(160):
   f=next((x for x in page.frames if x.name=='twinFrame'),None)
   try:
    if f and await f.evaluate('C.indications[0]?.id==="MF_W1" && !!document.getElementById("probeAccessSurface")'):break
   except Exception:pass
   await page.wait_for_timeout(250)
  else:raise AssertionError('No surface selector')
  await page.wait_for_timeout(1500);f=next(x for x in page.frames if x.name=='twinFrame')
  await f.evaluate("BYTE_NDT.manualWorkflow.show('prepare')")
  await f.locator('#probeAccessSurface').select_option('BRANCH')
  count=await f.evaluate('samples.length');flaws=await f.evaluate('JSON.stringify(C.indications)')
  assert await f.evaluate('manualTarget(179.9,z)')
  start=await f.evaluate('probePoint(az,z)')
  await f.evaluate('manualNudge(1,0)')
  end=await f.evaluate('probePoint(az,z)')
  assert await f.evaluate('az')< -179
  distance=math.dist(start,end);assert abs(distance-.5)<1e-4,distance
  assert await f.evaluate('samples.length')==count
  assert await f.evaluate('JSON.stringify(C.indications)')==flaws
  print('PASS 0.5 mm branch circumferential step crosses +180/-180 without a 360-degree jump or an extra recorded point',flush=True)
  await b.close()


if __name__=='__main__':asyncio.run(main())
