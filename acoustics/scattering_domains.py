"""Physical model routing. Size/wavelength alone does not select a solver."""
import math


def assess(frequency_mhz, longitudinal_speed, shear_speed, length_mm, width_mm,
           *, hypothesis='OPEN_TRACTION_FREE_CRACK',density_contrast=None,radius_mm=None):
    values=(frequency_mhz,longitudinal_speed,shear_speed,length_mm,width_mm)
    if not all(isinstance(v,(int,float)) and not isinstance(v,bool) and math.isfinite(v) and v>0 for v in values):
        raise ValueError('Positive finite frequency, speeds and dimensions required')
    if longitudinal_speed**2<=4*shear_speed**2/3:raise ValueError('Positive bulk modulus required')
    if hypothesis not in ('OPEN_TRACTION_FREE_CRACK','WEAK_DENSITY_INCLUSION'):
        raise ValueError('Explicit supported indication hypothesis required')
    waves={}
    for mode,c in [('L',longitudinal_speed),('T',shear_speed)]:
        wavelength=c/(frequency_mhz*1000)
        waves[mode]=dict(wavelength_mm=wavelength,length_over_wavelength=length_mm/wavelength,
                         width_over_wavelength=width_mm/wavelength,k_length=2*math.pi*length_mm/wavelength,
                         k_width=2*math.pi*width_mm/wavelength)
    if hypothesis=='OPEN_TRACTION_FREE_CRACK':
        return dict(hypothesis=hypothesis,waves=waves,transmission_assumption='NEGLIGIBLE_DIRECT_TRANSMISSION_THROUGH_OPEN_CRACK',
            kirchhoff=dict(physical_family_compatible=True,status='APPROXIMATE_FINITE_ELASTIC_OPEN_CRACK_IMPLEMENTED',
                           size_alone_establishes_validity=False),
            born=dict(physical_family_compatible=False,status='EXCLUDED_FOR_OPAQUE_TRACTION_FREE_CRACK'),
            gtd=dict(physical_family_compatible=True,status='CANONICAL_2D_SH_HALFPLANE_ONLY_NOT_COUPLED_FINITE_CRACK',
                     requires=['edge geometry','polarization','distance/wavelength','shadow/specular transition treatment','Kirchhoff overlap subtraction']))
    if not isinstance(density_contrast,(int,float)) or not math.isfinite(density_contrast) or not isinstance(radius_mm,(int,float)) or not math.isfinite(radius_mm) or radius_mm<=0:
        raise ValueError('Finite density contrast and positive inclusion radius required')
    ka=2*math.pi*radius_mm/waves['T']['wavelength_mm']
    return dict(hypothesis=hypothesis,waves=waves,point_born_domain_accepted=abs(density_contrast)<=.05 and ka<=.35,
                density_contrast_fraction=density_contrast,kT_radius=ka,
                born=dict(physical_family_compatible=True,status='WEAK_POINT_DENSITY_MODEL_IMPLEMENTED'),
                kirchhoff=dict(physical_family_compatible=False,status='NOT_AN_OPEN_CRACK'),
                gtd=dict(physical_family_compatible=False,status='NO_SHARP_FREE_EDGE_IN_THIS_INCLUSION_MODEL'))
