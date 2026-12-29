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
const page=parent,given=/^ow-kept (\S+) (.*)$/s.exec(window.name),real=Object.getOwnPropertyDescriptor(window,'name');
const rename=text=>{if(real&&real.set)real.set.call(window,text);else window.name=text};
if(real&&real.set)Object.defineProperty(window,'name',{value:'',writable:true,enumerable:true,configurable:true}); // a game may call something of its own `name`
let mine=!!given&&page!==window&&(location.protocol==='about:'||given[1]===location.pathname),soon=false;
const saved=new Map(),marks=new Map(),mark=key=>/^ow_(errors|broke|dropped)$/.test(key);
if(mine){try{for(const [key,value] of JSON.parse(given[2]))(mark(key)?marks:saved).set(key,value)}catch{}}else rename('');
if(marks.get('ow_dropped')==='xx')mine=false; // what this game saves always breaks it, so it goes on without, as games did before
const clean=!saved.size,changed=new Set(),tell=changes=>page.postMessage({type:'ow-keep',game:given[1],changes},'*');
const carry=pairs=>rename('ow-kept '+given[1]+' '+JSON.stringify(pairs));
const change=key=>{
  if(!mine||key==='ow_build')return; // the base game marks its own file with it and starts again when it differs
  changed.add(key);if(soon)return;soon=true;
  queueMicrotask(()=>{soon=false;if(!mine)return;carry([...saved,...marks].filter(pair=>pair[0]!=='ow_build'));
    tell(JSON.stringify([...changed].map(key=>[key,(mark(key)?marks:saved).get(key)??null])));changed.clear()})};
const store=(values,change)=>({getItem:key=>values.get(String(key))??null,
  setItem(key,value){key=String(key);value=String(value);if(values.get(key)===value)return;
    if(key.length+value.length>16384||(values.size>=100&&!values.has(key)&&key!=='ow_build'))throw new Error('Game preference limit');values.set(key,value);change(key)},
  removeItem(key){key=String(key);if(values.delete(key))change(key)},clear(){const keys=[...values.keys()];values.clear();keys.forEach(change)},
  key:index=>[...values.keys()][index]??null,get length(){return values.size}});
const local=store(saved,change);
for(const kind of ['localStorage','sessionStorage']){try{window[kind].getItem('__ow_storage_probe')}catch{
  Object.defineProperty(window,kind,{value:kind==='localStorage'?local:store(new Map(),()=>{})})}}
// What a game saved may be the reason why it breaks while it starts. When two starts in a row break with the same error, the next one
// goes without it, so reloading repairs the game. An error that also came when nothing was saved has another reason and never counts,
// nor does a browser or a graphics card that refuses something, a request that fails, or a start without one of its scripts. After a
// start without an error, or a minute after which somebody still plays, the last error is forgotten. A game that needs a second clean
// start before one with its note went well keeps nothing any more. The game does not see these marks, and they take no room from it.
// Safari hides the text of an error unless a module threw it. Then all of them read "Script error." and count as the same one.
const put=(key,text)=>{if(text)marks.set(key,text);else if(!marks.delete(key))return;change(key)};
let known=marks.get('ow_errors')||'\n',broke=false,late=false,plays=false;
for(const kind of ['keydown','pointerdown'])addEventListener(kind,()=>{plays=true},true);
const watch=event=>{const why=event.error||event.reason||event.message,text=String(why&&why.message||why).slice(0,99);
  if(event.target.localName==='script')broke=true;
  if(!mine||!why||why instanceof DOMException||/WebGL|ResizeObserver|\bfetch\b|\bimport(ing|ed)?\b|load failed/i.test(text)||known.includes('\n'+text+'\n'))return;
  if(clean&&(!late||![...saved.keys()].some(key=>key!=='ow_build'))){if(known.length<900)put('ow_errors',known+=text+'\n');return}
  if(late||broke)return;broke=true;
  if(marks.get('ow_broke')===text){const left=[['ow_dropped',(marks.get('ow_dropped')||'')+'x']];carry(left);tell(null);tell(JSON.stringify(left));mine=false;return}
  put('ow_broke',text);setTimeout(()=>{plays=false},30000);setTimeout(()=>{if(plays)put('ow_broke')},60000)};
for(const kind of ['error','unhandledrejection'])addEventListener(kind,watch,true);
addEventListener('load',()=>setTimeout(()=>{late=true;if(broke)return;put('ow_broke');if(!clean)put('ow_dropped')},10000));
})();</script>'''
