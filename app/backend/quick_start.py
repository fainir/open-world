"""Send a game so that it starts sooner. The stored file never changes.

Every step looks for one exact text of the city game and is left out when that text is not there
exactly once, so a game that is built differently is sent as it is. What could change a world that
somebody made their own is done for the city alone.
"""
import hashlib
from pathlib import Path

THREE = 'https://cdn.jsdelivr.net/npm/three@0.160.0/'
FULL = THREE + 'build/three.module.js'
SMALL = THREE + 'build/three.module.min.js'
SHAPES = 'examples/jsm/utils/BufferGeometryUtils.js'
# The small file is the same library, but its classes have lost their names. This line gives them back.
LIBRARY = "import * as THREE from 'three';\n"
WITH_NAMES = LIBRARY + "for(const k in THREE)if(typeof THREE[k]==='function')Object.defineProperty(THREE[k],'name',{value:k});\n"
IMPORTS = ('<script type="importmap">\n'
           '{"imports":{"three":"' + FULL + '","three/addons/":"' + THREE + 'examples/jsm/"}}\n'
           '</script>\n')
HEAD = '<head>\n'
END = '</script>\n</body>\n</html>'
FIRST_SCRIPT_THAT_LOADS = '<script type="module"'

# clone() builds a whole new default shape first, for a sphere 561 points, and throws it away.
CLONE = 'const g=geo.clone();const m=new THREE.Matrix4();'
COPY = 'const g=Object.assign(new THREE.BufferGeometry().copy(geo),{type:geo.type,parameters:geo.parameters});const m=new THREE.Matrix4();'

# The first round of the loop drew the city while the rest of the game was still being set up. Nobody
# saw that picture, and it is the most expensive one of all: it prepares every material in view.
# The round itself stays, because it starts the clock and puts the camera where the opening begins.
# Only the city: a changed world may draw a map, a mirror or its start screen just once, in this round.
FIRST_ROUND = '  R.render(scene,cam)}\nanimate();\n'
UNDRAWN_ROUND = ('  R.render(scene,cam)}\n'
                 '{const draw=R.render;R.render=(world,view)=>{world.updateMatrixWorld();view.updateMatrixWorld()};'
                 'try{animate()}finally{R.render=draw}}\n')

# Preparing thousands of small things at once holds back the first picture. It shows what looks large
# from where the opening flight begins or ends; the rest follows within the next pictures.
LARGE_FIRST = '''{
  const at=new THREE.Vector3(),later=[];
  scene.traverse(o=>{
    const g=o.geometry;
    if(!o.isMesh||o.layers.mask!==1||!(g.attributes.position?.count<600))return;
    if(!g.boundingSphere)g.computeBoundingSphere();
    at.copy(g.boundingSphere.center).applyMatrix4(o.matrixWorld);
    later.push([g.boundingSphere.radius*o.matrixWorld.getMaxScaleOnAxis()/Math.min(at.distanceTo(cam.position),at.distanceTo(P)),o]);
  });
  later.sort((a,b)=>b[0]-a[0]).splice(0,600);
  for(const [,o] of later)o.layers.set(1);
  const next=()=>{
    for(const [,o] of later.splice(0,300))o.layers.set(0);
    if(later.length)requestAnimationFrame(next);
  };
  requestAnimationFrame(next);
}
'''


def _mark(html: str) -> str:
    return hashlib.sha256(html.encode('utf-8')).hexdigest()


# The city is known by its whole text: the file in this repository, or the older build that the live
# server still has. An approved suggestion takes the city's place at the same address and may draw
# something just once, so it is sent like any other changed world. The same goes for a build that is
# in neither place: it starts a little later, and nothing is lost.
KNOWN_CITIES = {_mark((Path(__file__).resolve().parents[2] / 'index.html').read_text(encoding='utf-8')),
                '868f570b9b829210e7c3143d064093eb724d0a527819ea15d60e03e6fb273285'}


def is_known_city(html: str) -> bool:
    return _mark(html) in KNOWN_CITIES


def with_quick_start(html: str, *, city: bool = False) -> str:
    # A browser may ignore an import map that comes after the first module it was told to load,
    # so the map goes first and the two files it names follow at once, not after the whole game.
    if html.count(IMPORTS) == 1 and html.count(HEAD) == 1 and html.count('importmap') == 1:
        head, imports = html.index(HEAD), html.index(IMPORTS)
        if head < imports < html.find(FIRST_SCRIPT_THAT_LOADS):
            # A game that names the full file somewhere else as well would load two copies of it, and one
            # that loads the library in a second place could ask for a class name before it is back.
            once = html.count('three.module') == html.count(LIBRARY) == html.count("'three'") == html.count('"three"') == 1
            core = SMALL if once else FULL
            if once:
                html = html.replace(LIBRARY, WITH_NAMES, 1)
            early = (IMPORTS.replace(FULL, core)
                     + f'<link rel="modulepreload" crossorigin href="{core}">\n'
                     + f'<link rel="modulepreload" crossorigin href="{THREE}{SHAPES}">\n')
            html = html.replace(IMPORTS, '', 1).replace(HEAD, HEAD + early, 1)
    steps = [(CLONE, COPY)]
    if city:
        steps += [(FIRST_ROUND, UNDRAWN_ROUND), (END, LARGE_FIRST + END)]
    for known, quicker in steps:
        if html.count(known) == 1:
            html = html.replace(known, quicker, 1)
    return html
