"""The streets are painted where the streets are, not under the houses. The stored file never changes.

The ground of the city is one picture of a crossing that repeats every 42 metres. From west to east it met the gaps between the
houses, from north to south it lay 18 metres off: every street that runs west to east was painted through the houses, and
whoever drove along one drove on the pavement. index.html has the new line. The city on the live server and the worlds that
visitors saved come from older files, so they get it while they are sent, and only where the game still has the old one.
"""

BEFORE = 'cTex.repeat.set(CS/BK,CS/BK);\n'
AFTER = 'cTex.repeat.set(CS/BK,CS/BK);cTex.offset.y=(ST-CS)/BK; // the painted streets lie between the houses\n'


def streets_between_the_houses(html: str) -> str:
    return html.replace(BEFORE, AFTER) if html.count(BEFORE) == 1 else html
