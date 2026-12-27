"""The parts of a game that one included edit needs to see.

A whole game is about 400,000 tokens. An edit reads every section title, the code most changes touch and
the sections its request is about: under 100,000 tokens, where the model costs a fifth per token. A part
that is not shown leaves one numbered line behind. Claude edits this shorter text, and unfold() puts the
parts back, so an anchor only has to be unique in what Claude saw.
"""
import math
import re
from collections import Counter

LIMIT = 155_000  # characters, request and history included; about 1.83 of them make a token
LEAST = 100_000  # of them always belong to the game, also next to a very long request
LONGEST = 90     # lines; a longer section is split where a new function or class starts
BUILT = 30_000   # characters of what earlier edits built that every edit sees, so that nothing new lands on top of it
# Every pattern here runs over text that a visitor or a model wrote: none may go back over a long run of blanks.
RULE = re.compile(r'^\s*//\s*[=═─*-]{3,}\s*((?:.*[^\s=═─*-])?)')
NAME = re.compile(r'^(?:async\s+)?(?:function\*?|class|const|let|var)\s+([A-Za-z_$][\w$]*)')
SELECTOR = re.compile(r'[#.][A-Za-z][\w-]*')
WORD = re.compile(r'[A-Z]{2,}(?=s?(?![a-z]))|[A-Z]?[a-z]+|[A-Z]+(?![a-z])')
MARK = '//// HIDDEN '
HIDDEN = re.compile(r'^[ \t]*//// HIDDEN (\d+)\b.*$', re.MULTILINE)

# Sections nearly every change reads or extends.
ALWAYS = {'PAGE HEAD', 'PAGE', 'IMPORTS', 'UTILS', 'CONSTANTS', 'PHYSICS TUNING', 'STATE', 'RENDERER', 'SKY', 'LIGHTING', 'TERRAIN', 'COLLISION',
          'VEHICLE DEFINITIONS', 'SPAWN VEHICLES', 'NPC SPAWNS', 'GAME UPDATE', 'WALKING', 'CAMERA', 'INPUT', 'HUD', 'LOOP',
          'CHARACTER', 'PARTICLES', 'ZIPLINE NETWORK RIDE'}
# A wish with one of these words is about the page around the game: the whole stylesheet comes along.
SCREEN = set('''bar button counter css display font hud icon interface joystick label menu message minimap overlay panel phone popup
score screen text timer title'''.split())
COMMON = set('''the and are but can could does for from game games give has have into its just let like make makes more not one
open other our out over please put should some than that their them then there these they this too use very want was what when
where which will with world would you your add adds added also all any about after again around because been before being big
bigger change changed create every first get good great here how look looks lot lots made many much need needs now only real
really same see show small something sure take thing things through time under way well while who why const var function return
new null true false else break case typeof void'''.split())
# What people call things, and what the code calls them.
MEANS = {name: code.split() for names, code in (
    ('night day dark sunset sunrise evening morning', 'sky sun light fog'), ('moon star galaxy', 'sky sun'),
    ('weather rain storm lightning wind', 'sky fog cloud'), ('snow winter ice', 'sky fog terrain ski'), ('space planet', 'sky fog'),
    ('color colour', 'material'), ('enemy zombie monster boss villain', 'npc alien damage health'), ('police cop', 'npc vehicle'),
    ('people person friend', 'npc character'), ('dinosaur dragon animal dog cat bird lion', 'npc'), ('horse', 'npc vehicle'),
    ('gun shoot shooting laser rocket', 'weapon hitscan projectile'), ('sword fight punch', 'weapon fight'), ('bomb', 'weapon explosion'),
    ('kill die death', 'damage weapon health'), ('ocean sea island', 'water beach'), ('swim underwater fish shark', 'water'),
    ('boat ship submarine', 'water vehicle'), ('house home skyscraper tower castle', 'building'), ('city town village', 'building ground'),
    ('plane airplane helicopter jet', 'vehicle wingsuit'), ('fly flying jetpack wing', 'wingsuit'), ('jump', 'physics walking'),
    ('car bike motorcycle truck bus drive driving', 'vehicle'), ('tank', 'vehicle weapon'), ('race racing', 'vehicle track zone'),
    ('traffic', 'vehicle npc'), ('road street highway', 'ground street'), ('fast faster speed slow slower', 'physics speed'),
    ('gravity', 'physics'), ('skin player girl boy man woman clothes hat outfit hero', 'character'), ('score point', 'trick hud'),
    ('coin money level collect', 'hud score'), ('mission quest minigame match', 'zone hud'), ('map minimap', 'hud minimap'),
    ('health', 'damage hud'), ('button text screen', 'hud'), ('menu', 'hud menu'), ('phone touch', 'mobile'), ('music sound', 'audio sound'),
    ('tree forest jungle', 'nature pine oak'), ('mountain hill', 'terrain'), ('football soccer', 'soccer stadium'), ('skate', 'ramp skatepark'),
) for name in names.split()}


def spoken_words(text):
    found = []
    for word in map(str.lower, WORD.findall(text)):
        if len(word) > 4 and word.endswith('ies') and word not in ('zombies', 'movies', 'cookies'):
            word = word[:-3] + 'y'
        elif len(word) > 4 and word.endswith(('ches', 'shes', 'sses', 'xes')):
            word = word[:-2]
        elif len(word) > 3 and word.endswith('s') and not word.endswith('ss'):
            word = word[:-1]
        if len(word) > 2 and word not in COMMON:
            found.append(word)
    return found


def _parts(lines):
    """(first line, line after the last, title) for every part of the file, in order and without gaps."""
    starts, script, number = [(0, 'PAGE HEAD')], False, 0
    while number < len(lines):
        line = lines[number]
        if not script:
            for sign, title in (('<style', 'STYLES'), ('</style>', 'PAGE'), ('<script type="module"', 'IMPORTS')):
                if sign in line:
                    starts.append((max(starts[-1][0], number + (title == 'PAGE')), title))
                    script = script or title == 'IMPORTS'
        rule = script and RULE.match(line)
        if rule and rule.group(1):
            starts.append((number, rule.group(1)))
        elif rule and number + 2 < len(lines) and lines[number + 1].lstrip().startswith('//') and RULE.match(lines[number + 2]):
            starts.append((number, lines[number + 1].strip('/ \t')))
            number += 2
        number += 1
    parts = []
    for (first, title), (last, _) in zip(starts, starts[1:] + [(len(lines), '')]):
        begin = first
        for n in range(first + 1, last):
            if n - begin >= LONGEST // 2 and last - begin > LONGEST and NAME.match(lines[n]):
                parts.append((begin, n, title))
                begin = n
        if last > begin:
            parts.append((begin, last, title))
    return parts


def focus(code, request, earlier='', base='', limit=LIMIT):
    """The text to show for a request, and what it leaves out: number -> (the line that stands for it, its code)."""
    if len(code) <= limit or HIDDEN.search(code):
        return code, {}
    lines = code.split('\n')
    parts = _parts(lines)
    texts = ['\n'.join(lines[a:b]) for a, b, _ in parts]
    titles = [Counter(spoken_words(title)) for _, _, title in parts]
    bags = [Counter(spoken_words(text)) + Counter({w: 6 * n for w, n in title.items()}) for text, title in zip(texts, titles)]
    seen_in = Counter(word for bag in bags for word in bag)
    mean = sum(map(len, texts)) / len(texts)

    wanted = {}
    for text, weight in ((earlier, .3), (request, 1)):  # BM25, with the code's own words for what people ask for
        for word in spoken_words(text):
            wanted[word] = weight
            for other in MEANS.get(word, ()):
                wanted[other] = max(wanted.get(other, 0), weight / 2)
    score = [0.0] * len(parts)
    for word, weight in wanted.items():
        rare = math.log(1 + (len(parts) - seen_in[word] + .5) / (seen_in[word] + .5))
        for i, bag in enumerate(bags):
            if bag[word]:
                score[i] += weight * rare * bag[word] * 2.2 / (bag[word] + 1.2 * (.25 + .75 * len(texts[i]) / mean))
    built = set()
    if base and base != code:
        original = set(base.split('\n'))
        added = []  # for each part the longest piece in a row that the base game does not have
        for a, b, _ in parts:
            piece = longest = 0
            for line in lines[a:b]:
                if line.strip() and line not in original:
                    piece += len(line)
                    longest = max(longest, piece)
                elif re.search(r'\w', line):
                    piece = 0
            added.append(longest)
        left = BUILT
        # One new line counts too, such as a ramp put somewhere. Not in a world from an older city, where many parts differ a little.
        least = 20 if sum(map(bool, added)) <= 20 else 200
        for i in sorted(range(len(parts)), key=lambda i: -added[i]):
            if added[i]:
                score[i] = 2 * score[i] + 1  # code that an earlier edit added: "make it bigger" is about that
            if added[i] >= least and len(texts[i]) <= left:
                built.add(i)
                left -= len(texts[i])

    # Title lines stay word for word, so something new can still be placed in front of any section.
    brief = []
    for i, (a, b, _) in enumerate(parts):
        rule = RULE.match(lines[a])
        head = 0 if not rule else 1 if rule.group(1) else 3
        names = [m.group(1) for m in map(NAME.match, lines[a + head:b]) if m]
        if '<style' in lines[a]:  # say that there is a stylesheet, and for what
            names = ['<style>', *dict.fromkeys(m.group(0) for m in map(SELECTOR.match, lines[a:b]) if m)]
        names = ', '.join(names[:16])
        brief.append((lines[a:a + head], f'{MARK}{i}: {b - a - head} lines' + (' with ' + names if names else ''), a + head))
    cost = ['\n'.join(head + [line]) for head, line, _ in brief]
    room = limit - sum(map(len, cost)) - len(cost)
    first = ALWAYS | {'STYLES'} if SCREEN & set(spoken_words(request)) else ALWAYS
    always = {i for i, (_, _, title) in enumerate(parts) if title.split(' (')[0] in first} | {len(parts) - 1}
    # Room that is left goes to the code most of the game leans on: for a wish in words this file does not know, that is all of it.
    uses = Counter(name for text in texts for name in set(re.findall(r'[A-Za-z_$][\w$]*', text)))
    lean = [sum(uses[m.group(1)] - 1 for m in map(NAME.match, lines[a:b]) if m) / (len(text) or 1) for (a, b, _), text in zip(parts, texts)]
    shown = set()
    for i in sorted(range(len(parts)), key=lambda i: (i not in always, i not in built, -score[i], -lean[i])):
        more = len(texts[i]) - len(cost[i])
        if more <= max(room, 0):
            shown.add(i)
            room -= more
    hidden = {i: (brief[i][1], '\n'.join(lines[brief[i][2]:b])) for i, (_, b, _) in enumerate(parts) if i not in shown and brief[i][2] < b}
    view = '\n'.join(texts[i] if i not in hidden else cost[i] for i in range(len(parts)))
    return (view, hidden) if unfold(view, hidden) == code else (code, {})


def unfold(text, hidden):
    """The whole game again. None when an edit lost, repeated, moved or wrote into a line that stands for a part."""
    found = [(int(m[1]), m[0].strip()) for m in HIDDEN.finditer(text)]
    if [number for number, _ in found] != sorted(hidden) or not all(hidden[number][0].startswith(line) for number, line in found):
        return None
    return HIDDEN.sub(lambda m: hidden[int(m[1])][1], text)
