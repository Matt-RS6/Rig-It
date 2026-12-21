import bpy, os, subprocess, math
from collections import defaultdict
from mathutils import Vector as V
SRC='/home/claude/truck/pickup_lowpoly_v2.blend'; OUT='/home/claude/truck/rigit_out'; PFX='pickup_'
bpy.ops.wm.open_mainfile(filepath=SRC); D=bpy.data.objects; dg=bpy.context.evaluated_depsgraph_get()
for f in os.listdir(OUT): os.remove(f'{OUT}/{f}')
conv=lambda p:(p.x,p.z,-p.y)                      # Blender Z-up -> RoR Y-up, front stays -X
# ---- palette: one tiny texture, one swatch per material ----
mats=['paint_main','paint_lower','chrome','black_trim','steel','frame_black','rubber','lamp_clear','lamp_red','lamp_amber','interior','cast_metal','wheel_paint']
from PIL import Image
srgb=lambda c:int(255*(12.92*c if c<.0031308 else 1.055*c**(1/2.4)-.055)+.5)
im=Image.new('RGB',(256,256))
for i,m in enumerate(mats):
    b=next(n for n in bpy.data.materials[m].node_tree.nodes if n.type=='BSDF_PRINCIPLED'); im.paste(tuple(srgb(c) for c in b.inputs['Base Color'].default_value[:3]),((i%4)*64,(i//4)*64,(i%4)*64+64,(i//4)*64+64))
im.save(f'{OUT}/{PFX}palette.png'); Image.new('RGBA',(8,8),(0,0,0,0)).save(f'{OUT}/{PFX}clear.png'); Image.new('RGBA',(32,32),(70,90,95,90)).save(f'{OUT}/{PFX}glass.png'); Image.new('RGB',(32,32),(30,30,31)).save(f'{OUT}/{PFX}tire.png')
uvof=lambda m:((mats.index(m)%4)*.25+.125,(mats.index(m)//4)*.25+.125)
def gather(names,rel=None,xf=None):
    sub=defaultdict(lambda:[{},[]])
    for n in names:
        o=D[n]; e=o.evaluated_get(dg); me=e.to_mesh(); me.calc_loop_triangles(); Mw=o.matrix_world; N=Mw.to_3x3().inverted().transposed(); cn=me.corner_normals
        for t in me.loop_triangles:
            m=me.materials[t.material_index].name; glass=m=='glass'; V_,F=sub['glass' if glass else 'palette']; uv=(.5,.5) if glass else uvof(m); idx=[]
            for vi,li in zip(t.vertices,t.loops):
                p=Mw@me.vertices[vi].co; nn=(N@cn[li].vector).normalized(); p=conv(p-(V(rel) if rel else V())); nn=conv(nn)
                if xf: p=xf(p); nn=xf(nn)
                k=tuple(round(a,5) for a in (*p,*nn,*uv)); idx.append(V_.setdefault(k,len(V_)))
            if len(set(idx))==3: F.append(idx)
        e.to_mesh_clear()
    return sub
def write(name,sub,flip=False):
    x=['<mesh><submeshes>']
    for mk,(vs,fs) in sub.items():
        x.append(f'<submesh material="{PFX}{mk}" usesharedvertices="false" use32bitindexes="false" operationtype="triangle_list"><faces count="{len(fs)}">'); x+=[f'<face v1="{a}" v2="{b}" v3="{c}"/>' for a,b,c in fs]
        x.append(f'</faces><geometry vertexcount="{len(vs)}"><vertexbuffer positions="true" normals="true" texture_coords="1" texture_coord_dimensions_0="2">')
        x+=[f'<vertex><position x="{a}" y="{b}" z="{c}"/><normal x="{d}" y="{e}" z="{f}"/><texcoord u="{u}" v="{v}"/></vertex>' for a,b,c,d,e,f,u,v in vs]; x.append('</vertexbuffer></geometry></submesh>')
    x.append('</submeshes></mesh>'); p=f'{OUT}/{name}'; open(p+'.xml','w').write(''.join(x)); r=subprocess.run(['OgreXMLConverter','-q','-log','/tmp/ogx.log',p+'.xml',p],capture_output=True,text=True); os.remove(p+'.xml')
    assert os.path.exists(p),r.stdout+r.stderr
    return sum(len(f) for _,f in sub.values())
kids=lambda n:[n]+[c.name for c in D[n].children]
G={'hood':['Hood'],'nose':['HeaderPanel','Grille','Headlight_L','Headlight_R','TurnSignal_L','TurnSignal_R'],
 'cab':['Cab_Shell','Cab_FloorFirewall','Cowl','Glass_Windshield','Glass_Rear','Dashboard','Seat_Bench','SteeringWheel'],
 'bumper_front':['Bumper_Front'],'bumper_rear':['Bumper_Rear','LicensePlate_Rear'],'bed':['Bed_Floor','Bed_FrontWall','Bed_RearSill'],'tailgate':['Tailgate'],
 'frame':['Frame','FuelTank','Exhaust'],'engine':['Engine','AirCleaner','FanBelts','Transmission','ExhaustManifold_L','ExhaustManifold_R'],'radiator':['Radiator','Battery'],'driveshaft':['Driveshaft'],
 'axle_rear':['Axle_Rear','Brake_Rear_L','Brake_Rear_R','LeafSpring_Rear_L','LeafSpring_Rear_R']}
for s in 'LR':
    G['fender_'+s]=['Fender_'+s,'InnerFender_'+s,'SideMarker_'+s]; G['door_'+s]=kids('Door_'+s); G['bedside_'+s]=['Bedside_'+s,'Taillight_'+s]
    G['arm_low_'+s]=['ControlArm_Lower_'+s]; G['arm_up_'+s]=['ControlArm_Upper_'+s]; G['knuckle_'+s]=['Knuckle_'+s,'Brake_Front_'+s]; G['spring_'+s]=['CoilSpring_Front_'+s,'Shock_Front_'+s]; G['shock_rear_'+s]=['Shock_Rear_'+s]
used={n for g in G.values() for n in g}; skip={o.name for o in D}-used; print('not in bodies:',sorted(skip))
tot=0
for g,n in G.items(): tot+=write(f'{PFX}{g}.mesh',gather(n))
# rim: local X is the axle, outer face at +X. Source: right rim, whose outward direction is Blender +Y = RoR -Z
o=D['Rim_Front_R']; rot=lambda p:(-p[2],p[1],p[0]); tot+=4*write(f'{PFX}rim.mesh',gather(['Rim_Front_R'],rel=o.location,xf=rot)); print('meshes',len(G)+1,'tris',tot)

# ---------------- truck file ----------------
N=[];name={}
def node(k,x,y,z,opt='n'): name[k]=len(N); N.append((x,y,z,opt)); return k
X=[-.75,.71,2.13,2.87,3.81,4.41]; Z=[-.92,-.45,.45,.92]; Y=[.50,1.13]
for i,x in enumerate(X):
    for j,y in enumerate(Y):
        for k,z in enumerate(Z): node(f'B{i}{j}{k}',x,y,z)
for x,n in((1.20,'F'),(1.98,'R')):
    for z,s in((-.74,'R'),(.74,'L')): node(f'RF{n}{s}',x,1.76,z)
node('ENF',-.20,.68,0,'l, 150'); node('ENR',.30,.68,0,'l, 130'); node('TRN',1.10,.52,0,'l, 60')
for s,g in(('R',-1),('L',1)):
    for k,x,y,z in(('LF',-.22,.36,.38),('LR',.22,.36,.38),('UF',-.18,.60,.46),('UR',.18,.60,.46),('ST',0,.92,.50),('RK',.17,.455,.406)): node(k+s,x,y,z*g)
    for k,x,y,z in(('BL',0,.26,.70),('BU',0,.54,.68),('AI',0,.39,.725),('AO',0,.39,.965),('SA',.17,.39,.70)): node(k+s,x,y,z*g)
    node('RT'+s,3.34,.95,.50*g); node('RI'+s,3.34,.39,.725*g); node('RO'+s,3.34,.39,.965*g); node('AU'+s,3.34,.60,.60*g)
node('DT',3.34,.62,0); node('DB',3.12,.39,0)
B={'frame':set(),'body':set(),'susp':set()}; seen=set()
def beam(a,b,g):
    k=tuple(sorted((name[a],name[b])))
    if k[0]!=k[1] and k not in seen: seen.add(k); B[g].add(k)
def mesh(ns,g):
    for i,a in enumerate(ns):
        for b in ns[i+1:]: beam(a,b,g)
for i in range(5):
    for k in range(3):
        c=[f'B{a}{j}{b}' for a in(i,i+1) for j in(0,1) for b in(k,k+1)]; mesh(c,'frame' if k==1 else 'body')
for i in range(6): beam(f'B{i}00',f'B{i}03','body')
for s,o in(('R',0),('L',3)):
    q=1 if s=='R' else 2
    for r in('RFF'+s,'RFR'+s):
        for b in(f'B11{o}',f'B21{o}',f'B11{q}',f'B21{q}'): beam(r,b,'body')
mesh(['RFFR','RFFL','RFRR','RFRL'],'body'); beam('RFFR','B112','body'); beam('RFFL','B111','body'); beam('RFRR','B212','body'); beam('RFRL','B211','body')
for e in('ENF','ENR'): 
    for b in('B001','B002','B101','B102','B011','B012','B111','B112'): beam(e,b,'frame')
beam('ENF','ENR','frame')
for b in('B101','B102','B201','B202','B111','B112','ENR'): beam('TRN',b,'frame')
for s,q,qo,f in(('R',1,2,0),('L',2,1,3)):
    M=[k+s for k in('LF','LR','UF','UR','ST','RK')]; mesh(M,'frame')
    for m in M:
        for b in(f'B00{q}',f'B01{q}',f'B10{q}',f'B11{q}',f'B00{qo}',f'B10{qo}'): beam(m,b,'frame')
    beam('ST'+s,f'B01{f}','frame'); beam('ST'+s,f'B11{f}','frame')
    mesh([k+s for k in('BL','BU','AI','AO','SA')],'susp')
    for a,b in(('LF','BL'),('LR','BL'),('UF','BU'),('UR','BU')): beam(a+s,b+s,'susp')
    for b in(f'B30{q}',f'B31{q}',f'B40{q}',f'B41{q}',f'B31{f}',f'B41{f}',f'B31{qo}',f'B41{qo}'): beam('RT'+s,b,'frame')
for a,b in(('LFR','LFL'),('LRR','LRL'),('UFR','UFL'),('URR','URL'),('STR','STL'),('RTR','RTL'),('RKR','RKL'),('LFR','LRL'),('LRR','LFL')): beam(a,b,'frame')
mesh(['RIR','RIL','ROR','ROL','DT','DB','AUR','AUL'],'susp')
node_links=[('RIR','B201'),('RIL','B202'),('DT','B301'),('DT','B302')]
for a,b in node_links: beam(a,b,'susp')
n=lambda *k:','.join(str(name[a]) for a in k)
L=['Redhorn Single Cab Pickup','','globals','1500, 0, tracks/transred' if False else f'1500, 0, {PFX}hidden','','minimass','12','',
 'guid 5d0b3c1e-7a55-4c51-9a3e-2f6f0c9a7712','fileinfo RH01UID, 146, 1','author chassis -1 You_and_Claude','author texture -1 You_and_Claude','',
 'engine','1500, 4300, 400.0, 3.42, 2.90, 0.0, 2.48, 1.48, 1.00, 0.75, -1.0','','engoption','0.35, c, 5000, 0.35, 0.6, 0.2, 350, 700, 0.15, 0.08','','brakes','3200, 6000','','cameras',n('B102','B202','B103'),'']
L+=['nodes']+[f'{i}, {x:.3f}, {y:.3f}, {z:.3f}, {o}' for i,(x,y,z,o) in enumerate(N)]+['']
P={'frame':'4000000, 1400, 110000, 1500000','body':'2200000, 700, 140000, 1600000','front':'1800000, 700, 45000, 900000','susp':'5000000, 1500, 1500000, 6000000'}
L+=['beams']
front={name[f'B0{j}{k}'] for j in(0,1) for k in range(4)}
B['front']={b for g in('frame','body') for b in B[g] if set(b)&front}; B['frame']-=B['front']; B['body']-=B['front']
for g in('frame','body','front','susp'): L+=[f'set_beam_defaults {P[g]}, 0.02']+[f'{a}, {b}, i' for a,b in sorted(B[g])]
L+=['','set_beam_defaults '+P['susp'],'shocks']
for s in 'RL': L+=[f"{n('BL'+s,'ST'+s)}, 68000, 5400, 0.26, 0.16, 1.18, i",f"{n('RI'+s,'RT'+s)}, 58000, 4800, 0.32, 0.20, 1.12, i"]
L+=['','hydros']+[f"{n('SAR','RKR')}, {H:.3f}, i" for H in(.29,)]+[f"{n('SAL','RKL')}, -0.290, i"]
L+=['','set_beam_defaults 900000, 500, 1500000, 4000000','set_node_defaults -1, 1.7, -1, -1','meshwheels2']
for a,b,arm,pr,s in(('AOR','AIR','LRR',0,'r'),('AIL','AOL','LRL',0,'l'),('ROR','RIR','B301',1,'r'),('RIL','ROL','B302',1,'l')):
    L.append(f"0.390, 0.228, 0.24, 12, {n(a,b)}, 9999, 1, {pr}, {n(arm)}, 60, 400000, 1500, {s}, {PFX}rim.mesh, {PFX}tire")
L+=['','cinecam',f"1.52, 1.42, 0.40, {n('B101','B102','B201','B202','B111','B112','B211','B212')}, 20000, 900",'']
L+=['contacters']+[str(name[k]) for k in name if k[0]=='B' and k[-1] in '03' or k[:2]=='RF']+['']
ref,nx,ny='B101','B201','B102'; r=N[name[ref]]; off=(-r[0]/(N[name[nx]][0]-r[0]),-r[2]/(N[name[ny]][2]-r[2]),-r[1])
S={'hood':'B010 B011 B012 B013 B110 B111 B112 B113','nose':'B000 B001 B002 B003 B010 B011 B012 B013','cab':'B100 B101 B102 B103 B110 B111 B112 B113 B200 B201 B202 B203 B210 B211 B212 B213 RFFR RFFL RFRR RFRL',
 'bumper_front':'B000 B001 B002 B003 B010 B013','bumper_rear':'B500 B501 B502 B503 B510 B513','bed':'B200 B201 B202 B203 B300 B301 B302 B303 B400 B401 B402 B403 B500 B501 B502 B503 B210 B213 B510 B513',
 'tailgate':'B500 B501 B502 B503 B510 B511 B512 B513','frame':'B001 B002 B101 B102 B201 B202 B301 B302 B401 B402 B501 B502 LFR LFL UFR UFL','engine':'ENF ENR TRN B011 B012 B101 B102 B111 B112 STR STL','radiator':'B001 B002 B011 B012 ENF','driveshaft':'TRN DT DB RIR RIL B201 B202','axle_rear':'RIR RIL DT DB AUR AUL'}
for s,q,f in(('R',1,0),('L',2,3)):
    S['fender_'+s]=f'B00{f} B01{f} B10{f} B11{f} B00{q} B01{q} B10{q} B11{q} ST{s}'; S['door_'+s]=f'B10{f} B11{f} B20{f} B21{f} RFF{s} RFR{s} B11{q} B21{q}'
    S['bedside_'+s]=' '.join(f'B{i}{j}{k}' for i in(2,3,4,5) for j in(0,1) for k in(f,q)); S['arm_low_'+s]=f'LF{s} LR{s} BL{s}'; S['arm_up_'+s]=f'UF{s} UR{s} BU{s}'
    S['knuckle_'+s]=f'BL{s} BU{s} AI{s} SA{s} AO{s}'; S['spring_'+s]=f'ST{s} BL{s} LF{s} LR{s}'; S['shock_rear_'+s]=f'RT{s} RI{s} DT DB'
L+=['managedmaterials','set_managedmaterials_options 1',f'{PFX}palette flexmesh_standard {PFX}palette.png - -',f'{PFX}glass flexmesh_transparent {PFX}glass.png - -',f'{PFX}tire mesh_standard {PFX}tire.png -','']
L+=['flexbodies']
assert set(S)==set(G),set(S)^set(G)
for g in G: L+=[f"{n(ref,nx,ny)}, {off[0]:.6f}, {off[1]:.6f}, {off[2]:.6f}, 0, 0, 0, {PFX}{g}.mesh",'forset '+n(*S[g].split())]
L+=['','flares']
# A flare faces along the normal of its two edges, so mirrored sides list the edges the other way round
def flare(ref,inner,up,x,y,t,swap):
    L.append(f"{n(ref,up,inner)}, {y}, {x}, {t}" if swap else f"{n(ref,inner,up)}, {x}, {y}, {t}")
for s,f,q in(('R',0,1),('L',3,2)):
    fr=dict(ref='B00'+str(f),inner='B00'+str(q),up='B01'+str(f),swap=(s=='L'))
    re=dict(ref='B50'+str(f),inner='B50'+str(q),up='B51'+str(f),swap=(s=='R'))
    flare(x=.447,y=.714,t='f',**fr); flare(x=.447,y=.49,t='r' if s=='R' else 'l',**fr)
    flare(x=.09,y=.80,t='b',**re); flare(x=.09,y=.60,t='r' if s=='R' else 'l',**re); flare(x=.09,y=.68,t='R',**re)
# collision shell: triangles drawn with an invisible material
tri=[]; quad=lambda a,b,c,d:tri.extend([(a,b,c),(a,c,d)])
for i in range(5):
    for k in(0,3): quad(f'B{i}0{k}',f'B{i+1}0{k}',f'B{i+1}1{k}',f'B{i}1{k}')
quad('B000','B003','B013','B010'); quad('B500','B503','B513','B510'); quad('B010','B013','B113','B110'); quad('RFFR','RFFL','RFRL','RFRR'); quad('B110','B113','RFFL','RFFR'); quad('B210','B213','RFRL','RFRR')
for k,s in((0,'R'),(3,'L')): quad(f'B11{k}',f'B21{k}','RFR'+s,'RFF'+s)
quad('B200','B203','B503','B500')
tn=sorted({name[a] for t in tri for a in t}); L+=['','submesh','texcoords']+[f'{i}, 0, 0' for i in tn]+['cab']+[f'{n(*t)}, c' for t in tri]+['','lockgroups','7, 9, 10, 17, 18','','end','']   # lockgroup 7: frame lift points (lift pads hook here)
open(f'{OUT}/{PFX}single_cab.truck','w').write('\n'.join(L))
open(f'{OUT}/{PFX}hidden.material','w').write(f'material {PFX}hidden\n{{\n\ttechnique\n\t{{\n\t\tpass\n\t\t{{\n\t\t\tscene_blend alpha_blend\n\t\t\tdepth_write off\n\t\t\tlighting off\n\t\t\talpha_rejection greater 254\n\t\t\ttexture_unit\n\t\t\t{{\n\t\t\t\ttexture {PFX}clear.png\n\t\t\t}}\n\t\t}}\n\t}}\n}}\n')
print('nodes',len(N),'beams',{k:len(v) for k,v in B.items()}); iso=[k for k in name if sum(name[k] in b for g in B.values() for b in g)<4]; print('weakly held nodes:',iso)
