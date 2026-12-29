"""The sun stays above the player, also high up on the mountain and in a plane. The stored file never changes.

The game carries the sun along with the player, and it forgot to carry the height: above 212 metres the light came from
below, so the snow of the mountain was dark blue and every plane, dragon and jet up there flew without sun.
index.html has the new line. The city on the live server and the worlds that visitors saved come from older files, so they
get it while they are sent, and only where the game still has the old one.
"""

BEFORE = 'sun.position.set(P.x+sunDir.x*300,sunDir.y*300,P.z+sunDir.z*300);sun.target.position.copy(P);'
AFTER = 'sun.position.set(P.x+sunDir.x*300,P.y+sunDir.y*300,P.z+sunDir.z*300);sun.target.position.copy(P);'


def sun_above_the_player(html: str) -> str:
    return html.replace(BEFORE, AFTER) if html.count(BEFORE) == 1 else html
