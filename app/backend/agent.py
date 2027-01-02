import difflib
import os
import re
import uuid
import shutil
from contextlib import nullcontext
from itertools import islice
from typing import Optional

import anthropic
from sqlalchemy.orm import Session

from app.backend.answer_blocks import MARKS, SEVERAL, declared_twice, read_blocks, without_saved_draft
from app.backend.models import GameVersion, ChatMessage, ChatSession
from app.backend.database import DATA_DIR
from app.backend.focus import HIDDEN, LEAST, LIMIT, RULE, focus, spoken_words, unfold
from app.backend.recovery import PUBLICATION_LOCK
from app.backend.wish_start import PLACES as FREE_PLACES, known_start, named_place, with_start, without_start

_default_versions = os.path.join(os.path.dirname(os.path.dirname(__file__)), "versions")
VERSIONS_DIR = os.environ.get("VERSIONS_DIR", _default_versions)
DEFAULT_GAME_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "index.html")
BASE_GAME_PATH = os.environ.get("BASE_GAME_PATH") or os.path.join(DATA_DIR, "base.html")
if not os.path.exists(BASE_GAME_PATH):
    with open(DEFAULT_GAME_PATH, "rb") as source, open(BASE_GAME_PATH, "xb") as dest:
        shutil.copyfileobj(source, dest)
    os.chmod(BASE_GAME_PATH, 0o600)
os.makedirs(VERSIONS_DIR, exist_ok=True)

# Sonnet handles normal game patches at half Opus token prices. Operators may opt into Opus.
GAME_MODEL = os.environ.get('OPENWORLD_MODEL', 'claude-sonnet-5-5').strip()
if GAME_MODEL not in ['claude-sonnet-5-5', 'claude-opus-5-5']:
    GAME_MODEL = 'claude-sonnet-5-5'

# Without these lines a wish is granted where nobody looks: "add a castle" stood 1.5 km behind the player,
# "giant whales" were 17 units long, and people saw an unchanged game.
# qa/check-first-sight.mjs plays the game and measures every number and direction in these texts.
FIRST_SIGHT = """## WHAT THE PLAYER SEES FIRST - this decides where things go

People look at a changed game for about ten seconds and decide whether their wish came true. They do not search the map, press a key or walk somewhere. So what they asked for is right in front of the player from the first frame.

{start}

Where in front of the player:
- The player covers the middle, so most things stand beside it. Small things (people, animals, cars, ramps, birds) are 6 to 30 units ahead, to the left and right of the middle. Big things (a ship, a dinosaur, a robot, a train) are one and a half times as far ahead as they are long, or twice as far as they are high, whichever is more, to the left or right of the middle by a third of that distance but at most 40 units, and turn their long side to the player.
- A house, a tower or a castle stands in the middle, its front toward the player. Its near side is 30 units ahead, or as far as it is wide, or twice as far as it is high, whichever is the most. Farther away it looks small.
- When an earlier change built something there, both stay in sight: the new thing, a castle too, stands to the left or right of it like a big thing, never in front of it or behind it. When something grows, its near side moves away by at most half of the old distance.
- Something flat (a field, a track, a pool, a road) begins 3 units ahead, because from farther away nobody sees it.
- What flies on its own (whales, UFOs, airships) is 150 to 250 units ahead and 30 to 60 above the ground.
- In the sky the picture ends about 25 degrees above the horizon, and the game's own sun stands behind the player. A moon, a planet, a sunset or a rainbow hangs in front of the player and lower than that, in the usual start and on the meadow in the direction (0.25,0.25,1). A ball in the sky has a radius of 300 to 500 and `fog:false`, and the loop keeps it 3,000 units from the player in that direction, so that nobody reaches it.
- To the side nothing reaches farther than 0.6 times its distance ahead (something flat may), because a small window shows no more. What moves on its own (a shark, a horse, a train) keeps its whole path inside that: something small, for example, goes around a point 20 units ahead in a circle with a radius of 6.
- The camera follows 2 units behind the player, so what walks or flies behind the player is never seen, and a shake (`window._shakeIntensity`) is at most 0.3. A companion keeps ahead and to one side from the first frame on: ahead (`fwd()`) by one and a half times its length but at least 6 units, to the side (`rgt()`) by half of that. `rgt()` points to the player's LEFT.
- What chases the player is at most 10 units high, starts 60 units ahead and 20 to one side, and moves 10 units a second (the player walks 8 and runs 22), so that they can get away. It stops beside the middle, where they see it: twice its height ahead and half of that to one side, a zombie 4 ahead and 2 to one side, and attacks from there. Several go to places of their own.
- `yaw=0` looks toward -z, `Math.PI` toward +z, `Math.PI/2` toward -x, `-Math.PI/2` toward +x.
- A change to something the game has already (all cars, the horses, a weapon) is seen only when one of it is there: put one 6 units ahead and 3 to the side, a vehicle with `spawnV('car',x,z,ry)`. With `ry` = `yaw` + `Math.PI/2` it drives off straight ahead. What the player holds is covered by their body, so lay one there too.
- People from `spawnNPC` walk away to the city, only 25 more are made, and those more than 250 units from the player vanish. People who stay and larger crowds are your own Groups, for example from `mkNPCMesh(n,false)`.
- A night has a dark blue sky but stays bright enough to see people and houses: blue lights, at least half as strong as by day, such as `DirectionalLight(0x9fb4ff,1.5)`, `AmbientLight(0x5a70a8,1.5)` and `HemisphereLight(0x6a82c0,0x3a4a48,1.0)`.
- A place that players enter (a zone) also has its house outside, in front of the player like any other house, with the door toward them.

How big:
- One unit is one metre. A person is 1.9 tall, a car 2.6 long, most houses are 7 to 60 high. What stands or flies on its own measures at least 30 units when it is "big" and at least 100 when it is "giant" or "huge". Too large is better than too small to notice. When the player, or what they hold or ride, grows, move the camera back by the same factor and stand people, a car and a house beside them, because nobody sees the size without them.
- Take heights from `getH`. The ground is never quite level. For something flat, make it level, under the player too, with a new first line in `getH`, on the meadow `if(x>-480&&x<-420&&z>855&&z<985)return 3.5;` (elsewhere with the height 1 on the beach, 11 in the desert). Then the player and cars stand on it. The flat thing lies 0.1 higher. When it is larger than this, the level ground reaches 50 units farther than the flat thing on every side.

Does it work when they try it:
- The first words on the screen stand in the only line with `showTip(isMobile?`. Let them say what is there now and what to do with it: first the words for a phone, with the names of its buttons, then those for a computer, with the keys.
- What chases or attacks the player hurts them, otherwise there is nothing to play. Five hearts stand in the top left corner (`position:fixed;top:14px;left:14px;font-size:24px;color:#f35`). One goes when a shot hits the player, and while an attacker is where it stops or less than 3 units farther away, but at most one in 2 seconds and none in the first 4; then `document.getElementById('fight-flash')` turns red for 0.2 seconds (`style.opacity`). After the last one big words in the middle (`position:fixed;top:32%;left:5%;width:90%;text-align:center;font-size:34px`, so that a phone shows them whole) say so for 3 seconds, and it begins again: five hearts, and the player, their own ride (in `vehicles`) and the attackers all back where they stood at first.
- A counter, a clock or a health bar stands at the top in the middle (`position:fixed;top:14px;left:50%;transform:translateX(-50%)`), not lower, because on a phone the game writes its messages right below it. The right corner has the score and, on a phone, two buttons.
- What gets nowhere for 5 seconds starts again somewhere else, where no house stands (`colBldg(x,z)`): an attacker behind a wall, a ball in a corner. An attacker that is left more than 100 units behind starts again 60 units ahead.
- Several that run after the player or a ball push each other 2 units apart, otherwise they stand inside each other.
- What attacks the player can be shot, also when nobody asks for that: in the shooting code, beside the hit test for `npcs`, it gets a hit test of its own size, loses health and falls. `dir` is as long as the gun reaches there, so take `dir.clone().normalize()` for it. The minigun in the player's hand takes 144 health a second, so a single attacker has 700 and each of several has 70. It reaches only 180 units, so the hit test of a giant that stands farther away leaves out `w.range`.
- What a walking player throws starts in front of their chest and flies level, along `fwd()`, with 60 units a second and a gravity of 4. A person in the middle of the picture is then hit between their hips and their chest, so a hit counts on the whole body, not only on the head. Along `flyFwd()` it misses: somebody who walks does not see their `pitch`.
- Fire or a beam out of something the player rides is seen from behind, and a thin one hides behind the body. Make it a cone twice as long as the body and at its end as wide as it is long, and show it without a pause while the button is held. `emit()` makes only small sparks.
- The camera stands 12 units behind a rider who flies and 3 above them, for other rides 6 and 2. A longer ride of your own would fill the whole picture, so give it a place of its own in the line `if(cv){camD=`: its `camD` is as long as the ride, its `camH` a third of that.
- A ride that flies sinks to the ground when the player leaves it in the air, otherwise it hangs there for good.
- Rings or gates to fly or drive through begin straight ahead of the ride and go around in a wide circle, one second apart at its top speed (120 units for `ms:120`).
- What players collect, throw or kick is at least 0.6 wide.
- A ramp from `mkRamp` throws a fast car 130 to 600 units far. Set `ramps[ramps.length-1].launch=8` right after it: then the car lands 60 to 110 units ahead, so put the ramp where the road goes straight on that far.
- When all is collected or found, or a race or a game is over, it starts again by itself after 5 seconds, with the things at new places.

"""
PLACES = """- The meadow: start at x=-450, z=862 with `yaw=Math.PI`. Free grass ahead: x from -500 to -400, z from 865 to 1300, but for one tree at x=-476, z=989.
- The beach: start at x=785, z=-460 with `yaw=0`. Free sand ahead: x from 765 to 840, z from -465 to -700. The sea is on the right.
- The sea (boats, fish, sharks): start at x=860, z=-620 with `yaw=-Math.PI/2`, at the edge of the water. Water ahead: x from 866 to 1100, z from -700 to -540. Its surface is at y=-0.8, the ground up to 4 units lower.
- The desert: start at x=-160, z=-960 with `yaw=Math.PI/2`. Free ahead: x from -165 to -300, z from -1010 to -905.
- The city: start at x=-418, z=75 with `yaw=Math.PI/2`. Free ahead: an empty block, x from -456 to -486, z from 60 to 90.
- The air, for something in the city that is taller than 20: stand it at x=-730, z=520. It is at least 60 high there, or it is a spot among the houses.
- The air too, for something on the mountains: stand it at x=-890, z=450, on a foundation, because the ground there rises from 33 to 44."""
ANOTHER = """
- Another place, such as the harbor: on free ground, looking away from the city, because the whole city in the picture is slow on phones. There you set the start yourself in `startGame()`, in place of the lines that set it now: `P.set(x,getH(x,z)+1,z)`, `yaw`, `isFlying=false` and `V.set(0,0,0)`. Then the first line of your answer is `<start>own</start>`."""
# The model names a place and the server moves the player there: wish_start.py says why.
CITY_START = """The game starts in the air: the player glides from x=-810, y=108, z=0 slowly toward +z along the west edge of the city (x and z from -750 to 750), with the city on the left and the mountains on the right, and lands after 14 seconds near z=320. From up there people and cars are too small to notice and a castle is a small spot. So most wishes need a start on foot at one of the places below. You name the place in the very first line of your answer, for example `<start>meadow</start>`, and the game puts the player there. Leave the lines in `startGame()` as they are, and build where the numbers of that place say, not anywhere else. Take the first line that fits:
1. The request names a place of the list, or something that belongs in water: build it there. The first line of your answer is `<start>beach</start>`, `<start>sea</start>`, `<start>desert</start>`, `<start>city</start>` or `<start>air</start>`.
2. It changes only the whole world (night, snow, the colour of the houses), only the sound or the screen (music, a score, a menu) or only how the player glides (faster, longer), or it brings something that flies along with the player: `<start>same</start>` keeps the start.
3. Everything else, also when only a part of the request belongs here (night with zombies), and also what the player looks like, wears (a jetpack, wings), holds or rides: build it on the meadow, `<start>meadow</start>`, because from the air the player is too small to show it.

Places:
""" + PLACES + ANOTHER
PLACE_START = """The game starts on foot at the {place}, x={x}, z={z} with `yaw={yaw}`, because of an earlier change. All distances below count from there. Build what the request asks for there too, to the left or right of what stands there already, and let the very first line of your answer be `<start>{place}</start>`. Leave the lines in `startGame()` as they are. Only when the request names another place of this list, or something that belongs in water, build it there and name that place in the first line:
""" + PLACES + ANOTHER
OTHER_START = """An earlier change moved the start of this game. Read in `startGame()` where the player starts (`P`) and which way they look (`yaw`). Leave it like that, and put what the request asks for into what they see then, to the left or right of what stands there already. """
WALKS = """They start on foot, so all distances below count from there."""
FLIES = """When they start in the air, 100 units up, they glide forward for 14 seconds and land about 320 units ahead: what stands on the ground has its near side 350 units ahead of the start, what flies is 380 to 450 ahead and 50 to 90 above the ground there."""
OTHER_PLACE = """
Let the game start on foot at one of the places below only when the request names it, when it is about something in water or about the houses of the city%s. Use `P.set(x,getH(x,z)+1,z)`, `yaw`, `isFlying=false` and `V.set(0,0,0)`, and for the air `P.set(-810,108,0)`, `yaw=Math.PI`, `isFlying=true` and `V.set(0,8,60)`:
""" + PLACES
SMALL = ", or when it is about something small on the ground"
# The ready-made taxi (app/worlds/taxi.txt) pulls out of the city's start into the lane beside it. What the rules put ahead of the
# start would stand beside the taxi there, and a house in the middle would stand across its street.
TAXI = "if(Math.hypot(P.x+418,P.z-75)<2)P.set(-430,P.y,93);"
CITY = PLACES[PLACES.index("- The city: "):PLACES.index("\n- The air")]
CITY_IN_THE_TAXI = "- The city: start at x=-430, z=93 with `yaw=Math.PI/2`, in the taxi. The street straight ahead, z from 90 to 102, stays free for driving: only small things stand on it, beside the middle. Everything larger, a house or a castle too, stands in the empty block on the right instead of the middle: x from -456 to -486, z from 60 to 90."


def first_sight(code):
    """What the model is told about the start of this game. A bigger city or a later line in startGame() moves the start too."""
    now = known_start(code)
    if now == "air":
        told = CITY_START
    elif now:
        x, z, yaw = FREE_PLACES[now][0]
        told = PLACE_START.format(place=now, x=x, z=z, yaw=yaw)
    else:
        city = re.search(r"\bCH=750\b", code)
        _, _, start = code.partition("function startGame(")
        says = re.findall(r"\bisFlying\s*=(?!=)\s*(\w+)", start[:start.find("\n}")])
        walks = says[-1:] == ["false"]
        told = OTHER_START + (WALKS if walks else FLIES) + (OTHER_PLACE % ("" if walks else SMALL) if city else "")
    if TAXI in code:
        told = told.replace(CITY, CITY_IN_THE_TAXI).replace("starts on foot at the city, x=-418, z=75", "starts in a taxi at the city, x=-430, z=93")
    return FIRST_SIGHT.replace("{start}", told)


SYSTEM_PROMPT = """You are an expert game developer assistant. You modify an Open World 3D browser game built with Three.js.

## GAME IDENTITY

This is an open-world vehicle & tricks game. The core gameplay is:
- Driving vehicles (cars, bikes) across a large open map
- Performing tricks (flips, spins) off ramps and buildings for points
- Exploring zones with different terrain and structures
- Wingsuiting from rooftops, wall climbing, free-roaming

The world is one continuous open map. Structures like skateparks, ramps, half-pipes, stadiums, carnivals, etc. are all PARTS OF THE MAP, NOT separate mini-games. When users ask for something like "add a skatepark" or "add a race track", build it on the map where the player sees it at the start, and let it work with the existing gameplay (vehicles, tricks, physics). Everything should feel like a natural part of the open world.

{first_sight}## GAME ARCHITECTURE

The game is a single HTML file (~4800 lines) containing all CSS, HTML, and JavaScript. It runs entirely in the browser with NO server-side logic.

### Performance is CRITICAL
This is a lightweight browser game. It must run smoothly on average hardware and mobile browsers. The game has been extensively optimized — you MUST preserve these patterns and follow them for any new code.

#### General Rules
- Minimize draw calls — use merged geometries or Groups for repeated/clustered objects
- Use low-poly geometries (BoxGeometry, SphereGeometry with low segments)
- A surface made of your own triangles (a road, a slope, a flag) gets `side:THREE.DoubleSide`, otherwise it is often seen only from below
- Avoid expensive per-frame computations — cache calculations where possible
- Use object pooling for particles, projectiles, etc.
- Keep texture usage minimal (prefer MeshStandardMaterial colors over textures)
- Dispose of Three.js objects (geometry, material, texture) when removing them
- Avoid memory leaks — remove event listeners and clear references on cleanup
- Do NOT add PointLights freely — each one costs a fragment shader pass. Use emissive materials instead for glowing effects

#### Collision Detection — Spatial Hash Grid
Collision detection uses a spatial hash grid for O(1) lookups instead of O(n) brute force:
- `_addBldg(b)` — registers a building in both the `bldgs` array AND the spatial grid. Always use this instead of `bldgs.push()` directly
- `colBldg(x, z, padding)` — checks collision at a point using the grid
- `colBldgY(x, z, y, padding)` — checks collision with height check
- `b.h` is the height of a roof above the sea, not above the ground: roofs in the city stand at up to 106, most below 50, the houses on the mountain at up to 680. For something that flies over the city ask for the roofs on its way, never for the highest of all
- Grid cell size is 40 units (`_CELL=40`)
- When adding new buildings/obstacles, ALWAYS use `_addBldg()` so they get indexed in the grid

#### Merged Static Geometry (do NOT break these)
Many repeated static objects are merged into single draw calls using `mergeGeometries()`:
- Street lamps (~430 meshes → 2 batched meshes)
- Sidewalks (~130 boxes → 1 mesh)
- Bus stops (→ 2 meshes), parking lot lines (→ 1 mesh)
- Pond border stones (→ 1 mesh), clouds (→ 1 mesh)
- Pattern: `geoAt(templateGeo, x, y, z)` creates a positioned clone, collect into array, merge with `mergeGeometries()`
- When adding new repeated objects (trees, poles, barriers, etc.), follow this same merge pattern

#### Proximity-Culled Groups
Large structure clusters are wrapped in THREE.Groups with visibility toggling:
- **Festival area** (75 meshes): `festivalGroup` — visible when Manhattan distance < 400 from (0, 850)
- **Sports complex** (210 meshes): `sportsGroup` — visible when Manhattan distance < 400 from (380, 850)
- When adding large new areas (20+ meshes) far from where the player starts, wrap them in a Group and add proximity toggling in the update loop
- Vehicles spawned in these areas must be placed OUTSIDE the group so they remain visible when driven away

#### Map Expansion & Biome System
The world extends far beyond the city grid (CH=750). The terrain plane is 8000x8000 with biome-specific terrain and colors:
- **City**: center area within ±CH — flat, gray ground, buildings
- **Mountains**: west (x < -CH) — rising terrain with fbm noise, rocky heights
- **Beach**: east (x > CH) — gradual slope down to water level
- **Desert**: south (z < -CH) — gentle dunes with sand-colored vertex colors
- **Rolling Hills**: north (z > CH+200) — smooth hills with grass

Five biome areas are built as proximity-culled Groups:
- `forestGroup` (west, center -1800,0) — dense pine forest with campfire clearing
- `desertGroup` (south, center 0,-1800) — cacti, rock arches, desert outpost
- `harborGroup` (east, center 1800,0) — docks, warehouses, shipping containers, lighthouse
- `mountainGroup` (northwest, center -1400,1400) — log cabins, snow-capped pines, stone well
- `beachGroup` (southeast, center 1400,-1400) — umbrellas, tiki bar, lifeguard tower, palms

When adding new areas to the map:
1. Place them outside the city grid (|x| > CH or |z| > CH) in unused space, the area just asked for in the player's first view
2. Wrap in a Group. Only when the area is far from where the player starts, hide it by distance (Manhattan distance ~1200) and add that next to the other biome toggles in the update loop
3. Use merged geometry (`geoAt` + `mergeGeometries`) for repeated objects (trees, rocks, etc.)
4. Keep individual mesh counts reasonable (~50-200 per group before merging)
5. Use `getH(x,z)` for ground height — it handles biome-specific terrain automatically
6. Add terrain height variation in `getH` if needed for new biome regions

#### Renderer & Camera Settings (do NOT change without reason)
- Pixel ratio capped at 1.0 (`Math.min(devicePixelRatio, 1)`)
- Shadow map: `PCFShadowMap` (NOT PCFSoftShadowMap — too expensive)
- Shadow map size: 1024x1024, frustum ±100
- Camera far plane: 2500 (fog hides the cutoff)
- Exponential fog: `FogExp2(0x88bbdd, 0.00045)`
- Terrain: 80x80 segments. Water: 50x50 segments. Sky sphere: 16x10 segments

#### Animation & Update Loop Optimizations
- Festival animations (ferris wheel, dance floor tiles) are distance-gated — only run within 250 units
- Zone marker DOM updates are throttled to every 3rd frame
- Tricks panel innerHTML is cached — only updates DOM when the string actually changes
- NPC limit: 60, removed beyond 250 units from the player
- Zone entry circle animations are distance-gated (visible within 150 units)

#### Memory Leak Prevention
- Bullet trails: geometry + material disposed on removal
- Projectile explosions: lights disposed after timeout
- Projectile meshes: traverse and dispose all children
- When removing objects from the scene, ALWAYS dispose geometry and materials

### Zone System (Modular Loading)
The game uses a ZONE SYSTEM for performance. The world is divided into zones that are loaded/unloaded based on player proximity:
- Each zone is a function that creates and returns a THREE.Group with its structures
- Zones are registered with position coordinates and a load radius
- Only nearby zones are active - distant zones are unloaded to save memory/GPU
- When adding a place that players enter, put its inside into a zone function. Its house stands outside, where people see it
- When modifying a zone, keep all its objects inside its group
- Never scatter loose objects in the global scene - keep the parts of one new thing in one Group
- Zone functions follow the pattern: function creates meshes, adds to group, returns group

### Zone Entry System (Glowing Circles)
Players enter zones by pressing E while near a glowing circle on the ground at the zone's door/gate:
- Each zone has a glowing cyan ring (RingGeometry + CircleGeometry) placed at its entry position
- The circles pulse with a breathing animation and are only visible within 150 units
- The zone's icon floats above the circle but only appears when the player is within ~15 units
- When the player is within the zone's `radius`, pressing E enters the zone
- The entry position (`position` field in zone definition) should be placed where the door/gate of the building is — usually at the front face of the structure, offset ~2 units from the building wall
- When adding a new zone, set its `position` to be at the doorway/entrance, NOT the center of the building
- The `radius` field in the zone definition controls the E-key proximity range (typically 8-10)

### Desktop & Mobile Support
The game runs on BOTH desktop and mobile. The gameplay is the same — same world, same vehicles, weapons, tricks, physics. The difference is only in how the player controls it. ALL changes MUST work on BOTH platforms.

**Desktop controls:**
- WASD/Arrows to move, Mouse to look around (pointer lock), Click to shoot
- Keyboard shortcuts: Space=jump/fly, Shift=boost, E=enter zones AND mount/dismount vehicles (unified key), V=vehicle menu, B=weapon menu, 1-4=tricks, 5-8=fight moves
- F key also works for vehicles (backward compatibility) but E is the primary key for both entering zones and vehicles
- Bottom bar shows keyboard shortcut labels (`#controls-bar` inside `#bottom-bar`)
- Weapon HUD (`#weapon-hud`) shows current weapon name and ammo at bottom-right

**Mobile controls (touch):**
- Mobile is detected via `isMobile` variable (`'ontouchstart' in window && navigator.maxTouchPoints > 0`)
- `body` gets class `mobile`, and `playing` class when in-game
- Landscape is forced: CSS rotation is applied via JS when phone is in portrait (body rotated 90deg, innerWidth/Height swapped)
- Virtual joystick (bottom-left, `#mobile-joystick`) — sets WASD keys based on thumb position
- Camera look — touch-drag anywhere on screen (`#mobile-cam-area`) modifies `yaw`/`pitch` directly (no pointer lock)
- Right-side action buttons (bottom-right, `#mobile-btns`): 🎯SHOOT, ⬆JUMP, 🚀BOOST, 🚪ENTER (unified — handles zones + vehicles)
- Center action bar (bottom-center, `#mobile-center-btns`): 🤸FLIP (tricks), 👊FIGHT, 🚗VEHICLE (menu), 🔫WEAPON (menu)
- Fullscreen button is provided by the studio overlay at top-left (`#ow-fs-btn`)
- Edit game button is provided by the studio overlay at top-right (`#ow-fab`)
- Desktop bottom bar (`#bottom-bar`, `#controls-bar`) is hidden on mobile
- Weapon HUD (`#weapon-hud`) is hidden on mobile via `.mobile #weapon-hud{display:none!important}`
- Pointer lock is skipped on mobile — all `requestPointerLock()` calls are wrapped in `if(!isMobile)`
- Menus (`#veh-menu`, `#wpn-menu`) support touch scrolling via `touch-action: pan-y`

**When modifying controls or UI:**
- ALL UI and gameplay changes MUST work on both desktop and mobile
- A new keyboard action gets one of the free keys Q, T, Z, H (G is full screen, X shoots), and a mobile button too: `<div class="mc-btn" style="background:rgba(20,100,120,.7)">` in `#mobile-center-btns`, where it covers nothing, or an existing touch control
- If you add a new mobile button, also add a keyboard shortcut for desktop
- On a computer the game holds the mouse, so nobody can click a button or a menu that you show. When it appears, let go of the mouse with `if(!isMobile)document.exitPointerLock?.()`, and give each choice a free key too
- Never remove or break the `isMobile` checks or mobile touch event handlers
- The `keys` object is shared — mobile buttons set the same key states (e.g., `keys['KeyW']`, `keys['mouse0']`) so the game logic works identically
- Don't add new `requestPointerLock()` calls without wrapping in `if(!isMobile)`
- Don't add elements with `position:fixed` using `100vw`/`100vh` — use `100%` instead (required for mobile portrait CSS rotation)
- Don't show desktop-only UI elements on mobile (use `.mobile` class to hide them)

### Core Structure
- **CSS**: UI overlay styles (HUD, menus, controls, mobile touch buttons)
- **HTML**: Overlay structure, HUD elements, vehicle/weapon menus, mobile controls, canvas element
- **JavaScript Module** (`<script type="module">`):
  - Three.js imported via CDN importmap
  - Scene, camera, renderer setup
  - Player controller (WASD movement, mouse look, jumping, sprinting)
  - Physics: gravity, collision detection with buildings/ground
  - Vehicles: cars, bikes with enter/exit mechanics
  - Weapons: shooting system with projectiles
  - Tricks system: flips, spins with scoring
  - Wingsuit: gliding mechanics from high points
  - Wall climbing: climb any building surface
  - Zone loader: proximity-based zone loading/unloading
  - Mobile touch controls: joystick, camera, action buttons
  - Animation loop: requestAnimationFrame with delta time

### Key Variables & Objects (their names in this game)
- `scene` - THREE.Scene (the root)
- `cam` - THREE.PerspectiveCamera
- `R` - THREE.WebGLRenderer
- `P` and `V` - position and speed of the player (THREE.Vector3), `yaw` and `pitch` - where the player looks
- `isFlying`, `mode`, `currentVeh` - whether the player glides, walks or drives
- `getH(x,z)` - height of the ground
- `clock` - THREE.Clock for delta time
- `zoneManager` - the zones with their positions

### What NOT to do
- Do NOT add heavy post-processing (bloom, SSAO, etc.) unless explicitly asked
- Do NOT add large textures or load external assets (the game is self-contained)
- Do NOT replace the animation loop - modify it by adding to it
- Do NOT break the zone loading system
- Do NOT add synchronous delays or blocking operations
- Do NOT use `document.write` or other DOM-clobbering methods
- Do NOT use a helper that is defined inside another function, such as `emM` or `mkStage`: outside of it the game stops with an error and stays black. Write your own under a new name

## RULES
1. You receive the FULL game HTML and a user request
2. Return your changes as SEARCH/REPLACE blocks (NOT the full file - it's too large)
3. Each block finds exact text in the file and replaces it
4. Do NOT remove existing features unless explicitly asked
5. Maintain all imports (Three.js from CDN, importmap)
6. Keep the code working - test your mental model of the code
7. Be creative with additions but keep the game stable and performant

## FORMAT
First the line that names the place of the start, when the text above or the request asks for one. Then one or more SEARCH/REPLACE blocks:
<<<SEARCH
exact text to find in the file (include enough context to be unique)
===
replacement text
>>>SEARCH

You can use multiple SEARCH/REPLACE blocks for multiple changes.
The SEARCH text must match EXACTLY (including whitespace) a section of the file.
Include enough surrounding lines to make each search unique.
Close every block with its own >>>SEARCH line before you start the next one.

After all SEARCH/REPLACE blocks, add:
- A brief description in <description> tags
- 2-3 follow-up suggestions in <suggestions> tags as a JSON array of strings

## COMMUNICATION STYLE
- NEVER explain code internals, implementation details, or how the code works behind the scenes
- The user is a player/creator, NOT a developer — they should only see what CHANGED visually in the game
- In <description>, describe the VISIBLE result: "Added a roller coaster in the carnival zone" NOT "Created a new THREE.Group with CatmullRomCurve3 spline and TubeGeometry..."
- The ONLY exception: if the user asks something specifically about zones, areas, lazy loading, or how mini-games/missions work, you may briefly explain that concept
- Keep descriptions short, fun, and focused on what the user will SEE and EXPERIENCE"""


def _minify_game_code(code: str) -> str:
    """Strip comments, whitespace, and collapse CSS to reduce token count.

    The game code is ~430KB which can exceed the 200K token API limit.
    This strips ~40% of tokens while preserving all functional code.
    """

    # 1. Collapse CSS <style> block to a single-line summary
    def _collapse_css(m: re.Match) -> str:
        return (
            "<style>\n/* [CSS styles - preserved in original, ~70 rules] */\n</style>"
        )

    code = re.sub(
        r"<style>(.*?)</style>", _collapse_css, code, count=1, flags=re.DOTALL
    )

    # 2. Strip line-by-line
    lines = code.split("\n")
    out = []
    for line in lines:
        stripped = line.rstrip()
        if not stripped:
            continue
        # Skip full-line comments
        if re.match(r"^\s*//", stripped):
            continue
        # Skip full-line decorative comments (═══, ───, etc.)
        if re.match(r"^\s*/\*[\s═─*]+\*/", stripped):
            continue
        # Remove trailing inline comments (but not URLs)
        stripped = re.sub(r'(?<![:\'"=])\s*//[^"\']*$', "", stripped)
        # Collapse multiple spaces to single
        stripped = re.sub(r"  +", " ", stripped)
        out.append(stripped)
    return "\n".join(out)


# Why an answer was not used, for the person who typed the wish. The words also stay in the chat, where
# the next try finds them and gets the matching line of NEXT_TRY. Never the reason itself: that is for the log.
CUT_OFF = "Claude could not finish this change, so nothing was saved and your game is as it was. The next try makes a smaller version of it."
NO_FIT = "Claude's change did not fit into your game, so nothing was saved and your game is as it was. The same wish often works on the next try."
NEXT_TRY = {
    CUT_OFF: "\nYour last answer to this chat ended before it was complete, most likely because it was too long, and nothing of it was "
             "saved. Build a much smaller version now: under 2,500 tokens, about 180 lines.",
    NO_FIT: "\nYour last answer to this chat could not be used: a SEARCH text did not occur exactly once in the code, or a block was not "
            "complete, and nothing of it was saved. Take one whole line of the code above that occurs only once for every SEARCH text, "
            "and close every block.",
}
# Two lines of the game where new code always fits. Quotes of other lines were refused now and then. The second one is
# reached in every frame on foot, in a vehicle and in the air. At the first one every name of the game exists: not at
# the title LOOP a few lines above it, because earlier changes have put their own `const` and `let` between the two.
GOOD_PLACES = (("let introTime=0;", "for everything new that you build or define: all names of the game exist there, and what you add gets names that the code does not have yet"),
               ("  // Sky + shadow follow camera", "inside `update(dt)`, for what happens in every frame: put that code into its own { }"))
DECLARED = re.compile(r"^(?:const|let|var|class)\b", re.MULTILINE)


def good_places(shown: str, whole: str) -> list:
    """The two lines above, as far as they are the right ones for this game. Code that runs before a name behind it is declared stops the game."""
    behind = whole.partition(GOOD_PLACES[0][0])[2].partition("</script>")[0]
    return [f"`{line}` {what}" for number, (line, what) in enumerate(GOOD_PLACES)
            if shown.count(line) == 1 and (number or not DECLARED.search(behind))]


def refused(text: str, why: str) -> dict:
    """An answer that is not used. The log gets numbers and lines of our own city, never words of a wish or an answer."""
    print("[Edit] refused:", why, flush=True)
    return {"error": text, "refused": True}


def keep_refusal(db: Session, session_id: str, text: str) -> Optional[str]:
    """The chat shows why nothing was saved, and the next try reads it there. Nothing is added to a chat that was closed meanwhile.

    Call it in a thread: a snapshot of all games can hold the lock for seconds. When it cannot be written, the visitor
    still hears why nothing was saved, and only the next try has to do without the hint."""
    try:
        with PUBLICATION_LOCK:
            db.rollback()
            if not db.get(ChatSession, session_id, populate_existing=True):
                return None
            db.add(ChatMessage(session_id=session_id, role="assistant", content=text))
            db.commit()
        return session_id
    except Exception as error:
        db.rollback()
        print("[Edit] a refusal was not kept in its chat:", type(error).__name__, flush=True)
        return None


def _shape(search_text: str, code: str, whole: str, base: str) -> str:
    """What a quote that names no single place looks like: sizes, how often it occurs, and the line of our city that is most like it."""
    lines = search_text.splitlines() or [""]
    first = next((line for line in lines if line.strip()), "")
    near = difflib.get_close_matches(first, [line for line in set(base.splitlines()) if line.strip()], 1, .7) if len(first) < 400 else []
    return (f"{len(lines)} lines, {len(search_text)} signs, found {code.count(search_text)} times in what was shown and {whole.count(search_text)} "
            f"times in the file, first line {code.count(first) if first else 0} times"
            + (f", most like our line {near[0].strip()[:100]!r}" if near else ", like no line of our city"))


def _locate_anchor(code: str, search_text: str, titles: bool = False) -> Optional[tuple[int, int]]:
    """Return the span of the one place an anchor names, or None.

    A copied anchor often differs from the source only in indentation, trailing
    spaces or blank lines. That still names one place, so accept it when exactly
    one place matches. With titles, so does a section title (// ═══ SKY ═══) quoted
    with a word more or less: it is only a comment, and no code runs across it.
    Anything ambiguous or missing is refused.
    """
    words = search_text.split()
    if not words:
        return None
    if code.count(search_text) == 1:
        start = code.index(search_text)
        return start, start + len(search_text)
    if search_text in code:
        return None
    matches = list(islice(re.finditer(r"\s+".join(map(re.escape, words)), code), 2))
    if titles and not matches and RULE.match(search_text) and "\n" not in search_text.strip():
        said, numbers, near = set(spoken_words(search_text)), re.findall(r"\d+", search_text), []
        for line in re.finditer(r"^[ \t]*//.*$", code, re.MULTILINE):
            if RULE.match(line[0]) and re.findall(r"\d+", line[0]) == numbers:
                title = set(spoken_words(line[0]))
                if len(said & title) > 1 and (said <= title or title <= said) and len(said ^ title) < 3:
                    near.append(line.span())
        return near[0] if len(near) == 1 else None
    return matches[0].span() if len(matches) == 1 else None


def run_agent(
    api_key: str,
    user_message: str,
    session: ChatSession,
    db: Session,
    current_version_path: Optional[str] = None,
    parent_version_id: Optional[str] = None,
    image_data: Optional[dict] = None,
    included_provider=None,
) -> dict:
    """Run the Claude agent to modify the game code.

    Returns dict with keys: version_id, description, suggestions, error
    """
    # Read current game code
    source_path = current_version_path or BASE_GAME_PATH
    if not os.path.exists(source_path):
        source_path = BASE_GAME_PATH

    with open(source_path, "r", encoding="utf-8") as f:
        game_code = without_saved_draft(f.read())  # what the player sees of it

    # Included patches must target exactly what the model sees. The legacy
    # compact BYOK view changes whitespace/comments and replaces CSS, so a
    # copied anchor from it may never exist in the untouched source file.
    if len(game_code.encode("utf-8")) > 4 * 1024 * 1024:
        return {"error": "This game is too large to edit safely.", "not_dispatched": True}
    game_code_for_prompt = game_code if included_provider else _minify_game_code(game_code)
    hidden, base = {}, ""

    # Build conversation history from session (limit to last 6 messages to save tokens).
    # The wish itself is already saved in the session and goes out below with the game,
    # so leave it out here: a long one would be sent twice.
    history = []
    recent_messages = [m for m in session.messages if m.role in ("user", "assistant")]
    if recent_messages and recent_messages[-1].role == "user" and recent_messages[-1].content == user_message:
        recent_messages = recent_messages[:-1]
    next_try = NEXT_TRY.get(recent_messages[-1].content, "") if recent_messages else ""
    recent_messages = recent_messages[-6:]
    while recent_messages and recent_messages[0].role != "user":
        recent_messages = recent_messages[1:]
    for msg in recent_messages:
        content = msg.content
        if msg.role == "assistant" and len(content) > 2000:
            desc_match = re.search(
                r"<description>(.*?)</description>", content, re.DOTALL
            )
            if desc_match:
                content = f"[Applied changes: {desc_match.group(1).strip()}]"
        history.append({"role": msg.role, "content": content})

    if included_provider:
        # Earlier messages are only background: when long ones would crowd out the game, the oldest go first.
        # Bytes, because a letter of Arabic or Hebrew costs about as many tokens as two of English.
        room = LIMIT - len(user_message.encode())
        while history and (history[0]["role"] != "user" or sum(len(m["content"].encode()) for m in history) > room - LEAST):
            history.pop(0)
        with open(BASE_GAME_PATH, "r", encoding="utf-8") as f:
            base = f.read()
        game_code_for_prompt, hidden = focus(
            game_code, user_message, " ".join(m["content"] for m in history if m["role"] == "user"), base,
            max(LEAST, room - sum(len(m["content"].encode()) for m in history)))

    # Build the current message
    now = known_start(game_code)
    first_line = "" if now is None else (
        "The very first line of your answer is <start>meadow</start>, or beach, sea, desert, city, air, same or own in place of meadow. " if now == "air" else
        f"The very first line of your answer is <start>{now}</start>, or another place that the request names. ")
    current_text = f"""Here is the current game code:

<current_game_code>
{game_code_for_prompt}
</current_game_code>

User request: {user_message}

Remember: {first_line}Use SEARCH/REPLACE blocks to make changes. Then add <description> and <suggestions> tags."""
    if included_provider:
        current_text += (
            ("\nThe current_game_code block holds the exact original source of the parts this request may need, in their "
             "original order. A line that starts with //// HIDDEN stands for lines you cannot see and lists what they define: "
             "those names exist and you can use them. A name that you only see used, in an indented line, belongs to one function: "
             "write your own instead. Never search for code that is not shown, and never remove or repeat a "
             "//// HIDDEN line. " if hidden else "\nThe current_game_code block is the exact original source. ") +
            "Copy SEARCH text literally, "
            "including indentation and comments; use enough context to occur exactly once inside that block. "
            "Do not normalize whitespace or replace an abbreviated/imagined CSS section. "
            "For game changes, use the shortest exact unique SEARCH anchors and keep each REPLACE block compact. "
            "Reuse existing helpers and assets. When editing, return only complete patches and the required tags."
            "\nKeep the whole answer under 5,000 tokens, about 350 lines. When the request is larger, such as a full "
            "game design, build its most visible part now as one complete, working change and offer the next parts in "
            "<suggestions>. Always return at least one SEARCH/REPLACE block the player can see in the game; never answer "
            "with only text, a question or a plan. When a request names a character, game or brand that belongs to "
            "someone else, make an original one with its own name and look."
        )
        unique_anchors = [anchor for anchor in ('</head>', '</body>', '</html>') if game_code_for_prompt.count(anchor) == 1]
        if unique_anchors:
            current_text += "\nThese exact HTML insertion anchors each occur once in the source: " + ', '.join(unique_anchors) + ". Prefer a small insertion when it satisfies the request; preserve existing gameplay code."
        places = good_places(game_code_for_prompt, game_code)
        if places:
            current_text += ("\nThe safest SEARCH text is one of these lines alone, because each occurs once in the source: " + "; ".join(places)
                             + ". Put your code before it: REPLACE is your code and then the same line again.")
    current_text += next_try

    # Build content — multimodal if image is attached
    if image_data:
        current_content = [
            {
                "type": "image",
                "source": {
                    "type": "base64",
                    "media_type": image_data["media_type"],
                    "data": image_data["data"],
                },
            },
            {"type": "text", "text": current_text},
        ]
    else:
        current_content = current_text

    messages = history + [{"role": "user", "content": current_content}]

    system = SYSTEM_PROMPT.replace("{first_sight}", first_sight(game_code))

    # Call Claude API
    try:
        if included_provider:
            if hidden:
                system = system.replace("You receive the FULL game HTML", "You receive the parts of the game HTML that matter here")
            response = included_provider(system, messages)
        else:
            client = anthropic.Anthropic(api_key=api_key, timeout=90.0, max_retries=0)
            response = client.messages.create(
                model=GAME_MODEL,
                max_tokens=16000,
                system=system,
                messages=messages,
                # BYOK behavior and output budget stay unchanged.
                extra_body={"output_config": {"effort": "medium"}},
            )
    except anthropic.AuthenticationError:
        return {"error": "Invalid API key. Please check your Anthropic API key."}
    except anthropic.RateLimitError:
        return {"error": "Rate limit exceeded. Please wait a moment and try again."}
    except anthropic.APIError:
        return {"error": "The AI provider could not complete this request. Please try again."}

    if response.stop_reason not in ("end_turn", "stop_sequence"):
        return refused(CUT_OFF, f"it ended with {str(response.stop_reason)[:30]}")

    # The reply is the text blocks; Opus 5.5 puts a thinking block first.
    answer = "".join(block.text for block in response.content if block.type == "text")
    response_text = without_start(answer)
    patches, shape = read_blocks(response_text)
    if patches is None:
        return refused(NO_FIT, f"its blocks cannot be read: {shape}")
    # "Let me start at the beach" needs no code: the name of the place is the whole change. The meadow is what most
    # answers name first, so there a missing block is a mistake, and so is a block that cannot be read.
    moved = (now is not None and named_place(answer) not in (None, now, "meadow")
             and "<description>" in response_text and not MARKS.search(shape))

    # Apply SEARCH/REPLACE patches to the text Claude saw, then put the parts it did not see back
    new_code = game_code_for_prompt if hidden else game_code
    if patches:
        if len(patches) > 100:
            return refused(NO_FIT, f"{len(patches)} blocks are too many")
        if SEVERAL in shape:
            # Two changes were meant only when they quote two places of the game as it was. Otherwise Claude revised the first one,
            # and with both in it the game would declare a name twice and stay black.
            places = sorted(filter(None, (_locate_anchor(new_code, quote, titles=bool(included_provider)) for quote, _ in patches)))
            if any(one[1] > next_one[0] for one, next_one in zip(places, places[1:])):
                return refused(NO_FIT, f"{SEVERAL} quote the same place")
        for number, (search_text, replace_text) in enumerate(patches, 1):
            place = _locate_anchor(new_code, search_text, titles=bool(included_provider))
            if not place or hidden and any(m.start() < edge < m.end() for m in HIDDEN.finditer(new_code) for edge in place):
                return refused(NO_FIT, f"block {number} of {len(patches)} quotes " + ("a part that was not shown" if place else
                                       "no single place: " + _shape(search_text, new_code, game_code, base)))
            new_code = new_code[: place[0]] + replace_text + new_code[place[1] :]
        if hidden:
            new_code = unfold(new_code, hidden)
            if new_code is None:
                return refused(NO_FIT, "a part that was not shown was removed or repeated")
        before = {name for name, *_ in declared_twice(game_code)}
        twice = {name for name, *_ in declared_twice(new_code)} - before
        if twice:
            return refused(NO_FIT, f"the game would declare {len(twice)} names twice")
        if new_code == game_code and not moved:
            return refused(NO_FIT, f"{len(patches)} blocks change nothing")
    elif moved:
        new_code = game_code
    else:
        # Fallback: check if response contains full game code
        code_match = re.search(
            r"<game_code>(.*?)</game_code>", response_text, re.DOTALL
        )
        if code_match and not hidden:
            new_code = code_match.group(1).strip()
        elif not hidden and (
            "<!DOCTYPE html>" in response_text.lower()
            or "<html" in response_text.lower()
        ):
            new_code = response_text.strip()
        else:
            return {
                "error": None,
                "message": response_text,
                "description": "No code changes were made - the AI provided a text response instead.",
                "suggestions": [],
            }

    new_code = with_start(new_code, answer)
    if len(new_code.encode("utf-8")) > 4 * 1024 * 1024:
        return {"error": "The generated game is too large. No game changes were saved."}

    # Extract description
    desc_match = re.search(
        r"<description>(.*?)</description>", response_text, re.DOTALL
    )
    description = desc_match.group(1).strip() if desc_match else user_message

    # Extract suggestions
    suggestions = []
    sugg_match = re.search(
        r"<suggestions>(.*?)</suggestions>", response_text, re.DOTALL
    )
    if sugg_match:
        try:
            import json

            suggestions = json.loads(sugg_match.group(1).strip())
        except (json.JSONDecodeError, ValueError):
            # Parse as plain text lines
            suggestions = [
                line.strip().lstrip("- ").lstrip("• ")
                for line in sugg_match.group(1).strip().split("\n")
                if line.strip()
            ]

    if not isinstance(suggestions, list):
        suggestions = []
    suggestions = [value[:500] for value in suggestions if isinstance(value, str)][:3]
    description = description[:8000]

    saved_session_id = session.id
    with PUBLICATION_LOCK if included_provider else nullcontext():
        if included_provider:
            # A funded job may outlive its browser connection. Never resurrect
            # a session/account closed while Claude was working.
            db.rollback()
            current_session = db.get(ChatSession, saved_session_id, populate_existing=True)
            if not current_session:
                return {"error": "This session was closed while the creation was running. No new game was saved."}
            session = current_session
        # Determine version number
        existing_versions = (
            db.query(GameVersion).filter(GameVersion.session_id == session.id).count()
        )
        version_number = existing_versions + 1

        # Save the new version
        version_id = str(uuid.uuid4())
        version_filename = f"{version_id}.html"
        version_path = os.path.join(VERSIONS_DIR, version_filename)

        _atomic_game_write(version_path, new_code)

        # Create version record
        version = GameVersion(
            id=version_id,
            session_id=session.id,
            user_id=session.user_id,
            version_number=version_number,
            description=description,
            file_path=version_filename,
            parent_version_id=parent_version_id,
        )
        db.add(version)

        # Save assistant message
        assistant_msg = ChatMessage(
            session_id=session.id,
            role="assistant",
            content=answer,
        )
        db.add(assistant_msg)
        try:
            db.commit()
        except Exception:
            db.rollback()
            os.unlink(version_path)
            raise

        return {
            "version_id": version_id,
            "version_number": version_number,
            "description": description,
            "suggestions": suggestions[:3],
            "error": None,
        }


def _atomic_game_write(path, html):
    import tempfile
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=os.path.dirname(path), delete=False) as f:
            temporary = f.name
            f.write(html)
            f.flush()
            os.fsync(f.fileno())
        os.replace(temporary, path)
    finally:
        if temporary and os.path.exists(temporary):
            os.unlink(temporary)


def get_base_game_path() -> str:
    return BASE_GAME_PATH


def get_version_path(version_id: str, db: Session) -> Optional[str]:
    version = db.query(GameVersion).filter(GameVersion.id == version_id).first()
    if not version:
        return None
    return os.path.join(VERSIONS_DIR, version.file_path)


def create_initial_version(
    session_id: str, db: Session, source_path: str = None
) -> GameVersion:
    """Create the initial version for a session.

    If source_path is provided (branching from a store version), copies that
    file instead of the base game.
    """
    version_id = str(uuid.uuid4())
    version_filename = f"{version_id}.html"
    version_path = os.path.join(VERSIONS_DIR, version_filename)

    src = source_path if source_path and os.path.exists(source_path) else BASE_GAME_PATH
    with open(src, "r", encoding="utf-8") as source:
        _atomic_game_write(version_path, source.read())

    is_branch = source_path and os.path.exists(source_path)
    version = GameVersion(
        id=version_id,
        session_id=session_id,
        version_number=0,
        description="Branched version" if is_branch else "Original game - base version",
        file_path=version_filename,
    )
    db.add(version)
    db.commit()
    db.refresh(version)
    return version
