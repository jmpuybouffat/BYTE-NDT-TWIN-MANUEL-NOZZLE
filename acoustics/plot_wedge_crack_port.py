"""Plot received wedge-coupled RF and its coherent steel-leg mode contributions."""
import argparse
import json
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt


def render(source,destination):
    data=json.loads(Path(source).read_text());captures=data['captures']
    titles=['Reference / Référence','Source Z −0.5 mm','Source Z +0.5 mm']
    limit=max(max(c['envelope_displacement_m']) for c in captures)*1e12*1.1
    fig,axes=plt.subplots(3,2,figsize=(14,10),sharex=True)
    for row,(capture,title) in enumerate(zip(captures,titles)):
        left,right=axes[row];t=capture['time_us']
        left.plot(t,np.array(capture['rf_displacement_m'])*1e12,color='#087db5',lw=.9,label='Received RF / RF reçu')
        left.plot(t,np.array(capture['envelope_displacement_m'])*1e12,color='#dc8316',lw=1.3,label='Envelope / Enveloppe')
        left.set_title(title);left.set_ylim(-limit,limit)
        component=capture['components']
        # Monostatic reciprocal PT and TP terms are identical complex signals.
        pt=np.array(component['PT']['rf_displacement_m']);tp=np.array(component['TP']['rf_displacement_m'])
        if np.linalg.norm(pt-tp)>1e-8*max(np.linalg.norm(pt),1e-30):raise ValueError('PT/TP reciprocity check failed')
        for name,values,color in [('P/P',component['PP']['envelope_displacement_m'],'#2494b5'),
                                  ('P↔T',2*np.array(component['PT']['envelope_displacement_m']),'#308a4e'),
                                  ('T/T',component['TT']['envelope_displacement_m'],'#7c4aa8')]:
            right.plot(t,np.array(values)*1e12,label=name,lw=1.3,color=color)
        right.set_title('Steel legs / Trajets dans l’acier');right.set_ylim(0,limit)
        for ax in (left,right):
            ax.set_xlim(t[0],t[-1]);ax.grid(alpha=.2);ax.set_ylabel('Displacement / Déplacement (pm)')
            if row==2:ax.set_xlabel('Absolute time / Temps absolu (µs)')
        if row==0:left.legend(fontsize=8,loc='upper left');right.legend(fontsize=8,loc='upper left')
    fig.suptitle('Wedge contact → finite 3D crack → received RF / Sabot → fissure 3D → RF reçu\n4 MHz centre · 6 × 3 mm crack · cylindrical contact R = 200 mm · declared analytic force 1 N',fontsize=13)
    fig.text(.5,.015,'Research: example wedge data, bonded contact, single-transmission ray field; no fluid film, wall returns or electrical calibration.\nRecherche : sabot exemple, champ de rayons transmis ; pas de couplant, rebonds de paroi ni étalonnage électrique.\nMode contributions are summed coherently before the envelope. Palpage interactif non raccordé.',ha='center',fontsize=9)
    fig.tight_layout(rect=(0,.08,1,.93));fig.savefig(destination,dpi=160);plt.close(fig)


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--source',default='acoustics/WEDGE_FINITE_CRACK_GATED_RF_BENCHMARK.json')
    parser.add_argument('--output',default='acoustics/WEDGE_FINITE_CRACK_GATED_RF.png')
    args=parser.parse_args();render(args.source,args.output)
