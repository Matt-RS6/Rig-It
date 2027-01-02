"""Writes resources/managed_materials/rigit_lit.program: the variants of rigit_lit.cg with their parameters.   python3 lit_programs.py"""
import os
o = ['// Written by rigit/tools/lit_programs.py. Applied by source/main/gfx/LitMaterials.cpp']
V = [(sh, *k) for sh in (0, 1) for k in ((0, 0, ''), (0, 1, ''), (1, 0, ''), (1, 1, ''), (1, 1, 'leaf'), (1, 1, 'grass'), (1, 0, 'belt'))]
for sh, tex, vc, leaf in V:
    name_, belt, leaf = leaf, leaf == 'belt', '' if leaf == 'belt' else leaf
    n = 'rigit_lit'+('_shadow' if sh else '')+('_tex' if tex else '')+('_vc' if vc else '')+('_'+name_ if name_ else ''); D = [x for x, y in (('SHADOW', sh), ('TEX', tex), ('VC', vc), ('LEAF', leaf), ('GRASS', leaf == 'grass'), ('BELT', belt)) if y]; d = ' '.join('-D'+x for x in D)
    v = ['wvp worldviewproj_matrix', 'world world_matrix', 'fog fog_params', 'eye camera_position']+[f'{a}{i} {b} {i}' for i in range(3 if leaf else 5) for a, b in (('lp', 'light_position'), ('lc', 'light_diffuse_colour'), ('la', 'light_attenuation'), ('ld', 'light_direction'), ('ls', 'spotlight_params'))]+([f'texWvp{i} texture_worldviewproj_matrix {i}' for i in range(3)] if sh else [])+(['wind time_0_x 1000'] if leaf else [])
    if belt: v.append('texMat texture_matrix 0')
    f = ['ambient ambient_light_colour', 'sun light_diffuse_colour 0', 'sunDir light_position 0', 'matEmi surface_emissive_colour', 'fogCol fog_colour']+([] if leaf else ['matSpec surface_specular_colour', 'shininess surface_shininess'])+([] if vc else ['matAmb surface_ambient_colour', 'matDif surface_diffuse_colour'])+([f'px{i} inverse_texture_size {i+tex}' for i in range(3)] if sh else [])
    fix = {'v': (['slack float4 0.03 0.10 0.40 0'] if sh else [])+(['reach float4 60 1.2 0 0'] if leaf == 'grass' else []), 'f': ['splits float4 0.1 16 75 350'] if sh else []}
    for kind, entry, prof, pr in (('vertex', 'rigit_vs', 'vs_3_0 vs_2_x arbvp1', v), ('fragment', 'rigit_ps', 'ps_3_0 ps_2_x arbfp1', f)):
        o.append(f'{kind}_program {n}_{entry[-2:]} cg\n{{\n\tsource rigit_lit.cg\n\tprofiles {prof}\n\tentry_point {entry}'+(f'\n\tcompile_arguments {d}' if d else '')+'\n\tdefault_params\n\t{\n'+''.join(f'\t\tparam_named_auto {x}\n' for x in pr)+''.join(f'\t\tparam_named {x}\n' for x in fix[kind[0]])+'\t}\n}')
o.append('vertex_program rigit_lit_glow_vs cg\n{\n\tsource rigit_lit.cg\n\tprofiles vs_3_0 vs_2_x arbvp1\n\tentry_point rigit_glow_vs\n\tdefault_params\n\t{\n\t\tparam_named_auto wvp worldviewproj_matrix\n\t\tparam_named_auto fog fog_params\n\t}\n}\nfragment_program rigit_lit_glow_ps cg\n{\n\tsource rigit_lit.cg\n\tprofiles ps_3_0 ps_2_x arbfp1\n\tentry_point rigit_glow_ps\n\tdefault_params\n\t{\n\t\tparam_named_auto matEmi surface_emissive_colour\n\t}\n}')
open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../resources/managed_materials/rigit_lit.program'), 'w').write('\n'.join(o)+'\n')
