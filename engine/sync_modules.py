"""Synchronize standalone kernels into the delivered FR/EN assets.
Operator integration code is maintained in the two HTML assets.
"""
from pathlib import Path
import re
ROOT=Path(__file__).resolve().parents[1]
# Keep the trainer geometry in the dynamically read operator module. Streamlit
# hot reload may retain an older imported front_ui function between sessions.
ui=ROOT/'engine/elastic_operator_ui.js'
body=ui.read_text()
body,n=re.subn(r'// BEGIN_ELASTIC_SECTION_KERNEL.*?// END_ELASTIC_SECTION_KERNEL',lambda _: '// BEGIN_ELASTIC_SECTION_KERNEL\n'+(ROOT/'engine/elastic_section.js').read_text()+'\n// END_ELASTIC_SECTION_KERNEL',body,count=1,flags=re.S)
assert n==1
ui.write_text(body)
body=ui.read_text()
body,n=re.subn(r'// BEGIN_SCAN_BAND_UI.*?// END_SCAN_BAND_UI',lambda _: '// BEGIN_SCAN_BAND_UI\n'+(ROOT/'engine/scan_band_ui.js').read_text()+'\n// END_SCAN_BAND_UI',body,count=1,flags=re.S)
assert n==1
ui.write_text(body)
for marker,name in [('TUBE_ACCESS_KERNEL','tube_access.js'),('TUBE_ACCESS_UI','tube_access_ui.js'),('SCAN_BAND_VIEW','scan_band_view.js'),('SCAN_BAND_GUIDANCE','scan_band_guidance.js')]:
    body=ui.read_text()
    body,n=re.subn(r'// BEGIN_'+marker+r'.*?// END_'+marker,lambda _: '// BEGIN_'+marker+'\n'+(ROOT/'engine'/name).read_text()+'\n// END_'+marker,body,count=1,flags=re.S)
    assert n==1
    ui.write_text(body)
for lang in ('FR','EN'):
    path=ROOT/f'assets/OUVRIR_TWIN_MANUEL_{lang}.html'
    text=path.read_text()
    access_kernel='<script id="tubeAccessKernel">'+(ROOT/'engine/tube_access.js').read_text()+'</script>'
    if '<script id="tubeAccessKernel">' in text:
        text=re.sub(r'<script id="tubeAccessKernel">.*?</script>',lambda _:access_kernel,text,count=1,flags=re.S)
    else:text=text.replace('</head>',access_kernel+'</head>')
    for id,name in [('broadbandScatteringKernel','broadband_scattering.js')]:
        text,n=re.subn(r'(<script id="'+id+r'">).*?(</script>)',lambda m:m[1]+(ROOT/'engine'/name).read_text()+m[2],text,count=1,flags=re.S)
        assert n==1
    start=text.index('/* Selected direct SDH reference, same broadband scalar kernel as nozzle RF. */')
    end=text.index('// BEGIN_BLOCK_WORKBENCH',start)
    text=text[:start]+(ROOT/'engine/sdh_broadband.js').read_text()+'\n'+text[end:]
    text,n=re.subn(r'<script>let broadbandSDHBusy=false;.*?</script>',lambda m:'<script>'+(ROOT/'engine/sdh_broadband_ui.js').read_text()+'</script>',text,count=1,flags=re.S)
    assert n==1
    text,n=re.subn(r'<script>/\* Read-only display of saved synthetic waveforms\..*?</script>',lambda m:'<script>'+(ROOT/'engine/archived_rf.js').read_text()+'\n'+(ROOT/'engine/elastic_calibration.js').read_text()+'\n'+(ROOT/'engine/archived_rf_ui.js').read_text()+'\n'+(ROOT/'engine/physical_report.js').read_text()+'\n'+(ROOT/'engine/examination_log.js').read_text()+'</script>',text,count=1,flags=re.S)
    assert n==1
    text,n=re.subn(r'<script>/\* Explicitly resume a compatible recorded pose,.*?</script>',lambda m:'<script>'+(ROOT/'engine/variation_operator_ui.js').read_text()+'</script>',text,count=1,flags=re.S)
    assert n==1
    guard='<script id="elasticOfflineGuard">'+(ROOT/'engine'/'elastic_offline_guard.js').read_text()+'</script>'
    if '<script id="elasticOfflineGuard">' in text:
        text=re.sub(r'<script id="elasticOfflineGuard">.*?</script>',lambda _:guard,text,count=1,flags=re.S)
    else:text=text.replace('</body>',guard+'</body>')
    path.write_text(text)
