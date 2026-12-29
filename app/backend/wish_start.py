"""Start a changed game in front of the wish.

The city game starts in the air, and from up there a castle on the meadow is a small spot. The model that
edits the game builds at one of a few places that are free in the city, and names the place in its answer.
It is not asked to move the player: it answers without thinking first, and in the first two real edits it
built on the meadow, wrote "in view at the start", and left the player in the air 800 units away.

So the server does that. While saving, `with_start` puts the named place into `startGame()` and leaves one
comment there, the mark. While sending, `looks_for_the_wish` puts the finder behind the mark: the ground
at these places is empty in the city, so whatever stands there is somebody's wish. The finder measures it
and starts the player where they see it whole and close, also when no place was named or nothing stands at
the named one. Without anything at any of them, the start stays as it is.

A later change may choose another place ("let me start at the beach", a tower in the city after a castle on
the meadow). Then the other mark stands there, and the finder looks at that place alone, or an older wish
would pull the player back. It also stands there when an answer says "air": what was built for the view from
above is not looked for on the ground. A start that somebody wrote in another way loses the mark. Games
without a mark are never touched, and a saved game stays playable by itself.
"""
import re

START = """  P.set(-CH-60,getH(-CH-60,0)+100,0);
  yaw=Math.PI; pitch=-0.1;
  isFlying=true;mode='walk';
  const ff=fwd();
  V.set(ff.x*60,8,ff.z*60);
"""
# name: where one stands and which way one looks; the ground to search; where else one may stand. The model does not
# always keep to the strip that its rules name (its first castle for a visitor stood 100 units beside the one on the
# meadow), so both reach as far as the ground is free. A ship far down the coast is seen from the sand.
PLACES = {
    'meadow': ((-450, 862, 'Math.PI'), (-700, -255, 780, 1500), (-640, -270, 774, 1250)),
    'beach': ((785, -460, '0'), (760, 845, -760, -290), (775, 825, -720, -300)),
    'sea': ((860, -620, '-Math.PI/2'), (850, 1250, -760, -210), (775, 860, -692, -244)),
    'desert': ((-160, -960, 'Math.PI/2'), (-740, 740, -1300, -770), (-690, 850, -1240, -800)),
    'city': ((-418, 75, 'Math.PI/2'), (-488, -454, 58, 92), (-418, -418, 75, 75)),
}
# The city's own trees, palms and cactuses there, x and z: nobody starts close behind one.
TREES = {
    'meadow': [(-646, 952), (-625, 889), (-623, 926), (-615, 838), (-605, 818), (-601, 1000), (-584, 815), (-578, 1057), (-533, 1065), (-521, 922), (-514, 801),
               (-478, 988), (-474, 771), (-433, 776), (-394, 911)],
    'beach': [(771, -289), (783, -451), (787, -302), (794, -282), (797, -386)],
    'desert': [(-698, -857), (-682, -1031), (-664, -892), (-585, -887), (-552, -1044), (-543, -790), (-539, -878), (-528, -941), (-503, -1032), (-479, -1063), (-468, -1020),
               (-459, -811), (-436, -1059), (-429, -781), (-399, -1070), (-382, -829), (-289, -825), (-286, -854), (-230, -917), (-197, -813), (-184, -932), (-152, -867),
               (-98, -1042), (-56, -1067), (-47, -797), (-41, -963), (-35, -1048), (-24, -805), (12, -982), (24, -844), (78, -955), (138, -781), (218, -975),
               (220, -845), (246, -844), (260, -955), (264, -775), (304, -778), (332, -1031), (340, -1025), (381, -899), (405, -796), (446, -823), (474, -1021),
               (499, -912), (528, -974), (533, -958), (553, -977), (703, -948), (708, -925)],
}
NAMED = re.compile(r'<start>\W{0,4}(?:the\s+)?([a-z]{1,20})\b', re.IGNORECASE)
# The line that names it, also when the model forgets to close it, puts it among the code or writes it twice.
TAG = re.compile(r'^[ \t]*<start>[^<\n]{0,300}(?:</start>)?[ \t]*(?:\n|\Z)|<start>[^<\n]{0,300}</start>|</?(?-i:start)(?:\s+\w+=[^>\n]{0,40})?\s*/?>', re.IGNORECASE | re.MULTILINE)
MARK = '  // Somebody built at one of the free places around the city: the start looks for it.\n'
CHOSEN = '  // This place was chosen when something stood elsewhere already: the start looks only here.\n'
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


def named_place(answer: str):
    """The place that an answer names, or None when it names none of the list: "same", a start of its own, nothing."""
    said = NAMED.search(answer)
    place = said[1].lower() if said else None
    return place if place in ('air', *PLACES) else None


def with_start(code: str, answer: str) -> str:
    """The changed game with the start that the answer names, and with the mark for the finder."""
    now, mark = known_start(code), CHOSEN if CHOSEN in code else MARK if MARK in code else ''
    code = code.replace(CHOSEN, '').replace(MARK, '')
    if now is None:
        return code
    named = named_place(answer)
    place = named or now
    if named == 'air' or place != now and (mark or now != 'air'):  # what is said to stand in the air's view is not looked for elsewhere
        mark = CHOSEN
    elif now == 'air' and not NAMED.search(answer):  # it forgot the line: up here nothing would look for the wish
        mark = MARK
    return code.replace(start_lines(now), start_lines(place) + (mark or MARK), 1)


def without_start(answer: str) -> str:
    """The answer without the line that names the place: for the blocks of code, and for what a player reads."""
    return TAG.sub('', answer)


FINDER = """  try{
    const places=__PLACES__,trees=__TREES__,only=__ONLY__,box=new THREE.Box3(),v=new THREE.Vector3(),m4=new THREE.Matrix4();
    const crates=(typeof targets==='undefined'?[]:targets).map(t=>t?.mesh).filter(m=>m?.position&&Math.abs(m.position.x)<=650&&Math.abs(m.position.z)<=650);
    const others=new Set([charG,...sharks.slice(0,8).map(s=>s.mesh),...crates]); // the player, the city's own sharks, and the crates it puts down in its streets at random
    const own=isFlying?-1:places.findIndex(([[x,z]])=>P.x===x&&P.z===z);
    // The things that stand at each place. What is less than 10 units apart is one thing, or an old castle of
    // forty parts would count more than the new dragon. Points on it: x, height, z, and how much each counts.
    const found=places.map(()=>[]);
    scene.updateMatrixWorld();
    for(const o of scene.children){
      if(others.has(o)||box.setFromObject(o).isEmpty())continue;
      const {min,max}=box,x=(min.x+max.x)/2,z=(min.z+max.z)/2;
      const i=places.findIndex(([,[x0,x1,z0,z1]])=>x>x0&&x<x1&&z>z0&&z<z1);
      if(i<0||max.x-min.x>600||max.z-min.z>600)continue;
      const whole=box.clone(),walls=[box.clone()];let points=[];
      o.traverse(part=>{
        const all=part.geometry?.attributes?.position,n=part.isInstancedMesh?part.count:all?.count,some=[];
        if(!n)return;
        if(part.isInstancedMesh)for(let k=0;k<n;k+=Math.ceil(n/40)){part.getMatrixAt(k,m4);some.push(v.setFromMatrixPosition(m4).applyMatrix4(part.matrixWorld).clone())}
        else if(n>400)for(let k=0;k<n;k+=Math.ceil(n/60))some.push(v.fromBufferAttribute(all,k).applyMatrix4(part.matrixWorld).clone());
        else{
          if(!part.geometry.boundingBox)part.geometry.computeBoundingBox();
          const {min:a,max:b}=part.geometry.boundingBox;
          const along=(from,to)=>{const n=Math.min(24,Math.max(2,Math.ceil((to-from)/12)));return Array.from({length:n+1},(_,k)=>from+(to-from)*k/n)}; // a long wall needs more than its edges and its middle
          for(const px of along(a.x,b.x))for(const py of along(a.y,b.y))for(const pz of along(a.z,b.z))some.push(new THREE.Vector3(px,py,pz).applyMatrix4(part.matrixWorld));
        }
        const counts=Math.min(30,box.setFromPoints(some).getSize(v).length())/some.length;
        for(const p of some)if(p.y>-60&&p.y<400)points.push([p.x,p.y,p.z,counts]);
      });
      if(!points.length)continue;
      found[i]=found[i].filter(other=>{
        if(!box.copy(whole).expandByScalar(10).intersectsBox(other.whole))return true;
        whole.union(other.whole);for(const wall of other.walls)walls.push(wall);
        if(other.points.length>points.length)[points,other.points]=[other.points,points];
        for(const p of other.points)points.push(p);
        return false;
      });
      found[i].push({whole,walls,points});
    }
    for(const things of found){
      const kinds=[];
      for(const thing of things){
        let size=0,looks=0,high=0; // of its largest part: a crowd is as small as its people. A field is long, but from afar only a line
        for(const wall of thing.walls){const {x,y,z}=wall.getSize(v),long=Math.max(x,z);size=Math.max(size,long,y);looks=Math.max(looks,y,Math.min(long,6*y));high=Math.max(high,y)}
        thing.counts=Math.min(30,Math.max(15,size));thing.reach=size<8?15:Math.max(30,1.5*looks);thing.least=high<8?6:30;thing.flat=high<8&&size>6*high;thing.small=thing.counts<20;
        const {x,y,z}=thing.whole.getSize(v),like=(a,b)=>Math.abs(Math.log2((a+1)/(b+1)))<.6;
        thing.kind=kinds.find(kind=>like(kind.long,Math.max(x,z))&&like(kind.high,y));
        if(!thing.kind)kinds.push(thing.kind={long:Math.max(x,z),high:y,many:0});
        thing.kind.many++;
      }
      for(const thing of things){
        thing.counts/=thing.kind.many; // the trees around a castle count together like one of them, or they would pull the player away from it
        const every=Math.ceil(thing.points.length*things.length/300);thing.points=thing.points.filter((p,k)=>k%every===0); // an equal share for the old castle and the new dragon
        const all=thing.points.reduce((n,p)=>n+p[3],0)||1;for(const p of thing.points)p[3]*=thing.counts/all;
      }
    }
    const much=things=>things.reduce((n,thing)=>n+thing.counts,0);
    const i=only||found[own]?.length?own:found.reduce((best,things,i)=>much(things)>much(found[best])?i:best,0);
    const all=found.flat(),hang=all.filter(({whole:{min,max}})=>min.y>getH((min.x+max.x)/2,(min.z+max.z)/2)+30);
    box.makeEmpty();for(const {whole} of hang)box.union(whole);
    const sky=own<0&&much(hang)>much(all)/2&&Math.max(box.getSize(v).x,v.z)>500; // balloons over the whole land: one sees them best from the air
    if(found[i]?.length&&!sky){
      const [[x0,z0,turn],,[xa,xb,za,zb]]=places[i];
      const ax=-Math.sin(turn),az=-Math.cos(turn),wide=Math.tan(cam.fov*Math.PI/360)*cam.aspect*.85,level=found[i].every(thing=>thing.flat); // level: only a field, a pool, a track
      box.makeEmpty();for(const {whole} of found[i])box.union(whole);
      const mx=(box.min.x+box.max.x)/2,mz=(box.min.z+box.max.z)/2,half=Math.hypot(box.max.x-box.min.x,box.max.z-box.min.z)/2;
      // An old castle on the sand can stand before the new ship on the sea: nobody starts in it or behind it.
      const others=found.flatMap((things,k)=>k===i?[]:things).filter(({whole:{min,max}})=>max.x>Math.min(xa,box.min.x)&&min.x<Math.max(xb,box.max.x)&&max.z>Math.min(za,box.min.z)&&min.z<Math.max(zb,box.max.z));
      const ray=new THREE.Ray(),within=(walls,x,z,eye,level)=>walls.some(({min,max})=>x>min.x-2&&x<max.x+2&&z>min.z-2&&z<max.z+2&&(level||min.y<eye&&max.y>eye));
      const hidden=(x,y,z,px,py,pz)=>{ray.origin.set(x,y,z);ray.direction.set(px-x,py-y,pz-z);const far=ray.direction.lengthSq();return others.some(({whole})=>ray.intersectBox(whole,v)&&v.distanceToSquared(ray.origin)<far)};
      // How much of the things is in the picture from here, and how far ahead do they begin? Beyond its reach a thing looks small.
      const look=(x,z)=>{
        const eye=getH(x,z)+2.5,free=!colBldg(x,z,2),edge=[9,-9,9,-9];let seen=0,cut=0,turn=0,near=1e9,room=free&&!others.some(({walls})=>within(walls,x,z,eye));const shown=[];
        for(const {points,walls,reach,least,counts:all} of found[i]){
          let begins=1e9,here=0,clear=0,off=0;
          for(const [px,py,pz,counts] of points){
            const ahead=(px-x)*ax+(pz-z)*az,side=(px-x)*az-(pz-z)*ax,aside=Math.abs(side);
            if(aside<3&&Math.abs(ahead)<3)room=false;
            if(ahead<2||aside>ahead*wide||others.length&&hidden(x,eye,z,px,py,pz))continue;
            const up=(py-eye)/ahead;
            if(up>.44){cut+=counts;continue}
            edge[0]=Math.min(edge[0],side/ahead);edge[1]=Math.max(edge[1],side/ahead);edge[2]=Math.min(edge[2],Math.max(up,-.7));edge[3]=Math.max(edge[3],up);
            const much=counts*Math.min(1,reach/ahead)*(aside<ahead*.12&&py<eye+ahead*.1?.3:1); // .3 behind the player's own back
            seen+=much;turn+=much*side/ahead/wide;here+=counts/all;clear+=much/all;off+=counts*side/ahead/wide/all;
            begins=Math.min(begins,ahead);
          }
          if(begins<least||within(walls,x,z,eye,level))room=false;
          near=Math.min(near,begins);shown.push({here,well:clear>.5&&Math.abs(off)<.6*here}); // here: which share of it is in the picture
        }
        const tall=edge[3]-edge[2],fills=seen>2*cut&&(edge[1]-edge[0])*tall>.42*wide; // a sixth of the picture or more, and its top is not cut off
        const aside=seen?Math.abs(turn/seen):1; // 0 in the middle of the picture, 1 at its edge
        if(level)seen*=Math.min(1,tall/.2); // it is seen from close by only, and not from its middle
        return {x,z,seen,near,free,room,fills,aside,shown};
      };
      const usual=look(x0,z0),from=[];
      const ask=(x,z)=>{
        if((x>800||getH(x,z)<-.5)&&(x0<800||x<x0-20||Math.abs(z-z0)>16)||x>-365&&x<-255&&z>1075||trees.some(([tx,tz])=>{ // in the water (one only wades there), on the ramps beside the meadow, close behind a tree
          const ahead=(tx-x)*ax+(tz-z)*az;
          return ahead>-6&&ahead<29&&Math.abs((tx-x)*az-(tz-z)*ax)<9;
        }))return;
        const place=look(x,z);
        if(place.room)from.push(place);
      };
      const far=(xb-xa)*(zb-za)<5e4?500:250; // on the shore there are few places to stand, and one sees far over the water
      const enough=found[i].length>7&&half>300&&usual.free&&usual.seen>=.5*much(found[i])/found[i].length,spots=[]; // cactuses over the whole desert: some are in the picture anyway, and one stays where the answer put the player
      if(!enough)for(let x=xa;x<=xb;x+=10)for(let z=za;z<=zb;z+=8){ // nowhere else would they be in the picture
        const ahead=(mx-x)*ax+(mz-z)*az;
        if(ahead>-half&&ahead<half+far&&Math.abs((mx-x)*az-(mz-z)*ax)<half+far*.4)spots.push([x,z]);
      }
      const skip=Math.ceil(spots.length/2500);spots.forEach(([x,z],k)=>k%skip||ask(x,z)); // the click has to stay quick on a phone
      if(x0>800)for(const back of [0,10,20])for(const aside of [0,4,8,12,16]){ask(x0-back,z0-aside);ask(x0-back,z0+aside)} // a small boat hides behind the player's own back, a sail is too close: some steps aside or back, in the water too
      if(usual.free)from.push(usual);
      if(!usual.free||!from.some(p=>p.seen))for(let back=8;back<70;back+=6)ask(x0-ax*back,z0-az*back); // built right on the start, or close beside it
      const most=Math.max(0,...from.map(p=>p.seen));
      // What the model placed by its rules, ahead and not off to the side, stays as it is: also when more trees than those in the picture stand
      // around it, but not when something larger, or something that stands there once, is out of the picture.
      const large=({kind:{long,high}})=>(long+1)*(high+1),extra=(thing,wish)=>thing.kind.many>1&&large(thing)<1.5*large(wish);
      const stays=found[i].some((wish,k)=>usual.shown[k].well&&found[i].every((thing,n)=>usual.shown[n].here>.5||extra(thing,wish)));
      const fits=enough||usual.free&&(stays||usual.aside<.5&&(usual.seen>=.75*most||found[i].length===1&&usual.fills));
      if(most>0&&(i!==own||!fits)){ // most is 0 for what can only be seen from the air
        const beside=found[i].every(thing=>thing.small)?.3:0; // where in the picture: the middle, but nothing as small as a house, or the player hides it
        const side=p=>Math.round(5*Math.abs(p.aside-beside));
        const close=p=>Math.round(3*Math.log2(p.near)); // only a quarter closer counts
        const best=fits?usual:from.filter(p=>p.seen>=.95*most).sort((a,b)=>close(a)-close(b)||side(a)-side(b)||Math.abs(a.x-x0)+Math.abs(a.z-z0)-Math.abs(b.x-x0)-Math.abs(b.z-z0))[0];
        P.set(best.x,getH(best.x,best.z)+1,best.z);
        yaw=turn;pitch=-0.1;isFlying=false;mode='walk';V.set(0,0,0);
      }
    }
  }catch(e){console.warn('The start stays where it was:',e)}
""".replace('__PLACES__', '[' + ','.join(
    f"[[{x},{z},{yaw}],{list(area)},{list(stand)}]".replace(' ', '') for (x, z, yaw), area, stand in PLACES.values()) + ']'
).replace('__TREES__', '[' + ','.join(f'[{x},{z}]' for trees in TREES.values() for x, z in trees) + ']')


def looks_for_the_wish(html: str) -> str:
    if html.count(MARK) + html.count(CHOSEN) != 1 or START + CHOSEN in html:
        return html
    for mark, only in ((MARK, 'false'), (CHOSEN, 'true')):
        html = html.replace(mark, mark + FINDER.replace('__ONLY__', only), 1)
    return html
