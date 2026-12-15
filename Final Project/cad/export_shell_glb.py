"""3D model of shell v1 for a quick look in the browser: ../laser/shell_v1/preview.html (drag to rotate)."""
import base64
import os

import numpy as np
import trimesh
from manifold3d import CrossSection, Manifold
from shapely import affinity
from shapely.geometry import Polygon
from shapely.geometry.polygon import orient

import shell_v1 as s

OUT = s.OUT


def polys(g):
    return [p for p in getattr(g, "geoms", [g]) if isinstance(p, Polygon) and not p.is_empty]


def extrude(g, z0, h):
    contours = []
    for p in polys(g):
        p = orient(p, 1.0)
        contours.append(list(p.exterior.coords)[:-1])
        contours += [list(r.coords)[:-1] for r in p.interiors]
    return Manifold.extrude(CrossSection(contours), h).translate([0, 0, z0])


def mesh(man, rgba):
    m = man.to_mesh()
    tm = trimesh.Trimesh(m.vert_properties[:, :3], m.tri_verts, process=False)
    tm.visual = trimesh.visual.TextureVisuals(material=trimesh.visual.material.PBRMaterial(
        baseColorFactor=[c / 255 for c in rgba], roughnessFactor=0.8, metallicFactor=0.0))
    return tm


def build():
    T, parts = s.T, []
    for i in range(s.N):
        cut, eng = s.layer(i)
        parts.append(mesh(extrude(cut, i * T, T), (238, 234, 226, 255) if i % 2 else (228, 222, 211, 255)))
    top_z = s.N * T
    _, eng = s.layer(s.N - 1)
    marks = []
    for e in eng:
        for p in getattr(e, "geoms", [e]):
            marks.append(p if isinstance(p, Polygon) else p.buffer(0.35))
    from shapely.ops import unary_union
    parts.append(mesh(extrude(unary_union(marks), top_z, 0.08), (90, 110, 150, 255)))
    for i in range(s.TOWER_N):
        parts.append(mesh(extrude(s.tower_ring(i), top_z + i * T, T), (233, 227, 216, 255) if i % 2 else (221, 213, 200, 255)))
    x0, y0, x1, y1 = s.SCREEN
    parts.append(mesh(extrude(s.rrect(x0 + 2, y0 + 2, x1 - 2, y1 - 2, 1), top_z - 6, 1.5), (40, 60, 95, 255)))
    parts.append(mesh(extrude(s.circle(s.JOY, 9), top_z, 12), (50, 50, 50, 255)))
    parts.append(mesh(extrude(s.circle(s.GREEN, 6), top_z, 3), (63, 163, 77, 255)))
    parts.append(mesh(extrude(s.circle(s.RED, 6), top_z, 3), (214, 69, 69, 255)))
    parts.append(mesh(extrude(affinity.translate(s.servo_cap(), *s.SERVO), top_z, 2 * T), (228, 222, 211, 255)))
    for k, (name, g) in enumerate([d for d in s.key_discs() if "spare" not in d[0]]):
        parts.append(mesh(extrude(affinity.translate(g, *s.KEY), top_z + 0.5 + k * T, T), (207, 198, 182, 255)))
    # stand-in for the acrylic butterfly (laser/butterfly_acrylic_v1.svg) on the servo horn
    wing = Polygon([(0, 0), (12, 14), (27, 21), (33, 12), (20, 2), (28, -7), (21, -16), (8, -9)])
    shape = wing.union(affinity.scale(wing, -1, 1, origin=(0, 0))).union(Polygon([(-3, -30), (3, -30), (3, 0), (-3, 0)]))
    bf = extrude(shape, -1.5, 3).rotate([90, 0, 0]).rotate([0, 0, 25])
    parts.append(mesh(bf.translate([s.SERVO[0], s.SERVO[1], top_z + 2 * T + 36]), (242, 193, 78, 255)))
    scene = trimesh.Scene(parts)
    # three.js uses y up
    scene.apply_transform(trimesh.transformations.rotation_matrix(-np.pi / 2, [1, 0, 0]))
    return scene


HTML = """<!DOCTYPE html>
<html><head><meta charset="utf-8"><title>Flutter shell v1</title>
<style>html,body{margin:0;height:100%;background:#f4f1ea;font-family:-apple-system,sans-serif}
#c{width:100%;height:100%}#t{position:absolute;left:16px;top:12px;color:#444;font-size:14px}</style>
<script type="importmap">{"imports":{"three":"https://unpkg.com/three@0.160.0/build/three.module.js",
"three/addons/":"https://unpkg.com/three@0.160.0/examples/jsm/"}}</script></head>
<body><div id="t">Flutter shell v1 &middot; drag to rotate, scroll to zoom</div><canvas id="c"></canvas>
<script type="module">
import * as THREE from 'three';
import {OrbitControls} from 'three/addons/controls/OrbitControls.js';
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js';
const canvas=document.getElementById('c');
const r=new THREE.WebGLRenderer({canvas,antialias:true,preserveDrawingBuffer:true});
r.setPixelRatio(devicePixelRatio);
const scene=new THREE.Scene();scene.background=new THREE.Color(0xf4f1ea);
const cam=new THREE.PerspectiveCamera(35,1,1,5000);
scene.add(new THREE.HemisphereLight(0xffffff,0x8a8070,1.6));
const d=new THREE.DirectionalLight(0xffffff,1.6);d.position.set(-200,400,300);scene.add(d);
const ctl=new OrbitControls(cam,canvas);
new GLTFLoader().load('data:model/gltf-binary;base64,__GLB__',g=>{
  g.scene.traverse(o=>{if(o.isMesh){o.material.flatShading=true;o.material.needsUpdate=true;}});
  scene.add(g.scene);const b=new THREE.Box3().setFromObject(g.scene),c=b.getCenter(new THREE.Vector3());
  ctl.target.copy(c);cam.position.set(c.x-140,c.y+230,c.z+330);ctl.update();});
function size(){const w=innerWidth,h=innerHeight;r.setSize(w,h,false);cam.aspect=w/h;cam.updateProjectionMatrix();}
addEventListener('resize',size);size();
(function loop(){requestAnimationFrame(loop);r.render(scene,cam);})();
</script></body></html>"""


if __name__ == "__main__":
    scene = build()
    glb = scene.export(file_type="glb")
    open(os.path.join(OUT, "flutter_shell_v1.glb"), "wb").write(glb)
    open(os.path.join(OUT, "preview.html"), "w").write(HTML.replace("__GLB__", base64.b64encode(glb).decode()))
    print("wrote", os.path.join(OUT, "preview.html"), f"{len(glb) / 1e6:.1f} MB")
