"""What a game saves survives the next visit.

A game always runs with an opaque origin, so the browser gives it no storage. It used to get an empty one in memory, and a
best time was gone after every reload. Now the page around the game keeps one small note per game in the player's own browser
(app/static/js/kept.js) and hands it back when that game starts again. Nothing of it reaches the server, and no game can read
or write the note of another one: the page picks the note by the game it started, not by what the game says.
"""
import base64
import hashlib
from pathlib import Path

_PAGE_SIDE = (Path(__file__).resolve().parents[1] / 'static' / 'js' / 'kept.js').read_text(encoding='utf-8')

# Written into the two pages that show a game. The shared page allows exactly this text and no other inline script.
ON_THE_PAGE = '<script>' + _PAGE_SIDE + '</script>'
ON_THE_PAGE_CSP = "'sha256-" + base64.b64encode(hashlib.sha256(_PAGE_SIDE.encode('utf-8')).digest()).decode('ascii') + "'"

# In front of every game, before any of its own code. The name of the frame holds the note: "ow-kept <game> <pairs>". It stays
# when the game starts itself again, in whatever way. A game that does not find its own name keeps things in memory only and
# reports nothing, so it can never replace a note it has not seen.
IN_THE_GAME = r'''<script>(function(){
const page=parent,given=/^ow-kept (\S+) (.*)$/s.exec(window.name);
let mine=!!given&&page!==window&&(location.protocol==='about:'||given[1]===location.pathname),saved=new Map(),soon=false;
if(mine){try{saved=new Map(JSON.parse(given[2]))}catch{}}else window.name='';
const clean=!saved.size,changed=new Set(),tell=changes=>page.postMessage({type:'ow-keep',game:given[1],changes},'*');
const carry=pairs=>{window.name='ow-kept '+given[1]+' '+JSON.stringify(pairs)};
const change=key=>{
  if(!mine||key==='ow_build')return; // the base game marks its own file with it and starts again when it differs
  changed.add(key);if(soon)return;soon=true;
  queueMicrotask(()=>{soon=false;if(!mine)return;carry([...saved].filter(pair=>pair[0]!=='ow_build'));
    tell(JSON.stringify([...changed].map(key=>[key,saved.get(key)??null])));changed.clear()})};
const store=(values,change)=>({getItem:key=>values.get(String(key))??null,
  setItem(key,value){key=String(key);value=String(value);if(values.get(key)===value)return;
    if(key.length+value.length>16384||(values.size>=100&&!values.has(key)))throw new Error('Game preference limit');values.set(key,value);change(key)},
  removeItem(key){key=String(key);if(values.delete(key))change(key)},clear(){const keys=[...values.keys()];values.clear();keys.forEach(change)},
  key:index=>[...values.keys()][index]??null,get length(){return values.size}});
const local=store(saved,change);
for(const kind of ['localStorage','sessionStorage']){try{window[kind].getItem('__ow_storage_probe')}catch{
  Object.defineProperty(window,kind,{value:kind==='localStorage'?local:store(new Map(),()=>{})})}}
// What a game saved may be the reason why it breaks while it starts. After two such starts in a row the next one goes without it, so
// reloading repairs the game. One does not count, the network may have failed, and neither does a graphics card that refuses.
// A game that breaks with nothing saved breaks anyway: that is remembered until a start goes well, and its errors do not count.
const mark='ow_breaks',before=saved.get(mark);let broke=false;
const watch=event=>{const why=event.error||event.reason;
  if(broke||!mine||!why||why instanceof DOMException||/WebGL/.test(why.message))return;broke=true;
  if(clean)local.setItem(mark,'0');else if(!before)local.setItem(mark,'1');else if(before==='1'){carry([]);tell(null);mine=false}};
const kinds=['error','unhandledrejection'];kinds.forEach(kind=>addEventListener(kind,watch));
addEventListener('load',()=>setTimeout(()=>{kinds.forEach(kind=>removeEventListener(kind,watch));if(!broke&&before)local.removeItem(mark)},10000));
})();</script>'''
