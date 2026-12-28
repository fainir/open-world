"""Start a changed game in front of the wish.

The city game starts in the air, and from up there a castle on the meadow is a small spot. The model that
edits the game builds at one of a few places that are free in the city, and names the place in its answer.
It is not asked to move the player: it answers without thinking first, and in the first two real edits it
built on the meadow, wrote "in view at the start", and left the player in the air 800 units away.

So the server does that. While saving, `with_start` puts the named place into `startGame()` and leaves one
comment there, the mark. While sending, `looks_for_the_wish` puts the finder behind the mark: the ground
at these places is empty in the city, so whatever stands there is somebody's wish. The finder measures it
and starts the player where they see it whole and close, also when no place was named or nothing stands at
the named one. Without anything at any of them, the start stays as it is. Games without the mark are never
touched, and a saved game stays playable by itself.
"""
import re

START = """  P.set(-CH-60,getH(-CH-60,0)+100,0);
  yaw=Math.PI; pitch=-0.1;
  isFlying=true;mode='walk';
  const ff=fwd();
  V.set(ff.x*60,8,ff.z*60);
"""
# name: where one stands and which way one looks; the ground to search; where else one may stand
PLACES = {
    'meadow': ((-450, 862, 'Math.PI'), (-560, -340, 800, 1360), (-490, -410, 862, 1250)),
    'beach': ((785, -460, '0'), (762, 845, -760, -440), (775, 825, -640, -460)),
    'sea': ((860, -620, '-Math.PI/2'), (850, 1160, -760, -480), (860, 860, -690, -550)),
    'desert': ((-160, -960, 'Math.PI/2'), (-360, -130, -1070, -845), (-260, -160, -1000, -915)),
    'city': ((-418, 75, 'Math.PI/2'), (-488, -454, 58, 92), (-418, -418, 75, 75)),
}
NAMED = re.compile(r'<start>\s*(?:the\s+)?(\w+)[^<]*</start>\s*', re.IGNORECASE)
MARK = '  // Somebody built at one of the free places around the city: the start looks for it.\n'
MOVED_LATER = re.compile(r"\b[PV]\.(?:set\w*|copy|add\w*|sub\w*|lerp\w*|[xyz]\s*[-+*/]?=(?!=))|\b(?:yaw|isFlying|mode|currentVeh)\s*=(?!=)|\b(?:mount|enter(?!Full)|goTo|teleport|moveTo|spawnAt|respawn|placePlayer|warp)\w*\(")


def start_lines(place: str) -> str:
    """The lines in startGame() for a start at this place."""
    if place == 'air':
        return START
    (x, z, yaw), _, _ = PLACES[place]
    return f"  P.set({x},getH({x},{z})+1,{z});\n  yaw={yaw}; pitch=-0.1;\n  isFlying=false;mode='walk';\n  V.set(0,0,0);\n"


def known_start(code: str):
    """The place where this game starts, 'air' for the usual start, or None when somebody moved it to another place."""
    if re.search(r'\bCH=750\b', code):
        for place in ('air', *PLACES):
            _, found, later = code.partition(start_lines(place))
            if found and start_lines(place) not in later:
                return None if MOVED_LATER.search(later[:later.find('\n}')]) else place
    return None


def with_start(code: str, answer: str) -> str:
    """The changed game with the start that the answer names, and with the mark for the finder."""
    now, named = known_start(code), NAMED.search(answer)
    if now is None:
        return code
    place = named[1].lower() if named else now
    if place not in ('air', *PLACES):  # "same", or a place that is not in the list
        place = now
    old, new = start_lines(now), start_lines(place)
    if place != 'air' or now == 'air':  # up again from a place where something stands: the finder would go back there
        new += MARK
    return code.replace(old + MARK if old + MARK in code else old, new, 1)


def without_start(answer: str) -> str:
    """What a player may read of an answer."""
    return NAMED.sub('', answer)


FINDER = """  try{
    const places=__PLACES__,box=new THREE.Box3(),v=new THREE.Vector3(),m4=new THREE.Matrix4();
    const others=new Set([charG,...sharks.slice(0,8).map(s=>s.mesh)]); // the player, and the city's own sharks
    const own=isFlying?-1:places.findIndex(([[x,z]])=>P.x===x&&P.z===z);
    // Points on everything that stands there: x, height, z, and how much it counts.
    const found=places.map(()=>[]),big=places.map(()=>0);
    scene.updateMatrixWorld();
    for(const o of scene.children){
      if(others.has(o)||box.setFromObject(o).isEmpty())continue;
      const {min,max}=box,x=(min.x+max.x)/2,z=(min.z+max.z)/2;
      const i=places.findIndex(([,[x0,x1,z0,z1]])=>x>x0&&x<x1&&z>z0&&z<z1);
      if(i<0||max.x-min.x>600||max.z-min.z>600)continue;
      big[i]=Math.max(big[i],max.x-min.x,max.y-min.y,max.z-min.z);
      o.traverse(part=>{
        const all=part.geometry?.attributes?.position,n=part.isInstancedMesh?part.count:all?.count,points=[];
        if(!n)return;
        if(part.isInstancedMesh)for(let k=0;k<n;k+=Math.ceil(n/40)){part.getMatrixAt(k,m4);points.push(v.setFromMatrixPosition(m4).applyMatrix4(part.matrixWorld).clone())}
        else if(n>400)for(let k=0;k<n;k+=Math.ceil(n/60))points.push(v.fromBufferAttribute(all,k).applyMatrix4(part.matrixWorld).clone());
        else{
          if(!part.geometry.boundingBox)part.geometry.computeBoundingBox();
          const {min:a,max:b}=part.geometry.boundingBox;
          for(const i of [0,.5,1])for(const j of [0,.5,1])for(const k of [0,.5,1])points.push(new THREE.Vector3(a.x+(b.x-a.x)*i,a.y+(b.y-a.y)*j,a.z+(b.z-a.z)*k).applyMatrix4(part.matrixWorld));
        }
        const weight=Math.min(30,box.setFromPoints(points).getSize(v).length())/points.length;
        for(const p of points)if(p.y>-60&&p.y<400)found[i].push([p.x,p.y,p.z,weight]);
      });
    }
    const sum=points=>points.reduce((all,p)=>all+p[3],0);
    const i=found[own]?.length?own:found.reduce((best,points,i)=>sum(points)>sum(found[best])?i:best,0);
    if(found[i].length){
      const [[x0,z0,turn],,[xa,xb,za,zb]]=places[i],every=Math.ceil(found[i].length/600),points=found[i].filter((p,k)=>k%every===0);
      const ax=-Math.sin(turn),az=-Math.cos(turn),wide=Math.tan(cam.fov*Math.PI/360)*cam.aspect*.85;
      const least=big[i]<8?6:30,reach=Math.max(30,1.5*big[i]);
      // How much of it is in the picture from here, and how far ahead does it begin? Beyond the reach it looks small.
      const look=(x,z)=>{
        const eye=getH(x,z)+2.5;let seen=0,near=1e9,touches=false;
        for(const [px,py,pz,weight] of points){
          const ahead=(px-x)*ax+(pz-z)*az,aside=Math.abs((px-x)*az-(pz-z)*ax);
          if(aside<3&&Math.abs(ahead)<3)touches=true;
          if(ahead<2||aside>ahead*wide||py-eye>ahead*.44)continue;
          seen+=weight*Math.min(1,reach/ahead)*(aside<ahead*.12&&py<eye+ahead*.1?.3:1); // .3 behind the player's own back
          near=Math.min(near,ahead);
        }
        return {x,z,seen,near,touches};
      };
      const usual=look(x0,z0),from=[usual];
      for(let x=xa;x<=xb;x+=8)for(let z=za;z<=zb;z+=6){
        if(colBldg(x,z,2)||getH(x,z)<-.5||Math.abs(x+476)<9&&z>960&&z<995)continue; // the one tree on the meadow
        const place=look(x,z);
        if(!place.touches&&place.near>=least)from.push(place);
      }
      const most=Math.max(...from.map(p=>p.seen));
      const fits=usual.seen>=.6*most; // what the model placed by its rules stays as it is
      if(i!==own||!fits){
        const best=fits?usual:from.filter(p=>p.seen>=.92*most).sort((a,b)=>a.near-b.near||Math.abs(a.x-x0)+Math.abs(a.z-z0)-Math.abs(b.x-x0)-Math.abs(b.z-z0))[0];
        P.set(best.x,getH(best.x,best.z)+1,best.z);
        yaw=turn;pitch=-0.1;isFlying=false;mode='walk';V.set(0,0,0);
      }
    }
  }catch(e){console.warn('The start stays where it was:',e)}
""".replace('__PLACES__', '[' + ','.join(
    f"[[{x},{z},{yaw}],{list(area)},{list(stand)}]".replace(' ', '') for (x, z, yaw), area, stand in PLACES.values()) + ']')


def looks_for_the_wish(html: str) -> str:
    return html.replace(MARK, MARK + FINDER, 1) if html.count(MARK) == 1 else html
