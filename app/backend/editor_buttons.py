"""Keep what a changed game writes at the top clear of the editor's own buttons. The stored file never changes.

In the editor three buttons of the site lie over the upper edge of the game: full screen, the list of games
and the chat. A changed game has its clock, its points and its hearts in just these places, so "TIME 58  $0"
stood behind the name of the game, and two of five hearts behind the full screen button. A shared game has
its bar above the picture and needs none of this, so only the address that the editor loads gets it.

An AI wrote these games after a visitor's wish, so any arrangement may come. Hence one simple rule: the words
in that strip all move down by the same distance, whatever they would then lie on moves along, and where there
is no room everything stays as it was. A mark on the element and one rule with the CSS property "translate" do
it: no style of the game changes, and a game that reads its own places reads the old ones.
"""

BELOW_THE_BUTTONS = """<script>
// The editor lays its buttons over the first 56 pixels. Words that stand still there move below them, all by the same distance.
(()=>{
let by=0,was,seen=new WeakMap;const below=new Set,known=new Set,rule=document.head.appendChild(document.createElement('style')),own=e=>e.tagName+e.id+e.className;
const back=e=>{below.delete(e);e.removeAttribute('data-below')},lie=(a,b,move)=>a.left<b.right&&a.right>b.left&&a.top+move<b.bottom&&a.bottom+move>b.top;
setInterval(()=>{
  // An upright phone turns the game: its left edge is up, so its words move to the right. In the game's full screen nothing covers them.
  const turned=document.body.style.transform==='rotate(90deg)',wide=turned?innerHeight:innerWidth,high=turned?innerWidth:innerHeight,free=document.fullscreenElement||document.webkitFullscreenElement;
  if(free||turned!==was){[...below].forEach(back);by=0;seen=new WeakMap;was=turned;if(free)return}
  const things=[],hud=document.getElementById('hud'),bar=hud&&hud.offsetHeight&&hud.offsetHeight<innerHeight*.4&&getComputedStyle(hud).position==='fixed'; // the game's #hud is the whole picture, some worlds make a bar of it
  for(const e of document.querySelectorAll(bar?'body>*':'body>*:not(#hud),#hud>*')){
    const box=e.getBoundingClientRect();
    if(!box.height||box.top>high*.6||['tip','btn-pause','btn-fs'].includes(e.id))continue;
    const style=getComputedStyle(e);if(style.position!=='fixed'||style.visibility==='hidden'||style.opacity<.05)continue;
    const mine=below.has(e),moved=mine&&parseFloat(style.translate.split(' ')[turned?0:1])||0,top=box.top-moved,bottom=box.bottom-moved; // where the game put it
    const last=seen.get(e),still=last&&Math.min(Math.abs(top-last.top),Math.abs(bottom-last.bottom),Math.abs(top+bottom-last.top-last.bottom)/2)<=1;
    const run=!last||still?0:last.run+1,turns=last?last.turns+!still:0;seen.set(e,{top,bottom,run,turns});
    // Left alone: what moves by itself, what waits above the picture, a dark strip or a picture behind the words, a layer over everything (the phone's buttons).
    const words=e.textContent.trim(),large=bottom-top>high*.4,layer=bottom-top>high*.9&&box.right-box.left>wide*.9;
    if(run>+mine||turns>4||layer||top<-8||bottom<=0||box.right<=0||box.left>=wide||!words&&(large||box.right-box.left>wide*.6)){if(mine)back(e);continue}
    things.push({e,top,bottom,left:box.left,right:box.right,first:words&&top<56&&(still||known.has(own(e))),fixed:!mine&&(large||style.translate!=='none')});
  }
  by=Math.max(by,...things.filter(t=>t.first&&!t.fixed).map(t=>Math.ceil(62-t.top)));
  for(const start of things)if(start.first&&!start.fixed||below.has(start.e)){
    const group=[start]; // it, what lies on it, and what it would lie on
    const room=group.every(t=>things.every(other=>{
      if(group.includes(other)||below.has(other.e)||!lie(t,other,0)&&!lie(t,other,by))return true;
      group.push(other);return !other.fixed}));
    if(room)for(const {e} of group){below.add(e);known.add(own(e))}
  }
  for(const e of below)e.setAttribute('data-below','');
  const move=`[data-below]{translate:${turned?by+'px 0px':'0px '+by+'px'}!important}`;if(rule.textContent!==move)rule.textContent=move;
  // On a phone a message stands at the top too: it makes room.
  const tip=document.getElementById('tip'),at=tip?.getBoundingClientRect(),under=at&&!turned&&at.top<high/2&&things.filter(t=>below.has(t.e)&&lie(t,at,by));
  if(under?.length)tip.style.top=Math.max(...under.map(t=>t.bottom))+by+6+'px';
},200)})();
</script>"""


def clear_of_the_buttons(html: str) -> str:
    head, end, tail = html.rpartition('</body>')
    return head + BELOW_THE_BUTTONS + end + tail if end else html + BELOW_THE_BUTTONS
