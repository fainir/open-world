"""A tap on a laptop's trackpad counts as a click. The stored file never changes.

A tap sends the press and the release of the button in the same moment. The game asks once per picture
whether the button is down, so it never saw a tap: no shot, no throw, no barrel roll. Now the release
waits until the game has asked once more. index.html has these lines. The city on the live server and
the worlds that visitors saved come from older files, so they get them while they are sent, and only
where the game still has the old ones.
"""

BEFORE = """document.addEventListener('mousedown',e=>{if(e.button===0&&locked&&!menuOpen&&!wpnMenuOpen&&!charMenuOpen){shooting=true;keys['mouse0']=true}});
document.addEventListener('mouseup',e=>{if(e.button===0){shooting=false;keys['mouse0']=false}});
"""
AFTER = """{let press=0; // a tap on a trackpad presses and releases in the same moment: the release waits until the game has seen the press
document.addEventListener('mousedown',e=>{if(e.button===0&&locked&&!menuOpen&&!wpnMenuOpen&&!charMenuOpen){press++;shooting=true;keys['mouse0']=true}});
document.addEventListener('mouseup',e=>{if(e.button===0){const mine=press;requestAnimationFrame(()=>{if(mine===press){shooting=false;keys['mouse0']=false}})}});}
"""


def short_clicks_count(html: str) -> str:
    return html.replace(BEFORE, AFTER) if html.count(BEFORE) == 1 else html
