"""Punisher filter: only Czech Punisher books written by Garth Ennis, shown under one full name each.

full_name(ad title) -> e.g. "Punisher MAX 4: Dole je nahoře, černá je bílá", or None = not wanted
(other writers, English editions, merchandise, and unclear ads that do not say which book it is).
full_name() of a full name returns the same name, so it is safe to apply it twice.
The Claude page (page/index.html, function punisher) has the same rules in JavaScript: change both together.
"""
import re
import unicodedata

# Books are recognised by these words (no diacritics, lower case). Titles checked on cbdb.cz and comicsdb.cz.
BOOKS = [
    ("kolebky do hrobu", "Punisher MAX: Od kolébky do hrobu"),
    ("na zacatku", "Punisher MAX 1: Na začátku"),
    ("irska kuchyn", "Punisher MAX 2: Irská kuchyně"),
    ("maticka rus", "Punisher MAX 3: Matička Rus"),
    ("dole je nahore", "Punisher MAX 4: Dole je nahoře, černá je bílá"),
    ("otrokar", "Punisher MAX 5: Otrokáři"),
    ("barracuda", "Punisher MAX 6: Barracuda"),
    ("muz z kamene", "Punisher MAX 7: Muž z kamene"),
    ("vdovy", "Punisher MAX 8: Vdovy"),
    ("dlouha chladna tma", "Punisher MAX 9: Dlouhá chladná tma"),
    ("valley forge", "Punisher MAX 10: Valley Forge, Valley Forge"),
    ("svet sovetu", "Punisher MAX: Svět sovětů"),
    ("ceta", "Punisher MAX: Četa"),
]
FRANK = "Punisher: Vítej zpátky, Franku"
MAX_BY_NUMBER = {int(m.group(1)): n for _, n in BOOKS if (m := re.match(r"Punisher MAX (\d+):", n))}

# English editions, omnibuses and things that are not comics
NOT_WANTED = re.compile(r"omnibus|\bohc\b|complete collection|marvel knights|\bvolume\b|\bvol\b|english|anglick|\bdvd\b|blu-?ray|"
                        r"figur|funko|\btric?k[oa]\b|mikina|serial|netflix|\bfilm|plakat|\bhra\b|\blego\b|hrnek")
# Punisher books by other writers. War Zone (Comicsové legendy 9) is by Chuck Dixon, although shops often credit Ennis.
OTHER_WRITERS = re.compile(r"war ?zone|\baaron\b|\bdixon\b|kingpin|bullseye|\bfrank\b(?! castle)|bez domova|vanoce na odstrel|"
                           r"nejmocnejsi hrdin|war journal|2099")
# Ads that name Steve Dillon (artist) or Jason Aaron are never wanted, whatever the book (2026-12-28)
EXCLUDED_NAMES = re.compile(r"\b(steve\s+dillon|dillon\s*,?\s*steve|jason\s+aaron|aaron\s*,?\s*jason)\b")
ROMAN = {"i": 1, "ii": 2, "iii": 3, "iv": 4}
NUM = r"(\d{1,2}|iv|i{1,3})"
VOLUME = re.compile(r"punisher\s*(max)?[\s:.,\[(#–-]*(?:(?:cislo|kniha|dil|cast|c)\b[\s.]*)?" + NUM
                    + r"(?:\s*(?:-|–|az|a|\+|,|&)\s*" + NUM + r")?(?![\w/])")
FRANKU = re.compile(r"franku[\s:.,()#–-]*(?:cast|dil|c)?[\s.]*(1|2|ii|i)(?:\s*(?:-|–|a|\+|,|&)\s*(2|ii))?(?!\w)")
FRANKU_BEFORE = re.compile(r"\b([12])\s*\.\s*(?:cast|dil)\b")


# "Punisher 3: Last Days – Brent Schoonover": a different subtitle or author right after the number = not the Ennis series
FOREIGN_TAIL = re.compile(r"^\W*(?:dil\b|cast\b)?[\s.)\]]*(?::\s*[a-z]|–\s*(?!darick robertson)[a-z])")


def plain(t):
    return "".join(c for c in unicodedata.normalize("NFKD", str(t or "").lower()) if not unicodedata.combining(c))


def _number(s):
    return ROMAN.get(s) or int(s)


def full_name(title):
    t = plain(str(title or "")[:300])   # length cap: a huge hostile title must not stall the regexes
    if "punisher" not in t or NOT_WANTED.search(t) or EXCLUDED_NAMES.search(t):
        return None
    # 1) a known Ennis title
    found = [name for words, name in BOOKS if re.search(r"\b" + words, t)]
    if "zpatky" in t and "franku" in t:
        m = FRANKU.search(t)
        if m and m.group(2):
            found.append(FRANK + " 1–2")
        else:
            m = m or FRANKU_BEFORE.search(t)
            found.append(FRANK + (f" {_number(m.group(1))}" if m else ""))
    if found:
        return " + ".join(found)
    # 2) known books by other writers
    if OTHER_WRITERS.search(t):
        return None
    # 3) only a number
    ennis = "ennis" in t
    m = VOLUME.search(t)
    if not m:
        return None                                         # unclear which book it is
    a = _number(m.group(2))
    b = _number(m.group(3)) if m.group(3) else a
    if a > b:
        b = a
    if m.group(1):                                          # Punisher MAX: 1–4 exist from Ennis and from Jason Aaron
        if not 1 <= a <= b <= 10 or (b <= 4 and not ennis):
            return None
        return MAX_BY_NUMBER[a] if a == b else f"Punisher MAX {a}–{b} (Garth Ennis, set)"
    if not 1 <= a <= b <= 4:                                # The Punisher has four volumes
        return None
    if not ennis and FOREIGN_TAIL.search(t[m.end():]):
        return None
    return f"The Punisher {a} (Garth Ennis)" if a == b else f"The Punisher {a}–{b} (Garth Ennis, set)"
