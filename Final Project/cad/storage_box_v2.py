"""Two mutually exclusive layouts. Units mm. Python 3 + Pillow on macOS.
Run with --thickness 3.0. Each thickness has a separate directory.
Rectangular butt joints; all matching edges share the same cutting allowance."""
from pathlib import Path
from xml.etree import ElementTree as ET
from itertools import combinations
import argparse, zipfile, math
from PIL import Image, ImageDraw, ImageFont
parser=argparse.ArgumentParser()
parser.add_argument('--thickness',type=float,default=3.0)
T=parser.parse_args().thickness
if not 2.6 <= T <= 3.4: raise ValueError("Recheck stock and layout for this thickness")
base=Path(__file__).resolve().parents[1]/'laser'
out=base/('storage_box_v2' if T==3 else f'storage_box_v2_{T:g}mm')
out.mkdir(exist_ok=True)
areas={'A':(315,180),'B':(160,160),'C':(120,100)}
names={'front':'前板','back':'后板','base':'底板','left':'左板','right':'右板','lid':'盖板','pad':'限位片','test':'试切'}
def fmt(x): return f'{x:.3f}'.rstrip('0').rstrip('.')
def dims(*vs): return ' × '.join(fmt(x) for x in vs)
trial=('test',45,82,30,14)
def write(folder,fn,a,ps):
    w,h=areas[a]
    folder.mkdir(exist_ok=True)
    root=ET.Element('svg',xmlns="http://www.w3.org/2000/svg",width=f"{w}mm",height=f"{h}mm",viewBox=f"0 0 {w} {h}")
    for n,x,y,b,d in ps:
        assert min(x,y,w-x-b,h-y-d)>=3.49 and min(b,d)>0
        ET.SubElement(root,"path",d=f"M {fmt(x)} {fmt(y)} h {fmt(b)} v {fmt(d)} h -{fmt(b)} Z",fill="none",stroke="#FF0000",**{"stroke-width":"0.05"})
    file=folder/(fn+'.svg')
    ET.ElementTree(root).write(file,encoding="utf-8",xml_declaration=True)
    parsed=ET.parse(file).getroot()
    assert len(parsed)==len(ps)
    for node,(_,x,y,b,d) in zip(parsed,ps):
        vals=node.get('d').split()
        assert vals[-1]=='Z' and node.get('fill')=='none' and node.get('stroke')=='#FF0000'
        assert all(abs(float(vals[i])-q)<0.0001 for i,q in zip([1,2,4,6,8],[x,y,b,d,-b]))
    print(file.name, len(ps), 'paths, bounds',dims(max(p[1]+p[3] for p in ps)-min(p[1] for p in ps),max(p[2]+p[4] for p in ps)-min(p[2] for p in ps)))
write(out,'00_C_test_30x14','C',[trial])
def make(lid):
    L,W,H=(150,112,74) if lid else (152,152,84)
    D=W-2*T
    folder=out/('02_lid' if lid else '01_open')
    if lid:
        groups={'A':[('base',5,15,112,150),('lid',120,12,112,156),('left',235,(180-D)/2,74,D)]+[('pad',238+i*18,11,14,14) for i in range(4)],
                'B':[('front',5,4,150,74),('back',5,82,150,74)],
                'C':[('right',(120-D)/2,4,D,74)]}
    else:
        groups={'A':[('front',6,4,152,84),('back',6,92,152,84),('left',162,4,D,84),('right',162,92,D,84)],
                'B':[('base',4,4,152,152)]}
    expected={'base':(L,W),'left':(D,H),'right':(D,H),'front':(L,H),'back':(L,H),'lid':(L+6,W),'pad':(14,14)}
    for a,ps in groups.items():
        for n,x,y,w,h in ps: assert sorted((w,h))==sorted(expected[n])
        for p,q in combinations(ps+([trial] if a=='C' else []),2):
            _,x,y,w,h=p
            _,u,v,b,d=q
            assert max(u-x-w,x-u-b,v-y-h,y-v-d)>=2.99
        write(folder,('LID_' if lid else 'OPEN_')+a+'_'+str(areas[a][0])+'x'+str(areas[a][1]),a,ps)
    solids=[(0,0,0,L,W,T),(0,0,T,L,T,H),(0,W-T,T,L,T,H),(0,T,T,T,D,H),(L-T,T,T,T,D,H)]
    assert abs(sum(w*d*h for x,y,z,w,d,h in solids)-(L*W*(H+T)-(L-2*T)*D*H))<1e-6
    if lid:
        solids.append((-3,0,T+H,L+6,W,T))
        for x in (T+1,L-T-15):
            for y in (T+1,W-T-15): solids.append((x,y,H,14,14,T))
    for p,q in combinations(solids,2):
        assert any(p[i]+p[3+i]<=q[i]+1e-6 or q[i]+q[3+i]<=p[i]+1e-6 for i in range(3))
    v=(L-2*T)*D*H/1e6
    print(folder.name,'nominal L',v)
    return groups,L,W,H,D,v
op=make(False)
cl=make(True)
# Dimensioned overview. This image is never part of an SVG job.
S=3
im=Image.new('RGB',(1540*S,1090*S),'#f5f6f4')
draw=ImageDraw.Draw(im)
ink='#18353a'; muted='#496369'; teal='#12675e'; plum='#744454'
def pt(p): return tuple(round(n*S) for n in p)
def box(x,y,w,h,c,o=None,r=0):
    draw.rounded_rectangle(pt((x,y,x+w,y+h)),radius=int(S*r),fill=c,outline=o,width=S)
def txt(x,y,s,z=21,c=ink,an='lm',bold=False):
    font='/System/Library/Fonts/'+('STHeiti Medium.ttc' if bold else 'Hiragino Sans GB.ttc')
    draw.text(pt((x,y)),s,font=ImageFont.truetype(font,round(S*z)),fill=c,anchor=an)
def poly(coords,c,o):
    draw.polygon([pt(p) for p in coords],c)
    draw.line([pt(p) for p in coords+[coords[0]]],o,width=round(1.25*S),joint='curve')
txt(49,61,'珠光亚克力  /  收纳盒切割方案',38,ink,bold=True)
txt(1486,63,f'板厚 {fmt(T)} mm    ·    两个版本选一个    ·    示意图请勿送切',21,muted,'rm')
palette={'base':'#e5ecec','front':'#b9e0d6','back':'#b9e0d6','left':'#f4d6b6','right':'#f4d6b6','lid':'#edc9d5','pad':'#dd9eae','test':'#efbd74'}
for i,(groups,L,W,H,D,v) in enumerate([op,cl]):
    x=42+i*741
    color=[teal,plum][i]
    box(x,111,715,890,'white','#d8e2df',24)
    txt(x+31,161,['01   敞口盒','02   可取下的盖子'][i],31,color,bold=True)
    txt(x+685,161,f'{v:.2f} L',34,color,'rm',True)
    txt(x+32,208,'内尺寸   '+dims(L-2*T,D,H)+' mm',22,muted)
    ox=x+314; oy=[421,475][i]
    k=1.77
    def iso(u,v,z): return ox+k*(u*.97-v*.66),oy+k*(u*.32+v*.45-z*.9)
    def face(points,c):poly([iso(*p) for p in points],c,'#4f6468')
    def slab(a,b,z,l,w,h,cs):
        p=[(a,b,z),(a+l,b,z),(a+l,b+w,z),(a,b+w,z)]
        q=[(a,b,z+h) for a,b,z in p]
        face([p[3],p[2],q[2],q[3]],cs[0]);face([p[1],p[2],q[2],q[1]],cs[1]);face(q,cs[2])
    slab(0,0,0,L,W,T,('#c2cece','#adbec1','#edf2f2'))
    slab(0,0,T,L,T,H,('#94c9c0','#7ab1ab','#e9fcf7'))
    slab(0,T,T,T,D,H,('#e6b785','#e7c49f','#fff2db'))
    slab(L-T,T,T,T,D,H,('#edcba7','#f4d6b6','#fff2db'))
    slab(0,W-T,T,L,T,H,('#b9e0d6','#99cabb','#e9fcf7'))
    if i:
        for a,b in [(3,3),(L-3,W-3)]:
            for j in range(1,46,6):
                draw.line([pt(iso(a,b,T+H+h)) for h in (j,j+3)],fill=plum,width=S)
        slab(-3,0,T+H+47,L+6,W,T,('#cf8e9f','#b57a91','#f3d9e1'))
    txt(x+357,671,('四面立在底板上，左右板夹在前后板之间' if not i else '盖板左右各伸出 3 mm，底面粘四个限位片'),19,muted,'mm')
    box(x+28,703,659,1,'#e0e7e5')
    scale=1.012
    for a,start in zip('ABC',[28,370,555]):
        left=x+start; top=772
        aw,ah=areas[a]
        txt(left,745,f'{a}  {aw}×{ah}',17,ink,bold=True)
        box(left,top,aw*scale,ah*scale,'#f7f7f2','#96aaad')
        for n,px,py,b,d in groups.get(a,[])+([trial] if a=='C' else []):
            box(left+px*scale,top+py*scale,b*scale,d*scale,palette[n],'#6c797c')
            if n not in ('pad','test'):txt(left+(px+b/2)*scale,top+(py+d/2)*scale,names[n],17,ink,'mm')
        if a=='C':
            if not i:txt(left+60,top+41,'余料保留',16,muted,'mm')
            txt(left+60,top+125,'橙色为试切片',15,muted,'mm')
    if i:txt(x+28,976,'A 区上方四个小方块为限位片',16,plum)
txt(49,1045,'单位 mm    /    分区示意不代表它们在整板上的相对位置。核对旧孔、旧切痕与边缘，保持 1:1。',20,muted)
im.resize((1848,1308),Image.Resampling.LANCZOS).save(out/'overview.png')
readme=f"""# 珠光亚克力收纳盒 · 两种方案只切一种

按同一张板上三个不重叠的净空区设计。A 315 × 180，B 160 × 160，C 120 × 100，单位 mm。图中区域位置互相独立，必须在实物上分别定位。
按板厚 {fmt(T)} mm 设计。实测若不同，请先用 python3 cad/storage_box_v2.py --thickness 实测毫米数 重新出图。脚本需要 macOS 字体与 Pillow。
五块直边板围合，需要适合该板材的粘接方式。所有尺寸为名义尺寸，未做切缝补偿。各拼接边采用同样的切割方式，实际尺寸会受切缝和板厚公差影响。

## 先试切

- 材质及保护层须经现场确认可激光加工。之前没有切透，先让工作人员核对 PMMA 类型、实测板厚、对焦、排烟与该机已验证的切割预设。全程看护。不要直接重复上一刀。
- 先单独导入 00_C_test_30x14.svg。C 画布 120 × 100，只有一条 30 × 14 红色矩形，左上角坐标 (45,82)。带盖版请留出上方 106 × 74 左右的侧板区域，右板上缘距 C 上边 4 mm，下缘坐标 78 mm。已经试切过的位置不再使用。可另选一块同材质余料试切。
- 确认试片完整脱落、边缘可用再切。只导入一个版本的 SVG，每个文件只切一份。红色对应 Cut，无雕刻，不添加外框。核对导入为 1:1，切勿把零件拉伸到画布大小。如软件裁去空白，请按实际轮廓重定位。
- A 和 B 余量小，先确认所有红线落在完整板材上。最小图形间距 3 mm，最小区域边距 4 mm。若现场要求更大余量，暂停并重排。

## 01_open 敞口版

A 两块 152 × 84 前后板、两块 {fmt(op[4])} × 84 左右板。B 底板 152 × 152。C 仅试切。
外尺寸 {dims(152,152,84+T)}，内尺寸 {dims(152-2*T,op[4],84)}，约 {op[5]:.2f} L。

## 02_lid 可取下的平盖

A 底板 150 × 112、盖板 156 × 112、左板 {fmt(cl[4])} × 74、四个 14 × 14 限位片。B 两块 150 × 74 前后板。C 右板 {fmt(cl[4])} × 74。
盒身外尺寸 {dims(150,112,74+T)}。含盖外廓 {dims(156,112,74+2*T)}。内尺寸 {dims(150-2*T,cl[4],74)}，约 {cl[5]:.2f} L，未扣小限位片占用空间。
盖板长边平行前板，左右各突出 3，前后对齐。盖底四角各粘一片，左右距最近短边 {fmt(T+4)}，前后距最近长边 {fmt(T+1)}。此为距片外缘的距离，按实物试放让片与内壁间留约 1 mm 间隙。限位片只粘在盖子上。

## 组装

先干拼。底板放平，四面全部竖在底板上，前后板占满全长，两块短侧板放在它们之间。用直角尺和低黏纸胶带临时固定，确认方正、边缘齐平。按实验室指导选择适用于该材质及激光切边的粘接方法，先用试片验证相容性，依产品要求处理边缘并固化。带盖版等盒身定型后再定位限位片。盖子不与盒身固定。
"""
(out/'README.md').write_text(readme,encoding='utf-8')
with zipfile.ZipFile(base/(out.name+'.zip'),'w',zipfile.ZIP_DEFLATED) as z:
    for f in sorted(out.rglob('*')):
        if f.is_file() and f.suffix in ('.md','.svg','.png'): z.write(f,f.relative_to(base))
    z.write(Path(__file__), 'cad/storage_box_v2.py')
with zipfile.ZipFile(base/(out.name+'.zip')) as z: assert not z.testzip()

