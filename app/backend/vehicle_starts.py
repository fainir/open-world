"""A vehicle from the list starts where it works. The stored file never changes.

Skis, the snowboard and the snowmobile stood on grass at the foot of the mountain and said "Need snow!", because the
game put them at x -830 and the snow begins higher up; now they start up on the snow with the city below them. Every
boat stood on dry sand; now it starts where the sea is deep enough, facing it. A plane picked in a street stood in front
of a wall; now it starts above the roofs ahead.
A car that somebody got out of and into again faced the other way for half of all directions: the game turns a vehicle
with a quaternion, and a turned mesh then says the opposite angle y. So a car is set upright when somebody gets out.
The slope pushed the wrong way: skis hardly moved down the mountain and flew up it. And the mountain that people stood
on was not the one they saw: on two of three places a skier was more than a metre in or above the snow.
The airplane's wings lay along its body and it was as small as a car, so from behind, where the camera flies, it was a blue
dot. Now they stand across and it is ten metres long.
index.html has these lines. The city on the live server and the worlds that visitors saved come from older files, so they
get them while they are sent, each one only where the game still has the old line. (The live city is older than the
slope and has no line for it.)
"""
import re

# Names that only the new text has. A game that has one of them got these lines before, or uses the name itself.
NEW = ('drawnMountain', 'exactGroundH', 'currentVeh.mesh.rotation.set(0,yaw+Math.PI/2,0)', 'roofAhead')
GROUND = '''  const cityB=1-smoothstep(CH-20,CH+120,Math.max(Math.abs(x),Math.abs(z)));'''
PIECES = (
    (GROUND, '''  return x<-CH-20&&x>-5000&&Math.abs(z)<5000?drawnMountainH(x,z):exactGroundH(x,z);
}
// The mountain in the west is drawn from points 45 m apart, up to 15 m above or below the formula. People stand on what is drawn
function drawnMountainH(x,z){
  const s=10000/220,u=(x+5000)/s,v=(z+5000)/s,i=Math.floor(u),j=Math.floor(v),a=u-i,b=v-j;
  const points=drawnMountainH.points||(drawnMountainH.points=new Map());
  const at=(i,j)=>{const k=i*1000+j;if(!points.has(k))points.set(k,exactGroundH(i*s-5000,j*s-5000));return points.get(k)};
  const p=at(i,j+1),q=at(i+1,j),r=a+b<1?at(i,j):at(i+1,j+1),h=a+b<1?r+(q-r)*a+(p-r)*b:r+(p-r)*(1-a)+(q-r)*(1-b);
  return x<-CH-150?h:lerp(exactGroundH(x,z),h,smoothstep(-CH-20,-CH-150,x));
}
function exactGroundH(x,z){
''' + GROUND),
    ('  P.set(currentVeh.mesh.position.x+2,currentVeh.mesh.position.y+1,currentVeh.mesh.position.z);',
     '  currentVeh.mesh.rotation.set(0,yaw+Math.PI/2,0); // set it upright: a turned mesh says the opposite angle y for half of all directions\n  P.set(currentVeh.mesh.position.x+2,currentVeh.mesh.position.y+1,currentVeh.mesh.position.z);'),
    ("  if(def.pt==='water'){sx=Math.max(sx,CH+80);if(P.x<CH+50){sx=CH+80;sz=P.z}}",
     "  if(def.pt==='water'){if(P.x<CH+50||getH(P.x,P.z)>-.8){sx=CH+80;sz=clamp(P.z,-700,700);yaw=-Math.PI/2}sx=Math.max(sx,CH+80);for(let x=sx;x<sx+600;x+=10)if(getH(x,sz)<-1.6&&!colBldg(x,sz,4)){sx=x;break}}"),
    ("  if(def.pt==='snow'){const mx=-CH-80;if(P.x>mx+200){sx=mx;sz=P.z}}",
     "  if(def.pt==='snow'&&!isOnSnow(sx,sz)){sx=-CH-80;sz=clamp(P.z,-600,600);yaw=-Math.PI/2;for(let x=sx;x>sx-900;x-=10)if(getH(x,sz)>=300&&!colBldg(x,sz,4)){sx=x;break}}"),
    ("  const yOverride=def.pt==='water'?0.2:def.pt==='air'?Math.max(getH(sx,sz)+20,P.y+10):null;",
     "  let roofAhead=0;if(def.pt==='air')for(let far=-20;far<=300;far+=10){const x=sx+ff.x*far,z=sz+ff.z*far;for(let b;(b=colBldgY(x,z,roofAhead,8))&&b.h-getH(x,z)<400;)roofAhead=b.h} // above the houses ahead\n  const yOverride=def.pt==='water'?0.2:def.pt==='air'?Math.max(getH(sx,sz)+20,P.y+10,roofAhead+8):null;"),
    ('      v.speed-=fwdDot*22*dt;', '      v.speed+=fwdDot*22*dt;'),
    ('  const wing=box(6,.06,1,0xcccccc);wing.position.set(0,.5,0);g.add(wing);\n'
     '  const tail=box(2,.06,.6,0xcccccc);tail.position.set(-2,.5,0);g.add(tail);',
     '  const wing=box(1,.12,6,0xcccccc);wing.position.set(0,.5,0);g.add(wing);g.scale.setScalar(2.5); // wings across the body, and big enough to see from behind at full speed\n'
     '  const tail=box(.6,.1,2,0xcccccc);tail.position.set(-2,.5,0);g.add(tail);'),
    ('<div class="subtitle">Use arrows &amp; enter to select</div>',
     '<div class="subtitle">Click or tap one. Arrow keys and Enter work too</div>'),
)


# What a line needs from the game around it. The oldest builds do not have it.
NEEDS = {'roofAhead': ('function colBldgY(', '  const ff=fwd();\n  let sx=P.x+ff.x*6, sz=P.z+ff.z*6;')}


def ground_is_the_old_one(html: str) -> bool:
    """The function is cut in two at GROUND, so nothing above that line may be used below it: only comments and level
    fields may stand there. And what stands below it must not call the function, or it would call itself for ever."""
    above, below = html.split(GROUND, 1)
    first, *lines = above.rpartition('\nfunction ')[2].split('\n')
    head = re.fullmatch(r'(\w+)\(x,z\)\s*\{\s*(//.*)?', first)
    level = re.compile(r'\s*(//.*|if\([^;{}]*\)\s*return [^;{}]*;\s*(//.*)?)?')
    return bool(head) and all(level.fullmatch(line) for line in lines) \
        and not re.search(rf'\b(getH|{head[1]}|arguments)\b', below.partition('\n}')[0]) \
        and 'new THREE.PlaneGeometry(10000,10000,220,220)' in html


def vehicles_where_they_work(html: str) -> str:
    for before, after in PIECES:
        new = [name for name in NEW if name in after]
        if html.count(before) != 1 or any(name in html for name in new):
            continue
        if any(need not in html for name in new for need in NEEDS.get(name, ())):
            continue
        if before is GROUND and not ground_is_the_old_one(html):
            continue
        html = html.replace(before, after, 1)
    return html
