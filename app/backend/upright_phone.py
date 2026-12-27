"""Let a game be steered on a phone that is held upright. The stored file never changes.

On an upright phone the game turns its page by 90 degrees, but a finger still moves on the glass. The
stick and the look-around must read its path the way the picture shows it, or pushing forward turns the
player around. index.html has these lines. The city on the live server and the worlds that visitors
saved come from older files, so they get them while they are sent. Each piece ends with the game's next
line: a world whose edit repaired the stick itself, in a line below, would otherwise be turned twice.
A game whose lines read differently is sent as it is.
"""
TURNED = "document.body.style.transform==='rotate(90deg)'"
NEXT_STICK = '    const dist=Math.sqrt(dx*dx+dy*dy);\n'
NEXT_LOOK = '        yaw-=dx*0.004;pitch=clamp(pitch-dy*0.004,-Math.PI/2.5,Math.PI/2.5);\n'
STICK = '    let dx=tx-joyCX,dy=ty-joyCY;\n' + NEXT_STICK
STICK_AS_SEEN = ('    // Held upright, the page is turned by 90 degrees and the finger is not: read its path the way the picture shows it.\n'
                 '    let [dx,dy]=' + TURNED + '?[ty-joyCY,joyCX-tx]:[tx-joyCX,ty-joyCY];\n' + NEXT_STICK)
LOOK = '        const dx=t.clientX-camLastX,dy=t.clientY-camLastY;\n' + NEXT_LOOK
LOOK_AS_SEEN = ('        const [dx,dy]=' + TURNED + '?[t.clientY-camLastY,camLastX-t.clientX]'
                ':[t.clientX-camLastX,t.clientY-camLastY];\n' + NEXT_LOOK)


def steered_upright(html: str) -> str:
    for before, as_seen in ((STICK, STICK_AS_SEEN), (LOOK, LOOK_AS_SEEN)):
        if html.count(before) == 1:
            html = html.replace(before, as_seen, 1)
    return html
