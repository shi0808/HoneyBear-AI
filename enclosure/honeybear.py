"""Honey Bear • desk companion enclosure, millimetres. Run from this directory with CadQuery 2.7."""
import cadquery as cq, math, os
from pathlib import Path
os.chdir(Path(__file__).resolve().parent)
Path("STL").mkdir(exist_ok=True)
Path("view").mkdir(exist_ok=True)
# X = right, Y = rear, Z = up. Nominal stock case horizontal: 44.2 x 37.2 x 19.
POCKET=(46.0,39.0); SCREEN=(37.4,32.0)
MID=60; SPLIT=26; LIP=2.0
def block(x,y,z,w,d,h):
    return cq.Workplane("XY").box(w,d,h).translate((x,y,z))
def slab(a,b):
    return block(0,(a+b)/2,50,160,b-a,160)
def rounded(w,h,a,b,r):
    return block(0,(a+b)/2,MID,w,b-a,h).edges("|Y").fillet(r)
def pin(x,z,a,b,r):
    return cq.Workplane('XY').newObject([cq.Solid.makeCylinder(r,b-a,(x,a,z),(0,1,0))])
def egg(x,y,z,w,d,h,angle=0):
    obj=cq.Workplane('XY').sphere(1).val().transformGeometry(cq.Matrix([[w,0,0,0],[0,d,0,0],[0,0,h,0],[0,0,0,1]]))
    return cq.Workplane('XY').newObject([obj]).rotate((0,0,0),(0,1,0),angle).translate((x,y,z))
def stl(part,name,rot=0):
    assert part.val().isValid() and len(part.solids().vals())==1,name
    part.val().exportStl('view/'+name+'.stl',tolerance=.035,angularTolerance=.095,relative=False)
    if rot: part=part.rotate((0,0,0),(1,0,0),rot)
    b=part.val().BoundingBox()
    print(name,tuple(round(a,2) for a in (b.xlen,b.ylen,b.zlen)),flush=True)
    assert b.xlen<98 and b.ylen<98 and b.zlen<57
    part=part.translate((-(b.xmin+b.xmax)/2,-(b.ymin+b.ymax)/2,-b.zmin))
    part.val().exportStl('STL/'+name+'.stl',tolerance=.035,angularTolerance=.095,relative=False)
blank=rounded(74,56,0,42,19.5).edges('not |Y').fillet(9.5)
face=blank.intersect(slab(-1,SPLIT))
lid=blank.intersect(slab(SPLIT,45))
hole=rounded(*SCREEN,-2,4,5.6)
slot=rounded(*POCKET,LIP,30,3.5)
test=rounded(51,44,0,6,6).cut(hole).cut(slot)
stl(test,'00_fit_test',90)
face=face.cut(hole).cut(slot)
# earpieces with circular recessed pads
for s in (-1,1):
    ear=egg(s*26,13,82,11.6,8.7,11.6)
    ear=ear.cut(pin(s*26,82,-3,6.4,6.55))
    face=face.union(ear)
face=face.cut(slot).cut(hole) # clear inner ear overlaps
face=face.cut(block(0,12,36,20,20,16))
# button clearance below the case, plus acoustic paths
face=face.cut(block(0,12,40,39.2,20,6))
for x in (-14,14):
    face=face.cut(pin(x,38.5,-1,5,1.25))
    face=face.cut(pin(x,80.8,-1,7,1.15))
face=face.cut(block(0,14,80.5,36,20,4))
for s in (-1,1):
    face=face.cut(pin(s*29,60,16,28,.875))
stl(face,'01_face',90)
# open rear cavity and four stops. Use soft adhesive foam on their tips.
lid=lid.cut(rounded(50,41,24,38.5,9))
for s in (-1,1):
    for k in (-1,1): lid=lid.union(pin(s*15,MID+k*12,22.5,40,3.1))
    lid=lid.cut(pin(s*29,60,24,45,1.25)).cut(pin(s*29,60,34,45,2.7))
for i in range(9):
    r=5.5 if i else 0; a=i*math.pi/4
    lid=lid.cut(pin(r*math.cos(a),58+r*math.sin(a),37,45,1.48))
stl(lid,'02_back',-90)
# single solid seated base
base=egg(0,14.2,13.2,24,21,25)
for s in (-1,1):
    base=base.union(egg(s*15.5,-2.4,8.3,9.9,10.7,11.4,s*16))
    base=base.union(egg(s*13.8,-2.9,23.1,10.2,7.1,6.4,-s*23))
    base=base.union(egg(s*15.5,-11.1,8.6,6.25,2.75,6.8,s*16))
# raised heart
heart=cq.Workplane('XZ',origin=(0,-9,0)).moveTo(0,27).threePointArc((5.2,27),(5.1,22.9)).lineTo(0,18.3).lineTo(-5.1,22.9).threePointArc((-5.2,27),(0,27)).close().extrude(-9)
heart=heart.edges('<Y').fillet(.72)
base=base.union(heart).intersect(block(0,0,16,100,120,32))
base=base.cut(block(0,12,16,18,16,40)).cut(block(0,29,4.25,10,36,10.5))
stl(base,'03_body')
for name,a in [('face',face),('back',lid),('body',base)]:
    a.val().exportStep(name+'.step')
# Remove zero-area facets occasionally created by OCC at poles, and place the mesh on Z=0.
import numpy as np, struct
for file in Path("STL").glob("*.stl"):
    data=np.fromfile(file, dtype=np.dtype("3f4,(3,3)f4,u2"),offset=84)
    v=data['f1'].astype(float)
    data=data[np.linalg.norm(np.cross(v[:,1]-v[:,0],v[:,2]-v[:,0]),axis=1)>1e-10]
    data['f1'][:,:,2]-=data['f1'][:,:,2].min()
    file.write_bytes(b'Honey Bear'.ljust(80)+struct.pack('<I',len(data))+data.tobytes())
