"""A vehicle from the list starts where it works, and drives downhill faster than uphill. The stored file never changes.

Skis, the snowboard and the snowmobile stood on grass at the foot of the mountain and said "Need snow!",
because the game put them at x -830 and the snow begins higher up. Every boat stood on dry sand. Now skis
start up on the snow with the city below them, and a boat starts where the sea is deep enough, facing it.
And a car that somebody got out of and into again faced the other way for half of all directions: the game
turns a vehicle with a quaternion, and the angle y that it read back then says the opposite. The slope pushed
the wrong way: skis hardly moved down the mountain and flew up it. And the mountain that people stood on was not
the one they saw, so that on two of three places a skier was more than a metre in or above the snow.
index.html has these lines. The city on the live server and the worlds that visitors saved come from older
files, so they get them while they are sent, each one only where the game still has the old line. (The live
city is older than the slope and has no line for it.)
"""
GROUND = '''  const cityB=1-smoothstep(CH-20,CH+120,Math.max(Math.abs(x),Math.abs(z)));'''
PIECES = (
    (GROUND, '''  // The mountain is drawn from points 45 m apart, up to 15 m above or below this formula. People stand on what is drawn
  if(x<-CH-20&&x>-5000&&Math.abs(z)<5000&&!getH.exact){
    const s=10000/220,u=(x+5000)/s,v=(z+5000)/s,i=Math.floor(u),j=Math.floor(v),a=u-i,b=v-j,all=getH.points||(getH.points=new Map());
    const exact=(x,z)=>{getH.exact=true;const h=getH(x,z);getH.exact=false;return h},at=(i,j)=>{const k=i*1000+j;if(!all.has(k))all.set(k,exact(i*s-5000,j*s-5000));return all.get(k)};
    const p=at(i,j+1),q=at(i+1,j),r=a+b<1?at(i,j):at(i+1,j+1),drawn=a+b<1?r+(q-r)*a+(p-r)*b:r+(p-r)*(1-a)+(q-r)*(1-b);
    return x<-CH-150?drawn:lerp(exact(x,z),drawn,smoothstep(-CH-20,-CH-150,x));
  }
''' + GROUND),
    ('  yaw=v.mesh.rotation.y-Math.PI/2;',
     '  const nose=new THREE.Vector3(1,0,0).applyQuaternion(v.mesh.quaternion);yaw=Math.atan2(-nose.x,-nose.z);'),
    ("  if(def.pt==='water'){sx=Math.max(sx,CH+80);if(P.x<CH+50){sx=CH+80;sz=P.z}}",
     "  if(def.pt==='water'){if(P.x<CH+50){sx=CH+80;sz=clamp(P.z,-700,700);yaw=-Math.PI/2}sx=Math.max(sx,CH+80);while((getH(sx,sz)>-1.6||colBldg(sx,sz,4))&&sx<CH+700)sx+=10}"),
    ("  if(def.pt==='snow'){const mx=-CH-80;if(P.x>mx+200){sx=mx;sz=P.z}}",
     "  if(def.pt==='snow'&&!isOnSnow(sx,sz)){sx=-CH-80;sz=clamp(P.z,-600,600);yaw=-Math.PI/2;while((getH(sx,sz)<300||colBldg(sx,sz,4))&&sx>-CH-1000)sx-=10}"),
    ('      v.speed-=fwdDot*22*dt;', '      v.speed+=fwdDot*22*dt;'),
    ('<div class="subtitle">Use arrows &amp; enter to select</div>',
     '<div class="subtitle">Click or tap one. Arrow keys and Enter work too</div>'),
)


def vehicles_where_they_work(html: str) -> str:
    for before, after in PIECES:
        if before is GROUND and 'new THREE.PlaneGeometry(10000,10000,220,220)' not in html:
            continue  # this game draws its ground from other points
        if html.count(before) == 1 and after not in html:
            html = html.replace(before, after, 1)
    return html
