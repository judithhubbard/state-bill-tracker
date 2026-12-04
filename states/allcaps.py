"""Titles, summaries and "What it does" written in capitals, shown in sentence case (the owner, 2026-12-04).

Some sources write a bill's title in capitals: Illinois's short titles before 2021 ("OIL AND GAS ACT-LEASES"),
Arkansas's before 2023 ("TO REQUIRE EARTHQUAKE SAFETY DRILLS IN CERTAIN AREAS; AND TO ..."), South Carolina's official
titles in its 2017-21 light records, Mississippi's long titles, a few budget bills in New York and Rhode Island. The build
(build_data.py: every full session's records after they're loaded, and the light records in load_light()) turns each
one into sentence case once, so every page, feed, preview and search shows the same words; the page script never
does it. Only text that is nearly all capitals is changed (`is_caps()`: at least 12 letters, 90% of them capitals);
mixed-case text is left as written. The original stays on the record as `titleCaps` / `summaryCaps` / `whatCaps`.

How a word comes back:
- lower case by default, the first word and the first after a sentence's end with a capital;
- kept in capitals: words with a digit (CO2, 48-43-400, HB1234), roman numerals (Part II), a list of acronyms (PFAS,
  LLC, DNR ...), words with no vowel (DWI, CMS, TX), and words the state's own mixed-case titles write in capitals
  (Illinois's "CRIM CD", "SCH CD", "DCFS");
- names, longest first: those the bill's own mixed-case summary, digest or "What it does" writes with capitals ("Oil
  and Gas Act", "Alfred E. Alquist Seismic Safety Commission"); the state's names (a converter's CAPS_NAMES), the
  states, months and a few others; the state's counties and places (its towns table: "Pulaski County", "Little Rock",
  "city of Hope"); names the state's other bills write with capitals at least three times (phrases like "Department of
  Revenue", and single words never written in lower case there, like "Chicago" or "Medicaid");
- a law's name: a quoted name ending in Act or Code ('"Arkansas Sovereignty Act of 2021"'), and "the ... Act" / "the
  ... Code" when no word between could end the name; "Code of Laws", "Mississippi Code of 1972".

Congress's short titles ("STOP TRUMP ACT", "TRANSLATE ACT") are acronyms by design: at under 12 letters they're left
alone, and a longer one of five words or fewer ending in ACT keeps its words and gets "Act" (named_acts=True).
test/data_check.py fails when a title shown would still be in capitals (`still_caps()`).
"""
import re
from collections import Counter, defaultdict

WORD = re.compile(r"[A-Za-z0-9]+(?:['’][A-Za-z]+)*")
ROMAN = re.compile(r"X{0,3}(?:IX|IV|V?I{0,3})")
# Acronyms and codes kept in capitals wherever they turn up. (Not those that are also words, "ACT", "HOPE", "LIFE",
# "ABLE", "SNAP", "CHIP", "ICE", "DOE", "LED", "SEC": only where the state's own mixed-case titles write them in capitals,
# Fixer.upper.)
ACRONYMS = set("""US USA UK EU UN DC NATO DNR DOT EV EVS LLC LLP PLLC PFAS HIV AIDS COVID SARS DNA RNA DWI DUI OWI OUI ATV
ATVS UTV UTVS GPS EMS EMT EMTS FY PTSD STEM ID TANF WIC CDL CDLS LGBT LGBTQ LGBTQIA ADA HVAC IRS FBI EPA FEMA OSHA NCAA NIL
CBD THC ROTC JROTC CPR AED AEDS HMO PBM PBMS PPO MCO MCOS IEP IEPS GED HSA HSAS IRA IRAS RN RNS APRN APRNS LPN CNA CNAS
DCFS IDOT IDPH IDFPR CMS FOIA FOID OMA TIF ACA AI ATM ATMS UAV UAVS PAC PACS ESG DEI SRO SROS TV CEO CFO NFT UFO LP PC DHS
HHS DHHS DOC DOJ DMV DPS DFA DEQ DEP DCF DSS MDOT FAA FCC FDA USDA VA NASA NFL NBA MLB NHL KKK CDBG CHINS USC GOP AARP
YMCA YWCA ACLU NAACP EBT SSI SSDI OASDI ERISA HIPAA FERPA RICO DACA CBP TSA DEA ATF NSA CIA DOD POW MIA POWS MIAS CPA CPAS
CEU CEUS CLE GPA TK PK LEA LEAS K NC SC ND SD NH NJ NM NY RI WV SE NE NW SW
AFFF ADU ADUS UOCAVA DACA FMLA IVF SMR SMRS CCUS CCU MDMA RCV LIHEAP CSAM EITC CALEITC YCTC CTC""".split())
# (The last line: acronyms issues.py's rules match in capitals only, "(?-i)\bEITC\b", so a bill in capitals stays on its issue.)
TITLES = {"MR": "Mr", "MRS": "Mrs", "MS": "MS", "DR": "Dr", "ST": "St", "JR": "Jr", "SR": "SR"}
# Words a mixed-case text writes with a capital because they're part of a name, never names on their own.
GENERIC = set("""act acts code codes law laws department departments state states board boards commission commissions
secretary director division office offices agency agencies court courts county counties city cities town towns village
villages township townships section sections chapter chapters article articles title titles part parts program programs
fund funds governor general assembly legislature committee committees council councils authority authorities bureau
center centers system systems plan plans administration administrator commissioner commissioners treasurer comptroller
auditor inspector attorney house senate bill bills resolution resolutions amendment amendments government executive
judicial legislative district districts university college institute regulation regulations rule rules statute statutes
schedule chairman chair member members president speaker clerk sheriff mayor trustee trustees trust foundation
association corporation company report task force review project service services hospital school schools library
museum park highway route road street avenue building hall public national federal the a an of and for to in on by with
at from or as this that these those such any each all its their his her our your annual fiscal year years day days
supplemental appropriation appropriations general budget fiscal""".split())
SMALL = {"a", "an", "and", "as", "at", "but", "by", "for", "from", "in", "into", "nor", "of", "on", "or", "the", "to", "with",
         "upon", "via", "vs", "per"}
# Words that end a law's name when looking back from "act" or "code" ("the law concerning the X Act": not "concerning";
# "to" can be inside one: "the Farmers Right to Repair Act").
BREAK = SMALL - {"of", "and", "for", "on", "in", "to"} | set("""relating related concerning regarding that which under is are be
shall may must its their this these certain amend amends amending amended provide provides providing create creates
creating establish establishes establishing require requires requiring repeal repeals repealing add adds adding make
makes making known cited entitled titled named such said other new existing current under within through against""".split())
STATES = ["Alabama", "Alaska", "Arizona", "Arkansas", "California", "Colorado", "Connecticut", "Delaware", "Florida",
          "Georgia", "Hawaii", "Idaho", "Illinois", "Indiana", "Iowa", "Kansas", "Kentucky", "Louisiana", "Maine", "Maryland",
          "Massachusetts", "Michigan", "Minnesota", "Mississippi", "Missouri", "Montana", "Nebraska", "Nevada",
          "New Hampshire", "New Jersey", "New Mexico", "New York", "North Carolina", "North Dakota", "Ohio", "Oklahoma",
          "Oregon", "Pennsylvania", "Rhode Island", "South Carolina", "South Dakota", "Tennessee", "Texas", "Utah",
          "Vermont", "Virginia", "Washington", "West Virginia", "Wisconsin", "Wyoming", "District of Columbia",
          "Puerto Rico", "Guam", "United States", "United States of America", "America", "American", "Americans"]
NAMES = STATES + [n.replace("_", " ") for n in """January February April June July September October November December
Monday Tuesday Wednesday Thursday Friday Saturday Sunday Constitution Medicaid Medicare Christmas Thanksgiving Juneteenth
Easter Halloween God English Spanish Christian Christians Jewish Muslim Catholic Hispanic Latino Latina Latinos Asian
African Indian Indians Native_American Native_Americans Alaska_Native Social_Security National_Guard General_Assembly
Supreme_Court Internal_Revenue_Code Internal_Revenue_Service Secretary_of_State Attorney_General Lieutenant_Governor Memorial_Day Veterans_Day Labor_Day Independence_Day Martin_Luther_King Gulf_of_Mexico Gulf_of_America
Atlantic Pacific Mississippi_River Missouri_River Ohio_River Great_Lakes Lake_Michigan Lake_Erie Chesapeake_Bay Congress
Federal_Communications_Commission Federal_Emergency_Management_Agency Environmental_Protection_Agency
Food_and_Drug_Administration Social_Security_Administration Holocaust Purple_Heart Gold_Star Vietnam Korea Korean Iraq Afghanistan Israel Israeli Ukraine China Chinese
Mexico Mexican Canada Canadian Cuba Cuban Taiwan Russia Russian Iran""".split()]
TITLE_STYLE_LEN = 60  # (a short title: Illinois's are at most 30 characters)
CONNECT = {"of", "and", "for", "the", "on", "in", "de", "la", "&"}
MONTHS_BEFORE_DAY = {"may": "May", "march": "March", "august": "August"}
ABBREV = {"no", "nos", "sec", "secs", "inc", "co", "corp", "st", "vs", "v", "ch", "art", "mr", "mrs", "ms", "dr", "jr",
          "ltd", "dept", "govt", "assn", "ave", "blvd", "rd", "approx", "etc", "e", "i", "g", "s", "u", "ft", "mt", "ste"}


def is_caps(text, least=12):
    """Nearly all capitals: at least `least` letters, 90% of them capitals."""
    if not text:
        return False
    letters = [c for c in text if c.isalpha()]
    return len(letters) >= least and sum(c.isupper() for c in letters) >= 0.9 * len(letters)


# A label before text in capitals: Maine's light "Constitutional amendment: tO REDUCE THE NUMBER OF ...".
LABELLED = re.compile(r"^([A-Z][^:]{2,60}?:\s+)(\S.*)$", re.S)


def needs_fix(text):
    """Text in capitals, or a short label and then text in capitals."""
    if not isinstance(text, str) or not text:
        return False
    if is_caps(text):
        return True
    m = LABELLED.match(text)
    return bool(m) and not is_caps(m.group(1)) and is_caps(m.group(2))


def still_caps(text, keep=()):
    """A text shown in capitals that sentence case would have changed: nearly all capitals with two words of four letters
    or more (or one of six) that have a vowel and aren't acronyms or the state's own abbreviations (keep: a Fixer's `keep`).
    ("NCCCS LMS/NCLDS" and Illinois's "$SUPP-DEPT AGR-SWCD", runs of abbreviations, aren't.)"""
    if re.fullmatch(r"(?:[A-Z0-9'’&-]+ ){1,4}Act", text or ""):
        return False  # (Congress's acronym names, kept: "CLINICAL TREATMENT Act")
    if not is_caps(text):
        return False
    ws = [w for w in WORD.findall(text) if len(w) >= 4 and w.isupper() and re.search(r"[AEIOUY]", w)
          and w not in ACRONYMS and w not in keep]
    return len(ws) >= 2 or any(len(w) >= 6 for w in ws)


def _cap_words(text):
    """(word, sentence-initial?) for each word of a mixed-case text."""
    out, initial, last = [], True, 0
    for m in WORD.finditer(text):
        sep = text[last:m.start()]
        if out and re.search(r"[.!?:;]\s*[\"“(]?\s*$|[\"“(]\s*$|\n", sep):
            prev = out[-1][0].lower()
            initial = not (sep.lstrip().startswith(".") and prev in ABBREV)
        elif out:
            initial = False
        out.append((m.group(0), initial, sep))
        last = m.end()
    return out


def _title_case(text):
    """Most longer words written with a capital: a heading or Title Case title, not a sentence (no names learned from it).
    (A short one too: Illinois's "INC TX-Exemption", whose one longer word isn't a name.)"""
    ws = [w for w, initial, _ in _cap_words(text) if not initial and len(w) >= 4 and w.isalpha()]
    cap = sum(w[0].isupper() for w in ws)
    return cap >= 1 and len(ws) - cap <= max(1 if cap >= 2 else 0, 0.15 * cap)


def _is_cap(w):
    return w[:1].isupper() and not w.isupper() or (len(w) == 1 and w.isupper() and w not in "AI")


def names_in(text, endings=True):
    """The names a mixed-case text writes with capitals: (phrases, single words). A phrase is a run of two or more
    capitalized words (with "of", "and", "for", "the", "on", "in" between), its sentence-initial first word and a leading
    "The" left out; a single word is a capitalized word with no capitalized neighbour, not at a sentence's start."""
    phrases, singles = [], []
    if not text or is_caps(text, 6) or _title_case(text):
        return phrases, singles
    ws = _cap_words(text)
    i = 0
    while i < len(ws):
        w, initial, _ = ws[i]
        if not _is_cap(w) and not (w.isupper() and len(w) > 1):
            i += 1
            continue
        j = i + 1
        while j < len(ws):
            x, xi, sep = ws[j]
            if xi or not re.fullmatch(r"\s+|-|\.\s+|\s+&\s+", sep):
                break
            if _is_cap(x) or x.isupper() and len(x) > 1:
                j += 1
            elif x in ("of", "and", "for", "the", "on", "in", "de", "la") and j + 1 < len(ws) and \
                    (_is_cap(ws[j + 1][0])) and re.fullmatch(r"\s+", ws[j + 1][2]):
                j += 1
            else:
                break
        run = ws[i:j]
        if initial:
            run = run[1:]
        while run and (run[0][0] in ("The", "A", "An", "THE") or run[0][0].islower()):
            run = run[1:]
        while run and run[-1][0].islower():
            run = run[:-1]
        if len(run) >= 2:
            # (And its endings from a capitalized word: "Oil and Gas Act" out of "the Illinois Oil and Gas Act"; with
            # endings=False, only the name without the state's: "Ethics Commission" out of "Arkansas Ethics Commission".)
            if endings:
                phrases += [run[k:] for k in range(len(run) - 1) if not run[k][0].islower()]
            else:
                phrases.append(run)
                for st in STATES[:50]:
                    k = len(st.split())
                    if " ".join(w for w, _, _ in run[:k]) == st and len(run) - k >= 2 and not run[k][0].islower():
                        phrases.append(run[k:])
        elif len(run) == 1 and _is_cap(run[0][0]) and not initial and j == i + 1:
            singles.append(run[0][0])
        i = max(j, i + 1)
    return phrases, singles


def _key(run):
    return tuple(w.lower() for w, _, _ in run), tuple(w for w, _, _ in run), tuple(re.sub(r"\s+", " ", s) for _, _, s in run[1:])


class Fixer:
    """Sentence case for one state's capitals, with what it learned from the state's mixed-case text."""

    def __init__(self, corpus=(), titles=(), names=(), places=(), named_acts=False):
        self.named_acts = named_acts
        self.counties = {}  # a county's name in lower case -> as written ("abbeville" -> "Abbeville")
        self.towns = {}  # a city's, town's or village's ("charlestown" -> "Charlestown")
        # Words the state's mixed-case titles write in capitals (Illinois's "CRIM CD-Mob Action").
        up, other = Counter(), Counter()
        # A state whose short titles are in Title Case (Illinois's "SCH CD-Block Grants-Chicago": abbreviations in
        # capitals, other words capitalized) has its short titles in capitals written the same way, each word as its
        # mixed-case titles write it most often (TITLE_STYLE, the coordinator's 2026-12-04 decision), not sentence case.
        self.forms, short, titled = defaultdict(Counter), 0, 0
        for t in titles:
            if not t or is_caps(t, 6):
                continue
            if len(t) <= TITLE_STYLE_LEN:
                short += 1
                titled += _title_case(t)
            for w in WORD.findall(t):
                self.forms[w.lower()][w] += 1
            for w in WORD.findall(t):
                if len(w) < 2 or not w.isalpha():
                    continue
                (up if w.isupper() else other)[w.lower()] += 1
        self.title_style = short >= 100 and titled >= 0.95 * short
        # (What still_caps() lets stand: the state's own abbreviations, "$FY22 EXEC INSP GEN OCE".)
        self.keep = {k.upper() for k, c in self.forms.items() if c.most_common(1)[0][0].isupper()} if self.title_style else set()
        self.upper = {w.upper() for w, n in up.items() if n >= 2 and n >= 4 * other[w] and w not in SMALL
                      and w not in GENERIC and w not in ("an", "act", "bill", "relating", "concerning", "amend")}
        self.keep |= self.upper
        # Phrases and words written with capitals in the state's other mixed-case text.
        pc, forms, cap, alone, low = Counter(), defaultdict(Counter), Counter(), Counter(), Counter()
        for t in corpus:
            if not t or is_caps(t, 6) or _title_case(t):
                continue
            for run in names_in(t, endings=False)[0]:
                k, f, s = _key(run)
                pc[(k, s)] += 1
                forms[(k, s)][f] += 1
            ws = _cap_words(t)
            for n, (w, initial, _) in enumerate(ws):
                if not w.isalpha():
                    continue
                lw = w.lower()
                if w.islower():
                    low[lw] += 1
                elif _is_cap(w) and not initial:
                    cap[lw] += 1
                    # (On its own: "in Chicago", not "Parks, Heritage, and Tourism".)
                    nb = [ws[m][0] for m in (n - 1, n + 1) if 0 <= m < len(ws)]
                    if not any(_is_cap(x) for x in nb) and n and ws[n - 1][0] not in CONNECT and "," not in ws[n][2]:
                        alone[lw] += 1
        self.phrases = defaultdict(list)  # first word -> [(words, forms, seps, rank)]
        for (k, s), n in pc.items():
            if n >= 3:
                self._add(k, forms[(k, s)].most_common(1)[0][0], s, 3)
        self.words = {}
        for lw, n in cap.items():
            if n >= 3 and alone[lw] >= 2 and low[lw] <= 0.05 * n and lw not in GENERIC and len(lw) > 1:
                self.words[lw] = lw.capitalize()
        for name in list(names) + NAMES:
            self.add_name(name, 1)
        for p in places:
            self.add_place(p)

    def _add(self, k, f, s, rank):
        self.phrases[k[0]].append((k, f, s, rank))

    def add_name(self, name, rank=1):
        ws = WORD.findall(name)
        if not ws or len(name) < 2:
            return
        seps = tuple(re.sub(r"\s+", " ", x) for x in re.split(r"[A-Za-z0-9]+(?:['’][A-Za-z]+)*", name)[1:-1])
        self._add(tuple(w.lower() for w in ws), tuple(ws), seps, rank)

    def add_place(self, place):
        """A county ("Pulaski County"), or a city, town or village ("Little Rock city", "Hope city"): a county's name
        before "County", a place's name of two words or more anywhere, a one-word name after "city of", "town of" ..."""
        m = re.match(r"^(.*?)\s+(County|Parish|Borough|city|town|village|township|CDP|municipality|borough)$", place)
        name, kind = (m.group(1), m.group(2)) if m else (place, "")
        if not WORD.search(name):
            return
        if kind in ("County", "Parish", "Borough"):
            self.counties[name.lower()] = name
            self.add_name(f"{name} {kind}", 2)
            if len(name.split()) >= 2:
                self.add_name(name, 2)
            return
        self.towns[name.lower()] = name
        if len(WORD.findall(name)) >= 2:
            self.add_name(name, 2)
        for k in ("city", "town", "village", "township", "borough", "City", "Town", "Village"):
            self.add_name(f"{k.lower()} of {name}", 2)

    def _sorted(self):
        if not getattr(self, "_ready", False):
            for k in self.phrases:
                self.phrases[k].sort(key=lambda x: (-len(x[0]), x[3]))
            self._ready = True

    def title_form(self, text):
        """A short title in capitals as the state's Title Case titles write it: "MENTAL HLTH MODERNIZATION ACT" ->
        "Mental HLTH Modernization Act", "INC TX-EITC AND PROP TX" -> "INC TX-EITC and PROP TX"."""
        out, last = [], 0
        for n, m in enumerate(WORD.finditer(text)):
            w = m.group(0)
            out.append(text[last:m.start()])
            last = m.end()
            forms = self.forms.get(w.lower())
            if not w.isupper() or re.search(r"\d", w) or w in ACRONYMS:
                pass
            elif forms:
                w = forms.most_common(1)[0][0]
            elif not re.search(r"[AEIOUY]", w) or len(w) >= 2 and ROMAN.fullmatch(w):
                pass
            elif w.lower() in SMALL:
                w = w.lower()
            else:
                w = w[:1] + w[1:].lower()
            if n == 0 or re.search(r"[-;:/(]\s*$", out[-1]):
                w = w[:1].upper() + w[1:]
            out.append(w)
        return "".join(out) + text[last:]

    def fix(self, text, hints=(), title=False):
        """text in sentence case if it's in capitals, else as it is. hints: the record's own mixed-case texts. title: a
        bill's title (in a Title Case state, a short one is written as its titles are: title_form())."""
        if title and self.title_style and is_caps(text) and len(text) <= TITLE_STYLE_LEN:
            return self.title_form(text)
        if not is_caps(text):
            m = LABELLED.match(text or "")
            if m and not is_caps(m.group(1)) and is_caps(m.group(2)):
                rest = self.fix(m.group(2)[:1].upper() + m.group(2)[1:], hints)
                first = WORD.match(rest)
                if first and first.group(0).lower() in SMALL | BREAK and not first.group(0).isupper():
                    rest = rest[:1].lower() + rest[1:]
                return m.group(1) + rest
            return text
        self._sorted()
        toks = list(WORD.finditer(text))
        if not toks:
            return text
        words = [m.group(0) for m in toks]
        seps = [text[:toks[0].start()]] + [text[toks[i - 1].end():toks[i].start()] for i in range(1, len(toks))]
        tail = text[toks[-1].end():]
        if self.named_acts and words[-1] in ("ACT", "Act") and len(words) <= 5 and all(w.isupper() for w in words[:-1]):
            return text[:toks[-1].start()] + "Act" + tail
        out = [None] * len(words)
        acr = {m.start() for m in re.finditer(r"\b(?:[A-Z]\.){2,}", text)}
        for i, (m, w) in enumerate(zip(toks, words)):
            prev = words[i - 1] if i else ""
            nxt_sep = text[m.end():m.end() + 1]
            if not w.isupper():
                out[i] = w
            elif re.search(r"\d", w) or m.start() in acr or (i and toks[i - 1].start() in acr and seps[i] == "."):
                out[i] = w
            elif w in ACRONYMS or w in self.upper:
                out[i] = w
            elif len(w) >= 2 and ROMAN.fullmatch(w):
                out[i] = w
            elif len(w) == 1:
                if w == "A" and not re.match(r"[-.]\S", text[m.end():m.end() + 2]) and prev.upper() not in (
                        "PART", "SCHEDULE", "PLAN", "TITLE", "CLASS", "TIER", "DIVISION", "ARTICLE", "SUBTITLE", "VITAMIN"):
                    out[i] = "a"
                elif w in "VX" and not (prev.upper() in ("PART", "TITLE", "ARTICLE", "CHAPTER", "DIVISION", "SCHEDULE",
                                                         "CLASS", "SUBTITLE", "AMENDMENT", "PHASE", "TIER")
                                        or seps[i].endswith("(") and nxt_sep == ")"):
                    out[i] = w.lower()
                else:
                    out[i] = w
            elif w in TITLES:
                out[i] = TITLES[w]
            elif not re.search(r"[AEIOUY]", w):
                out[i] = w
            else:
                out[i] = None  # lower case unless a name below says otherwise
        low = [w.lower() for w in words]
        # (A possessive matches its name: "the State Ethics Commission's website".)
        base = [re.sub(r"['’]s$", "", w) for w in low]
        poss = [w[len(b):] for w, b in zip(low, base)]
        free = [o is None for o in out]
        # Names, longest first: the record's own, then the state's, places, and the state's other bills'.
        own = defaultdict(list)
        own_words = {}
        for h in hints:
            ph, singles = names_in(h)
            lows = {w.lower() for w in WORD.findall(h or "") if w.islower()}
            for run in ph:
                k, f, s = _key(run)
                own[k[0]].append((k, f, s, 0))
            for w in singles:
                if w.lower() not in GENERIC and w.lower() not in lows:
                    own_words[w.lower()] = w
        for k in own:
            own[k].sort(key=lambda x: -len(x[0]))
        i = 0
        while i < len(words):
            done = False
            for table in (own, self.phrases):
                for k, f, s, rank in table.get(base[i], ()):
                    n = len(k)
                    if tuple(base[i:i + n]) != k or n == 1 and not free[i]:
                        continue
                    if any(re.sub(r"\s+", " ", seps[i + 1 + j]) != s[j] and
                           not (s[j].strip() == seps[i + 1 + j].strip() == "") for j in range(n - 1)):
                        continue
                    if not any(free[i:i + n]):
                        continue
                    # (Another bill's "State Board" isn't this one's "state board of education": a learned name
                    # followed by "of" is left for the whole name or none.)
                    if rank == 3 and i + n + 1 < len(words) and low[i + n] in ("of", "for") and seps[i + n].strip() == "":
                        continue
                    for j in range(n):
                        if free[i + j] and (not f[j].islower() or f[j] in SMALL):
                            # (A small word inside a name stays small: "Aid to Localities", not "Aid To".)
                            out[i + j] = (f[j].lower() if j and f[j].lower() in SMALL else f[j]) + poss[i + j]
                            free[i + j] = False
                    i += n
                    done = True
                    break
                if done:
                    break
            if done:
                continue
            if free[i]:
                if base[i] in own_words:
                    out[i], free[i] = own_words[base[i]] + poss[i], False
                elif base[i] in self.words:
                    out[i], free[i] = self.words[base[i]] + poss[i], False
                elif low[i] in MONTHS_BEFORE_DAY and (i + 1 < len(words) and re.match(r"\s+\d", seps[i + 1] + words[i + 1])
                                                      or i and words[i - 1].isdigit()
                                                      or i and low[i - 1] in ("in", "of", "before", "after", "until", "through")
                                                      and low[i] != "may"):
                    out[i], free[i] = MONTHS_BEFORE_DAY[low[i]], False
            i += 1
        self._counties(words, seps, out, free, base)
        for i in range(len(words)):
            if out[i] is None:
                out[i] = low[i]
        self._law_names(words, seps, out, free)
        # A legislature's committee: "the House Committee on Education" (up to a small word: "... on Education and the").
        for i in range(len(words) - 3):
            if low[i] in ("house", "senate", "joint") and low[i + 1] == "committee" and low[i + 2] == "on" and free[i] and free[i + 1]:
                j = i + 3
                while j < len(words) and free[j] and low[j] not in SMALL | BREAK and seps[j].strip() in ("", ","):
                    j += 1
                if j > i + 3:
                    for x in range(i, j):
                        if x != i + 2:
                            out[x] = out[x][:1].upper() + out[x][1:]
                        free[x] = False
        s = "".join(sep + w for sep, w in zip(seps, out)) + tail
        # A code's name: "Code of Laws", "Mississippi Code of 1972", "the 1976 Code", "Arkansas Code".
        s = re.sub(r"\bcode(?= of laws\b)", "Code", s)
        s = re.sub(r"\bof laws\b(?= of [A-Z])", "of Laws", s)
        s = re.sub(r"\b((?:%s),? )code\b" % "|".join(re.escape(x) for x in STATES), r"\1Code", s)
        s = re.sub(r"\b(\d{4} )code\b", r"\1Code", s)
        # "Title 24", "Part II", "Amendment 42" (not "section 5-1-10", which reads as a sentence's word).
        s = re.sub(r"\b(title|part|article|chapter|subtitle|subchapter|amendment|schedule)(?= (?:\d|[IVX]+\b))",
                   lambda m: m.group(1).capitalize(), s)
        s = re.sub(r"\bcode(?= of (?:19|20)\d\d\b| annotated\b)", "Code", s)
        s = re.sub(r"(?<=Code) annotated\b", " Annotated", s)
        # Sentences start with a capital.
        s = re.sub(r"^([^A-Za-z]*)([a-z])", lambda m: m.group(1) + m.group(2).upper(), s)

        def start(m):
            before = re.search(r"([A-Za-z]+)\.$", s[:m.start() + 1])
            if before and before.group(1).lower() in ABBREV or re.search(r"\b(?:[A-Za-z]\.){2,}$", s[:m.start() + 1]):
                return m.group(0)
            return m.group(1) + m.group(2).upper()
        s = re.sub(r"([.!?][\"”’)]?\s+[\"“(]?)([a-z])", start, s)
        return s

    def _counties(self, words, seps, out, free, base):
        """Counties named in a list ("Abbeville, Greenwood, and Laurens counties") and a county's school district
        ("Greenwood School District 50")."""
        if not self.counties and not self.towns:
            return
        low = [w.lower() for w in words]

        def town_at(a):  # a town's name starting at word `a`: its last word's index, or None
            for k in (3, 2, 1):
                end = a + k - 1
                if end < len(words) and " ".join(low[a:end + 1]) in self.towns and all(free[a:end + 1]) \
                        and all(seps[x].strip() == "" for x in range(a + 1, end + 1)):
                    return end
            return None

        def name_at(end):  # a county's name ending at word `end`: its first word's index, or None
            for k in (2, 1, 3):
                a = end - k + 1
                if a >= 0 and " ".join(low[a:end + 1]) in self.counties and all(free[a:end + 1]) \
                        and all(seps[x].strip() == "" for x in range(a + 1, end + 1)):
                    return a
            return None

        def mark(a, end, table=None):
            for x, w in zip(range(a, end + 1), (table or self.counties)[" ".join(low[a:end + 1])].split()):
                out[x], free[x] = w, False
        for i, b in enumerate(base):
            # "the towns of Charlestown, Richmond and Hopkinton"
            if b in ("town", "towns", "city", "cities", "village", "villages") and i + 2 < len(words) and low[i + 1] == "of":
                pos = i + 2
                while pos < len(words):
                    end = town_at(pos)
                    if end is None:
                        break
                    mark(pos, end, self.towns)
                    pos = end + 1
                    if pos < len(words) and low[pos] in ("and", "or"):
                        pos += 1
                    elif not (pos < len(words) and seps[pos].strip() == ","):
                        break
            if b in ("counties", "parishes") and i:
                pos = i - 1
                while pos >= 0:
                    a = name_at(pos)
                    if a is None:
                        break
                    mark(a, pos)
                    pos = a - 1
                    if pos >= 0 and low[pos] in ("and", "or"):
                        pos -= 1
                    elif not (pos >= 0 and seps[a].strip() == ","):
                        break
            if b == "school" and i + 1 < len(words) and low[i + 1] == "district" and free[i] and i:
                a = name_at(i - 1)
                if a is not None and seps[i].strip() == "":
                    mark(a, i - 1)
                    out[i], out[i + 1], free[i], free[i + 1] = "School", "District", False, False

    def _law_names(self, words, seps, out, free):
        """A law's name: a quoted name ending in Act or Code, and "the ... Act" (or Code) when no word between could end
        it, in title case: '"Arkansas Sovereignty Act of 2021"', "the Public Water System Service Act"."""
        def title(a, b):
            for j in range(a, b):
                if (free[j] or words[j].isupper() and out[j].islower()) and (out[j] not in SMALL or j == a):
                    out[j] = out[j][:1].upper() + out[j][1:]
                free[j] = False
        n = len(words)
        # An appropriation's agency: "An act for the Phillips Community College of the University of Arkansas
        # supplemental appropriation" (Arkansas's appropriation bills).
        low = [o.lower() for o in out]
        if low[:4] == ["an", "act", "for", "the"] and "appropriation" in low:
            e = low.index("appropriation")
            while e > 4 and low[e - 1] in ("supplemental", "capital", "improvement", "general", "operations", "reappropriation"):
                e -= 1
            if e - 4 <= 14 and not any(re.search(r"[;,]", x) for x in seps[5:e]):
                title(4, e)
        for i in range(n):
            if out[i].lower() not in ("act", "code", "law", "amendment") or not free[i]:
                continue
            end = i + 1
            if end + 1 < n and out[end].lower() == "of" and re.fullmatch(r"(?:19|20)\d\d", words[end + 1]) and \
                    seps[end].strip() == "" and seps[end + 1].strip() == "":
                end += 2
            # Quoted: back to the opening quote.
            q = None
            for j in range(i, -1, -1):
                if re.search(r"(?:^|[\s(])[\"“]$", seps[j]):  # (an opening quote, not a closing one)
                    q = j
                    break
                if re.search(r"[\"”;]", seps[j]) and j != i + 1:
                    break
            if q is not None and q < i and i - q <= 12 and (end >= n or re.match(r"\s*[,.]?[\"”]", seps[end] if end < n else "\"")):
                title(q, end)
                continue
            if out[i].lower() in ("law", "amendment"):
                continue  # (a law's name only in quotes: '"Sara's Law"', not "the state law")
            # A title that is a law's name, or a part of one after Illinois's "-" or a ";": "Mental HLTH Modernization Act".
            if end >= n or seps[end].strip()[:1] in ("-", ";"):
                k = i
                while k > 0 and seps[k].strip() == "" and out[k - 1].lower() not in BREAK and i - k < 6:
                    k -= 1
                if k < i and (k == 0 or seps[k].strip()) and out[k].lower() not in SMALL:
                    title(k, end)
                    continue
            # "the ... Act": back to "the", through words that can be part of a name.
            j = i - 1
            while j >= 0 and i - j <= 10 and seps[j + 1].strip() in ("", "-", "'", "’", "&") and out[j].lower() != "the" \
                    and out[j].lower() not in BREAK and not re.search(r"\d", words[j]):
                j -= 1
            if j >= 0 and i - j >= 2 and out[j].lower() == "the" and seps[j + 1].strip() == "" and \
                    out[j + 1].lower() not in SMALL and all(free[x] or not out[x].islower() for x in range(j + 1, i)):
                title(j + 1, end)


def hints_of(r):
    """A record's mixed-case texts, for the names its title's capitals hide."""
    return [x for x in (r.get("summary"), r.get("what"), r.get("aka"), r.get("title")) if isinstance(x, str) and x and not is_caps(x)]


def fixer_for(state, records, names=(), places=()):
    """A Fixer for a state from its records (every session's: the mixed-case titles and summaries it learns from)."""
    corpus, titles = [], []
    for r in records:
        t = r.get("title") or ""
        titles.append(t)
        corpus.append(t)
        for k in ("summary", "what"):
            if isinstance(r.get(k), str) and r[k]:
                corpus.append(r[k][:800])
    return Fixer(corpus, titles, names, places, named_acts=state == "us")


def state_fixer(state, P, C, records):
    """The Fixer the build uses for a state (build_data.py's caps_fix(), test/data_check.py's check_caps()): learning from
    `records` (its full sessions'), with the converter's CAPS_NAMES and the places in the profile's TOWNS_PATH (not
    Congress's: every town in the country)."""
    import json, os
    places = []
    path = getattr(P, "TOWNS_PATH", None)
    if state != "us" and path and os.path.exists(path):
        try:
            places = [x[0] for x in json.load(open(path)) if isinstance(x, list) and x and isinstance(x[0], str)]
        except (ValueError, OSError, TypeError):
            pass
    return fixer_for(state, records, getattr(C, "CAPS_NAMES", ()), places)


def fix_records(fixer, recs):
    """Titles, summaries and "What it does" in capitals put in sentence case in place (the originals kept as titleCaps,
    summaryCaps, whatCaps); the number of titles changed."""
    n = 0
    for r in recs:
        hints = None
        for k in ("title", "summary", "what", "aka"):
            v = r.get(k)
            if isinstance(v, str) and needs_fix(v):
                hints = hints if hints is not None else hints_of(r)
                new = fixer.fix(v, hints, title=k == "title")
                if new != v:
                    r[k + "Caps"] = v
                    r[k] = new
                    n += k == "title"
    return n
