"""What a game saves survives the next visit.

A game always runs with an opaque origin, so the browser gives it no storage. It used to get an empty one in memory, and a
best time was gone after every reload. Now the page around the game keeps one small note per game in the player's own browser
(app/static/js/kept.js) and hands it back when that game starts again. Nothing of it reaches the server, and no game can read
the note of another one: the page picks the note by the game it shows, not by what the game says.
"""
import base64
import hashlib
from pathlib import Path

_PAGE_SIDE = (Path(__file__).resolve().parents[1] / 'static' / 'js' / 'kept.js').read_text(encoding='utf-8')

# Written into the two pages that show a game. The shared page allows exactly this text and no other inline script.
ON_THE_PAGE = '<script>' + _PAGE_SIDE + '</script>'
ON_THE_PAGE_CSP = "'sha256-" + base64.b64encode(hashlib.sha256(_PAGE_SIDE.encode('utf-8')).digest()).decode('ascii') + "'"

# In front of every game, before any of its own code. localStorage starts with the note and reports each change; sessionStorage
# stays in memory. window.name carries the note over a restart of the game itself (many games start again with location.reload()):
# it names the game it belongs to, and this script empties it before another game in the same frame can look.
IN_THE_GAME = '''<script>(function(){
const LONGEST=20000,tag=document.querySelector('meta[name="ow-kept"]'),game=tag?tag.dataset.game:location.pathname,mark='ow-kept '+game+' ';
let note='',first=[],last=-500,timer=0,soon=false;
const tell=()=>{timer=0;last=performance.now();if(parent===window)return;parent.postMessage({type:'ow-keep',game,note},'*');
  // Firefox opens the frame's last address again when the page around it is reloaded.
  if(!tag)try{history.replaceState(history.state,'','#ow-kept='+encodeURIComponent(note))}catch{}};
const changed=values=>{if(soon)return;soon=true;queueMicrotask(()=>{soon=false;
  // Without ow_build: the base game marks its own file with it and starts again when it differs. Small things first, so that
  // a best time stays even when a game saves more than there is room for.
  let room=LONGEST-2;
  const kept='['+[...values].filter(pair=>pair[0]!=='ow_build').map(pair=>JSON.stringify(pair)).sort((a,b)=>a.length-b.length)
    .filter(pair=>(room-=pair.length+1)>=0).join()+']';
  if(kept===note)return;
  note=kept;window.name=mark+note;if(!timer)timer=setTimeout(tell,Math.max(0,last+500-performance.now()))})};
try{const restarted=window.name.startsWith(mark);
  const text=restarted?window.name.slice(mark.length):tag?tag.content:location.hash.startsWith('#ow-kept=')?decodeURIComponent(location.hash.slice(9)):'';
  if(!restarted)window.name='';
  if(text){first=JSON.parse(text).map(pair=>[String(pair[0]),String(pair[1])]);note=text;if(restarted)timer=setTimeout(tell,0)}
}catch{first=[];note=''}
// A game that breaks while it starts gets a clean start the next time: what it saved may be the reason.
const broken=event=>{if(!event.error)return;removeEventListener('error',broken);note='[]';window.name=mark+note;tell()};
if(first.length){addEventListener('error',broken);addEventListener('load',()=>setTimeout(()=>removeEventListener('error',broken),10000))}
const store=(values,changed)=>({getItem:key=>values.get(String(key))??null,
  setItem(key,value){key=String(key);value=String(value);if(key.length+value.length>16384||(values.size>=100&&!values.has(key)))throw new Error('Game preference limit');values.set(key,value);changed(values)},
  removeItem(key){values.delete(String(key));changed(values)},clear(){values.clear();changed(values)},
  key:index=>[...values.keys()][index]??null,get length(){return values.size}});
for(const kind of ['localStorage','sessionStorage']){try{window[kind].getItem('__ow_storage_probe')}catch{
  Object.defineProperty(window,kind,{value:kind==='localStorage'?store(new Map(first),changed):store(new Map(),()=>{})})}}
})();</script>'''
