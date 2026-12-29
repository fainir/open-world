"""Keep what a changed game writes at the top clear of the editor's own buttons. The stored file never changes.

In the editor three buttons of the site lie over the upper edge of the game: full screen, the list of games
and the chat. A changed game has its clock, its points and its hearts in just these places, so "TIME 58  $0"
stood behind the name of the game, and two of five hearts behind the full screen button. A shared game has
its bar above the picture and needs none of this, so only the address that the editor loads gets it.
"""

BELOW_THE_BUTTONS = """<script>
// The editor lays its buttons over the first 56 pixels. What stands still there moves below them, and what follows close below moves along.
// An arrow or a falling block that wanders over the screen is left alone, and in full screen nothing is covered. On an upright phone the
// game is turned: its left edge is up, so its words move to the right.
(()=>{let seen,wanders;const moved=new WeakMap,fresh=()=>{seen=new WeakMap;wanders=new WeakSet};fresh();addEventListener('resize',fresh);
const put=(e,side,move)=>{const was=moved.get(e);if(was?was[0]===side&&was[1]===move:!move)return;
  if(was)e.style[was[0]]=was[2];moved.delete(e);
  if(move){moved.set(e,[side,move,e.style[side]]);e.style[side]=(parseFloat(getComputedStyle(e)[side])||0)+move+'px'}};
setInterval(()=>{
  const turned=document.body.style.transform==='rotate(90deg)',width=turned?innerHeight:innerWidth,side=turned?'marginLeft':'marginTop',
    free=document.fullscreenElement||document.webkitFullscreenElement,columns=[[],[],[]];
  for(const e of document.querySelectorAll('body>*,#hud>*')){
    if(!e.offsetHeight||e.offsetHeight>innerHeight*.4||turned&&!e.textContent.trim()||['tip','btn-pause','btn-fs'].includes(e.id)||getComputedStyle(e).position!=='fixed')continue;
    const box=e.getBoundingClientRect(),was=moved.get(e),top=box.top-(was&&was[0]===side?was[1]:0),last=seen.get(e),middle=(box.left+box.right)/2/width;
    if(box.right<=0||box.left>=width)continue;
    seen.set(e,top);if(last!==undefined&&Math.abs(top-last)>1)wanders.add(e);
    if(wanders.has(e))put(e,side,0);else if(last!==undefined)columns[middle<.34?0:middle>.66?2:1].push([top,box.height,e]);
  }
  for(const column of columns){let move=0,end=0,low=0;
    for(const [top,height,e] of column.sort((a,b)=>a[0]-b[0])){
      move=free?0:top<56?Math.max(move,Math.ceil(62-top)):top<end?move:0;end=top+move+height;put(e,side,move);if(move)low=end;
    }
    // On a phone a message stands below the counters in the middle: it makes room when one of them has just moved.
    const tip=document.getElementById('tip');if(low&&!turned&&column===columns[1]&&parseFloat(tip?.style.top)<low+6)tip.style.top=low+6+'px';
  }
},400)})();
</script>"""


def clear_of_the_buttons(html: str) -> str:
    head, end, tail = html.rpartition('</body>')
    return head + BELOW_THE_BUTTONS + end + tail if end else html + BELOW_THE_BUTTONS
