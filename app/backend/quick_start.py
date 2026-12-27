"""Send a game so that it starts sooner. The stored file never changes.

Every step looks for one exact text of the city game and is left out when that text is not there
exactly once, so a game that is built differently is sent as it is. What could change a world that
somebody made their own is done for the city alone.
"""
import re

THREE = 'https://cdn.jsdelivr.net/npm/three@0.160.0/'
FULL = THREE + 'build/three.module.js'
SMALL = THREE + 'build/three.module.min.js'
SHAPES = 'examples/jsm/utils/BufferGeometryUtils.js'
# In the small file the classes have lost their names, so a game that asks for them needs the full one.
CLASS_NAMES = re.compile(r'\bconstructor\b(?!\s*\()|\bTHREE\.\w+\.name\b')
IMPORTS = ('<script type="importmap">\n'
           '{"imports":{"three":"' + FULL + '","three/addons/":"' + THREE + 'examples/jsm/"}}\n'
           '</script>\n')
HEAD = '<head>\n'
FIRST_SCRIPT_THAT_LOADS = '<script type="module"'

# clone() builds a whole new default shape first, for a sphere 561 points, and throws it away.
CLONE = 'const g=geo.clone();const m=new THREE.Matrix4();'
COPY = 'const g=new THREE.BufferGeometry().copy(geo);const m=new THREE.Matrix4();'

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


def with_quick_start(html: str, *, city: bool = False) -> str:
    # A browser may ignore an import map that comes after the first module it was told to load,
    # so the map goes first and the two files it names follow at once, not after the whole game.
    if html.count(IMPORTS) == 1 and html.count(HEAD) == 1 and html.count('importmap') == 1:
        head, imports = html.index(HEAD), html.index(IMPORTS)
        if head < imports < html.find(FIRST_SCRIPT_THAT_LOADS):
            # A game that names the full file somewhere else as well would load two copies of it.
            core = SMALL if html.count('three.module') == 1 and not CLASS_NAMES.search(html) else FULL
            early = (IMPORTS.replace(FULL, core)
                     + f'<link rel="modulepreload" crossorigin href="{core}">\n'
                     + f'<link rel="modulepreload" crossorigin href="{THREE}{SHAPES}">\n')
            html = html.replace(IMPORTS, '', 1).replace(HEAD, HEAD + early, 1)
    for known, quicker in ((CLONE, COPY), *([(FIRST_ROUND, UNDRAWN_ROUND)] if city else [])):
        if html.count(known) == 1:
            html = html.replace(known, quicker, 1)
    return html
