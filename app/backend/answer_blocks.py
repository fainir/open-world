"""Takes an answer of the model apart: its blocks of code, and its shape for a log without words.

The model is asked for blocks in this form, then for <description> and <suggestions>:

    <<<SEARCH
    lines of the game
    ===
    the new code
    >>>SEARCH

The included AI answers without thinking first and slips in the lines around its code. In 168 saved answers (up to December
30, 2026) the end of a block had a second === in front of it five times, was missing three times and misspelt five times
(</>>>SEARCH, </<SEARCH, SEARCH), two answers left out the first line of later blocks, and two put the end of something in
front of it that nobody had opened (</description>, </parameter>). On January 1, 2027 one put two changes into one block, with
a === between them: quote, code, quote, code. Three more of that day were refused for a tag that ended in the new code and that
nobody had opened. Since December 28 every second answer begins with the description, so the code comes last, and then the model
probably ends the page as well, or the <current_game_code> that our instructions put around the game.
Two answers (November 18, 2026 and January 2, 2027) wrote the new code in one block and once more, a little shorter, in the next,
at the same place: with both in it the game declares every name twice, and no browser runs it.
Where a slip leaves only one reading, that one counts.
Otherwise the whole answer is refused: half a change is worse than none, because a game that calls what nobody built stays
black.
"""
import re
from collections import Counter
from typing import Optional

# What a line is, as one sign. The signs of all lines are the shape of an answer. R, E, F, ? and x are never read and never
# saved as code; they have signs of their own so that the log says which slip to learn next.
KINDS = tuple((sign, re.compile(pattern)) for sign, pattern in (
    (" ", r""),
    ("S", r"<{3,}[ \t]*SEARCH"),
    ("R", r"<{3,}[ \t]*REPLACE\b.*"),
    ("s", r">{3,}[ \t]*(?:SEARCH|REPLACE)\b.*|(?=.*[<>])[<>/]*[ \t]*(?:SEARCH|REPLACE)[ \t]*[<>/]*"),
    ("m", r"SEARCH|REPLACE"),  # a last line without its signs, or a button that says SEARCH
    ("=", r"={3,}"),
    ("T", r"<(?:description|suggestions)>.*"),
    ("E", r"[<>]{3,}[ \t]*END\b.*"),
    ("F", r"`{3,}\w*"),
    ("?", r"[<>]{3,}[ \t]*[A-Z]{3,}.*"),
    # No line of a game looks like this (none in 119 versions of ours and 373 pages, 5 rules inside of texts in 3,288 scripts):
    # signs alone, what is left of signs in front of a mark, a line of a patch or a heading, the words of a mark between signs.
    ("x", r"(?=[<>/=;]*(?:<<|>>|</|=>))[<>/=;]+|={1,2}|\*{2,}|-{3,}|\.{3}|->|[/\\#'\"-]"
          r"|(?:<<|```|@@|<\||={3,}[ \t]*[A-Z]).*"
          r"|(?!<!--|</?[a-z]+>)(?=[^\w\s]*[<>=\[])[^\w\s]*[ \t]*(?i:search|replace|end)[ \t]*[^\w\s'\"`]*"),
))
# A tag of the answer's own format or of a tool call. When it closes and stands alone on its line it is no part of the game.
FORMAT = r"(?:\w+:)?(?:description|suggestions|parameter|invoke|function_calls)"
ALONE = re.compile(rf"^[ \t]*</(?:{FORMAT}>)?[ \t]*$\n?", re.MULTILINE)
STRAY = re.compile(rf"</?{FORMAT}\b[^<>\n]*>")
TAG = re.compile(r"<(/?)([a-z][\w:-]*)", re.IGNORECASE)
# A line of nothing but ends: </body></html>.
ENDS = re.compile(r"[ \t]*(?:</[a-z][\w:-]*>[ \t]*)+", re.IGNORECASE)
# What ends a page or an answer. Everything else, like </div>, may be meant, because a line of the game has opened it.
CLOSING = frozenset("script style body html head current_game_code game_code code answer response output result thinking search replace"
                    " start description suggestions".split())
# What the log may name besides. Any other name could be a word of the wish.
KNOWN = CLOSING | frozenset("title div span p b i a g u em strong small h1 h2 h3 h4 pre section main header footer nav aside article ul ol"
                            " li table thead tbody tr td th button label form select option canvas svg text".split())
# Now and then a mark stands behind the last code of its line, also behind a tag: </body>>>>SEARCH. In </>>>SEARCH there is no code.
BEHIND_CODE = re.compile(r"(?:(?<=[^\s<>])|(?<=[\w\"'/]>))(?<!</)(?<!</>)[ \t]*"
                         r"(?=<<<SEARCH[ \t]*\n|>>>(?:SEARCH|REPLACE)\b|<(?:description|suggestions)>)")
# A block in the signs of its lines. Behind another block its first line may be missing, then it must have new code. Empty lines
# around a quote do not belong to it: they would pull up the line of the game that stands next to it, sometimes into a comment.
BLOCK = re.compile(r"(?:S|(?<=s)(?= *\.[ .]*= *\.)) *(?P<quote>\.(?:[ .]*\.)?) *=(?! *m)(?P<code>[ .m]*?)"
                   r"(?P<end>(?:[=m] *){0,2}s|(?:[=m] *){1,2}(?=[ST]|\Z)|(?<! )(?= *(?:[ST]|\Z)))")
# Several changes in one block: its rules make pairs, and every second one ends a change. Two or four rules make no pairs, so
# nobody knows what they part. Who puts the changes into the game has to look whether they quote different places (SEVERAL).
PACKED = re.compile(r"S *\.[ .]*=(?: *\.[ .]*= *\.[ .]*=)+ *\.[ .]*s")
SEVERAL = "several changes in one block"
# What belongs to no block although it looks like a part of one. A === in front of a block or of the description does not.
LEFT_OVER = re.compile(r"S|= *\.|\. *(?:= *)?[sm]")
MARKS = re.compile(r"[^ .Tx]")
# How a quoted line begins: "let introTime=", "scene.fog=", "// SKY". What replaces it begins the same way.
BEGINNING = re.compile(r"\W*(?:(?:const|let|var|function|class|async)\s+)*[\w$.]*\s*\W?")
# What may stand only once in a script. A module also refuses a second function of the same name.
DECLARATION = re.compile(r"^(?:async )?(?:const|let|class|function\*?)\s+([A-Za-z_$][\w$]*)", re.MULTILINE)
SCOPE = re.compile(DECLARATION.pattern + r"|[{}]|</script", re.MULTILINE)
SENTENCE = re.compile(r"[A-Z][\w']*,? [a-z']+,? [a-z']+ ")  # "Now the loop calls fly(dt)"


def without_stray_ends(text: str) -> str:
    """Also for games saved before December 30, 2026: with such a line in it no browser can read their script. They lose it
    while they are sent, the stored file never changes."""
    return ALONE.sub("", text)


def declared_twice(text: str) -> list:
    """Names that are declared twice in one scope, as (name, place, place again): no browser runs such a script.
    Only declarations at the start of a line count. Two functions may each have such a line of their own."""
    scopes, twice = [{}], []
    for sign in SCOPE.finditer(text):
        if sign[1]:
            if sign[1] in scopes[-1]:
                twice.append((sign[1], scopes[-1][sign[1]], sign.start()))
            scopes[-1][sign[1]] = sign.start()
        elif sign[0] == "{":
            scopes.append({})
        elif sign[0] != "}":
            scopes = [{}]
        elif len(scopes) > 1:
            scopes.pop()
    return twice


def without_drafts(blocks: list) -> list:
    """Only the last version of a change that the answer wrote twice: the same quote, and every new name declared again."""
    last, kept = {}, []
    for quote, code in reversed(blocks):
        place, new = " ".join(quote.split()), set(DECLARATION.findall(code)) - set(DECLARATION.findall(quote))
        if not new or not new <= last.get(place, set()):
            kept.append((quote, code))
            last.setdefault(place, new)
    return kept[::-1]


def without_saved_draft(text: str) -> str:
    """The same for games saved before January 2, 2027: the draft goes when all that it declares comes again right behind it.
    They lose it while they are sent, the stored file never changes."""
    twice = declared_twice(text)
    if not twice:
        return text
    start, end = min((first, again) for _, first, again in twice)
    draft = text[start:end]
    again = {name for name, first, _ in twice if start <= first < end}
    rest = text[:start] + text[end:]
    return rest if set(DECLARATION.findall(draft)) <= again and balanced("", draft) and not declared_twice(rest) else text


def complete(quote: str, code: str) -> bool:
    """Whether code without a last line is all there: no bracket is left open, and no sentence stands behind it."""
    end = code.rstrip().rsplit("\n", 1)[-1].strip()
    whole = end in map(str.strip, quote.split("\n")) or end[-1:] in tuple(";,({}[]>") or end[-1:] == ")" and re.search(r"\w\(", end)
    return (not end or bool(whole) and not SENTENCE.match(end)) and balanced(quote, code)


def balanced(quote: str, code: str) -> bool:
    return all(code.count(a) - code.count(b) == quote.count(a) - quote.count(b) for a, b in ("()", "{}", "[]"))


def comes_back(quote: str, code: str) -> bool:
    """Whether every quoted line stands in the new code again, at least in its beginning. If not, the answer may have broken off."""
    code, quoted = "".join(code.split()), quote.split("\n")
    return len(quoted) < 100 and all("".join(BEGINNING.match(line)[0].split()) in code for line in quoted)


def closes(text: str) -> dict:
    """How many times more often each tag ends than it begins."""
    count: dict = {}
    for end, name in TAG.findall(text):
        count[name.lower()] = count.get(name.lower(), 0) + (1 if end else -1)
    return count


def unopened(text: str) -> list:
    """The ends that stand behind no beginning of their own, as (name, place)."""
    begun, ends = Counter(), []
    for tag in TAG.finditer(text):
        name = tag[2].lower()
        if not tag[1]:
            begun[name] += 1
        elif begun[name]:
            begun[name] -= 1
        else:
            ends.append((name, tag.start()))
    return ends


def closing(text: str) -> Counter:
    return Counter(name for end, name in TAG.findall(text.lower()) if end and name in CLOSING)


def without_last_ends(quote: str, code: str, opened: set) -> str:
    """The new code without the end of the page or of the answer on its last lines: behind the quoted lines the game goes on and
    ends itself. opened: what a quote or a change leaves open, so its end may be meant."""
    rest, quoted, most = code.rstrip(), [name for name, _ in unopened(quote)], 8  # more than a page has
    ends = unopened(rest)
    while most and ends and ends[-1][1] == rest.rfind("</") and ENDS.fullmatch(rest.rpartition("\n")[2]):
        name = ends[-1][0]
        if name not in CLOSING or name in opened or [other for other, _ in ends].count(name) <= quoted.count(name):
            break
        rest, most = rest[: ends.pop()[1]].rstrip(), most - 1
    # Whoever ends the page may have ended its script further up. That one looks opened when a comment says "<script>", so it must
    # stand in the quote as well.
    whole = rest and not closing(rest) - closing(quote) and balanced(quote, rest) and not SENTENCE.match(rest.rpartition("\n")[2].strip())
    return rest if whole and most < 8 else code


def odd(quote: str, code: str) -> str:
    """What cannot be right in a block that looks complete. A sentence between the lines of the code stays unseen."""
    if STRAY.search(code):
        return "a tag of the answer in the code"
    # </answer>, or a </script> that would end the script of the game itself.
    before = closes(quote)
    over = {name for name, n in closes(code).items() if n > max(0, before.get(name, 0))}
    if over:
        return "a tag ends that nobody opened: " + ", ".join(
            f"{name if name in KNOWN else 'unknown'} in line {code.count(chr(10), 0, place) + 1} of {code.count(chr(10)) + 1}"
            for name, place in [end for end in unopened(code) if end[0] in over][-3:])
    # It would hide the rest of the game.
    return "a comment that never ends" if code.count("<!--") - code.count("-->") > max(0, quote.count("<!--") - quote.count("-->")) else ""


def unpacked(block: re.Match) -> str:
    parts = block[0].split("=")
    return "s".join("=".join(parts[n:n + 2]) for n in range(0, len(parts), 2))


def whole(quote: str, code: str) -> bool:
    """Whether a change stands on its own: a rule inside of a comment or a text, as around a title, would cut the code in two."""
    return complete(quote, code) and all(
        code.count(a) - code.count(b) == quote.count(a) - quote.count(b) for a, b in (("/*", "*/"), ("<!--", "-->"))
    ) and code.count("`") % 2 == quote.count("`") % 2


def read_blocks(text: str) -> tuple[Optional[list], str]:
    """The blocks of an answer as (quote, new code), or None when they cannot be read completely; and the shape of its lines."""
    lines = BEHIND_CODE.sub("\n", without_stray_ends(text)).split("\n")
    shape = "".join(next((sign for sign, line in KINDS if line.fullmatch(stripped)), ".") for stripped in map(str.strip, lines))
    short = re.sub(r"\.+", ".", shape.replace(" ", ""))[:300]
    packed = {number for block in PACKED.finditer(shape) for number in range(*block.span())}
    if packed:
        shape, short = PACKED.sub(unpacked, shape), f"{short}, {SEVERAL}"
    if re.search("[Ss]", shape) and LEFT_OVER.search(BLOCK.sub("B", shape)):
        return None, short
    found = [(block, *("\n".join(lines[slice(*block.span(part))]) for part in ("quote", "code"))) for block in BLOCK.finditer(shape)]
    opened = set()
    for _, quote, code in found:
        before, after = closes(quote), closes(code)
        opened.update(name for name in {*before, *after} if before.get(name, 0) < 0 or after.get(name, 0) < before.get(name, 0))
    blocks, inside = [], set()
    for block, quote, given in found:
        code = without_last_ends(quote, given, opened)
        if wrong := odd(quote, code):
            return None, f"{short}, {wrong}"
        if not block["end"]:
            # Nothing stands behind the last block when the description came first. Without a description the answer broke off.
            # An answer that ended the page behind its code did not break off in it.
            last = not shape[block.end():].strip()
            if code == given and not complete(quote, code) or last and not ("T" in shape and comes_back(quote, code)):
                return None, short
        if block.start() in packed and not whole(quote, code):
            return None, f"{short}, and one is not complete"
        inside.update(range(*block.span()))
        blocks.append((quote, code))
    # The last line of a block came one line too early when a quoted line stands behind it and not in the new code.
    outside = {line.strip() for number, line in enumerate(lines) if number not in inside}
    if any(line in outside and line not in code for quote, code in blocks for line in filter(None, map(str.strip, quote.split("\n")))):
        return None, f"{short}, a quoted line stands behind its block"
    # Two versions inside of one block are refused by whoever puts the changes into the game (SEVERAL).
    return blocks if packed else without_drafts(blocks), short
