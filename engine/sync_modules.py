"""Synchronize standalone kernels into the delivered FR/EN assets.
Operator integration code is maintained in the two HTML assets.
"""
from pathlib import Path
import re
ROOT=Path(__file__).resolve().parents[1]
for lang in ('FR','EN'):
    path=ROOT/f'assets/OUVRIR_TWIN_MANUEL_{lang}.html'
    text=path.read_text()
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
