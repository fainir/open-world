"""Let the messages of a game be read. The stored file never changes.

The help with the keys, and the guide of the city on the home page, lie along the bottom and are two to
four rows high. What the game has to say ("Press E ...", "Click to shoot") was drawn behind them. On a
phone a long message ran into the counters at the top, the points lay on the pause button, and two
messages named buttons that are not there: the one that fires is called SHOOT, and there is no F.
The first hint ("Walk to the dragon and press E to ride it") came 1.5 seconds after loading and only to
those who had started by then. Now it waits for the start. And on a phone, where a world puts its counters,
clocks and health bars at the top in the middle, a hint stands below the lowest of them.
index.html has these lines. The city on the live server and the worlds that visitors saved come from
older files, so they get them while they are sent, each one only where the game still has the old line.
"""
import re

PIECES = (
    ('#vehicle-prompt{position:fixed;bottom:55px;',
     '#vehicle-prompt{position:fixed;bottom:calc(var(--key-help,140px) + 12px);width:max-content;'),
    ('#tip{position:fixed;bottom:80px;left:50%;',
     '#tip{position:fixed;bottom:calc(var(--key-help,140px) + 46px);left:50%;width:max-content;max-width:calc(100% - 48px);text-align:center;'),
    ('.mobile #vehicle-prompt,.mobile #tip{bottom:280px!important}\n',
     '.mobile #tip{top:72px;bottom:auto;max-width:calc(100% - 330px)}\n.mobile #vehicle-prompt,.mobile #zone-prompt{max-width:calc(100% - 330px);text-align:center}\n.mobile #vehicle-prompt{bottom:max(76px,calc(var(--key-help,0px) + 12px))}\n.mobile.playing #score{top:64px;right:16px}\n.mobile.playing #combo{top:92px;right:16px}\n'),
    ('.mobile #zone-prompt{bottom:280px!important}\n',
     '#zone-prompt{bottom:calc(var(--key-help,140px) + 12px)!important;width:max-content}\n@media(max-width:1080px){body #weapon-hud{bottom:calc(var(--key-help,140px) + 4px)}}\n.mobile #zone-prompt{bottom:max(76px,calc(var(--key-help,0px) + 12px))!important}\n'),
    ('<div id="wpn-menu">\n',
     '<script>addEventListener(\'DOMContentLoaded\',()=>{const help=[\'bottom-bar\',\'ow-play-guide\'].map(id=>document.getElementById(id)).filter(Boolean),watch=new ResizeObserver(()=>document.documentElement.style.setProperty(\'--key-help\',Math.max(0,...help.map(e=>e.offsetHeight&&e.offsetHeight+parseFloat(getComputedStyle(e).bottom)))+\'px\'));help.forEach(e=>watch.observe(e))})</script>\n<div id="wpn-menu">\n'),
    ('  showTip(`${v.type.toUpperCase()} — F to exit`);',
     "  showTip(`${v.type.toUpperCase()} - ${isMobile?'tap ENTER':'press E'} to get out`);"),
    ('setTimeout(()=>{if(locked',
     'void function hint(f,ms){locked?setTimeout(f,ms):setTimeout(hint,250,f,ms)}(()=>{if(locked'),
    ("e.textContent=m;e.style.opacity='1';clearTimeout(tipTO)",
     "e.textContent=m;if(isMobile)e.style.top=Math.max(72,...[...document.querySelectorAll('body>*,#hud>*')].map(o=>o!==e&&o.offsetHeight<90&&o.offsetTop<90&&o.offsetLeft<innerWidth/2+9&&o.offsetLeft+o.offsetWidth>innerWidth/2?o.offsetTop+o.offsetHeight+6:0))+'px';e.style.opacity='1';clearTimeout(tipTO)"),
)
FIRE = re.compile(r'\b([Tt]ap|[Hh]old|[Pp]ress) FIRE\b')


def readable_messages(html: str) -> str:
    for before, after in PIECES:
        if html.count(before) == 1 and after not in html:
            html = html.replace(before, after, 1)
    return FIRE.sub(r'\1 SHOOT', html.replace('Tap FIRE to shoot', 'Tap SHOOT to fire'))
