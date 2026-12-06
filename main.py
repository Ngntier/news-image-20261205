"""The World in One Day -- Saturday 5 December 2026.

Draws a dense newspaper front page (1024x1024 PNG) summing up the
world news of Saturday 5 December 2026: a masthead naming the day, a
lead story, three columns of reported stories, an in-brief band, a
markets strip and a UTC timeline. Everything is drawn in code with a
hand-built 5x7 bitmap font; no images, no network, no clock, no
randomness. Output is deterministic and byte-identical across runs.
"""

import os
import struct
import zlib

W = 1024
H = 1024

PAPER = (247, 243, 232)
INK = (18, 18, 18)
RED = (176, 32, 32)
NAVY = (28, 58, 110)
GREY = (105, 100, 90)
RULE = (180, 172, 155)
PANEL = (238, 232, 214)

# 5x7 bitmap font. Each glyph is 7 rows; each row is a 5-bit number,
# bit 4 is the leftmost pixel. Written out by hand for this page.
FONT = {
    "A": (0x0E, 0x11, 0x11, 0x1F, 0x11, 0x11, 0x11),
    "B": (0x1E, 0x11, 0x11, 0x1E, 0x11, 0x11, 0x1E),
    "C": (0x0E, 0x11, 0x10, 0x10, 0x10, 0x11, 0x0E),
    "D": (0x1E, 0x11, 0x11, 0x11, 0x11, 0x11, 0x1E),
    "E": (0x1F, 0x10, 0x10, 0x1E, 0x10, 0x10, 0x1F),
    "F": (0x1F, 0x10, 0x10, 0x1E, 0x10, 0x10, 0x10),
    "G": (0x0E, 0x11, 0x10, 0x17, 0x11, 0x11, 0x0F),
    "H": (0x11, 0x11, 0x11, 0x1F, 0x11, 0x11, 0x11),
    "I": (0x0E, 0x04, 0x04, 0x04, 0x04, 0x04, 0x0E),
    "J": (0x07, 0x02, 0x02, 0x02, 0x02, 0x12, 0x0C),
    "K": (0x11, 0x12, 0x14, 0x18, 0x14, 0x12, 0x11),
    "L": (0x10, 0x10, 0x10, 0x10, 0x10, 0x10, 0x1F),
    "M": (0x11, 0x1B, 0x15, 0x15, 0x11, 0x11, 0x11),
    "N": (0x11, 0x19, 0x15, 0x13, 0x11, 0x11, 0x11),
    "O": (0x0E, 0x11, 0x11, 0x11, 0x11, 0x11, 0x0E),
    "P": (0x1E, 0x11, 0x11, 0x1E, 0x10, 0x10, 0x10),
    "Q": (0x0E, 0x11, 0x11, 0x11, 0x15, 0x12, 0x0D),
    "R": (0x1E, 0x11, 0x11, 0x1E, 0x14, 0x12, 0x11),
    "S": (0x0F, 0x10, 0x10, 0x0E, 0x01, 0x01, 0x1E),
    "T": (0x1F, 0x04, 0x04, 0x04, 0x04, 0x04, 0x04),
    "U": (0x11, 0x11, 0x11, 0x11, 0x11, 0x11, 0x0E),
    "V": (0x11, 0x11, 0x11, 0x11, 0x11, 0x0A, 0x04),
    "W": (0x11, 0x11, 0x11, 0x15, 0x15, 0x1B, 0x11),
    "X": (0x11, 0x11, 0x0A, 0x04, 0x0A, 0x11, 0x11),
    "Y": (0x11, 0x11, 0x0A, 0x04, 0x04, 0x04, 0x04),
    "Z": (0x1F, 0x01, 0x02, 0x04, 0x08, 0x10, 0x1F),
    "a": (0x00, 0x00, 0x0E, 0x01, 0x0F, 0x11, 0x0F),
    "b": (0x10, 0x10, 0x16, 0x19, 0x11, 0x11, 0x1E),
    "c": (0x00, 0x00, 0x0E, 0x10, 0x10, 0x11, 0x0E),
    "d": (0x01, 0x01, 0x0D, 0x13, 0x11, 0x11, 0x0F),
    "e": (0x00, 0x00, 0x0E, 0x11, 0x1F, 0x10, 0x0E),
    "f": (0x06, 0x09, 0x08, 0x1E, 0x08, 0x08, 0x08),
    "g": (0x0F, 0x11, 0x11, 0x0F, 0x01, 0x0E, 0x00),
    "h": (0x10, 0x10, 0x16, 0x19, 0x11, 0x11, 0x11),
    "i": (0x04, 0x00, 0x0C, 0x04, 0x04, 0x04, 0x0E),
    "j": (0x02, 0x00, 0x06, 0x02, 0x02, 0x12, 0x0C),
    "k": (0x10, 0x10, 0x12, 0x14, 0x18, 0x14, 0x12),
    "l": (0x0C, 0x04, 0x04, 0x04, 0x04, 0x04, 0x0E),
    "m": (0x00, 0x00, 0x1A, 0x15, 0x15, 0x15, 0x15),
    "n": (0x00, 0x00, 0x16, 0x19, 0x11, 0x11, 0x11),
    "o": (0x00, 0x00, 0x0E, 0x11, 0x11, 0x11, 0x0E),
    "p": (0x00, 0x00, 0x16, 0x19, 0x11, 0x1E, 0x10),
    "q": (0x00, 0x00, 0x0D, 0x13, 0x11, 0x0F, 0x01),
    "r": (0x00, 0x00, 0x16, 0x19, 0x10, 0x10, 0x10),
    "s": (0x00, 0x00, 0x0F, 0x10, 0x0E, 0x01, 0x1E),
    "t": (0x08, 0x08, 0x1E, 0x08, 0x08, 0x09, 0x06),
    "u": (0x00, 0x00, 0x11, 0x11, 0x11, 0x13, 0x0D),
    "v": (0x00, 0x00, 0x11, 0x11, 0x11, 0x0A, 0x04),
    "w": (0x00, 0x00, 0x11, 0x15, 0x15, 0x15, 0x0A),
    "x": (0x00, 0x00, 0x11, 0x0A, 0x04, 0x0A, 0x11),
    "y": (0x00, 0x00, 0x11, 0x11, 0x0F, 0x01, 0x0E),
    "z": (0x00, 0x00, 0x1F, 0x02, 0x04, 0x08, 0x1F),
    "0": (0x0E, 0x11, 0x13, 0x15, 0x19, 0x11, 0x0E),
    "1": (0x04, 0x0C, 0x04, 0x04, 0x04, 0x04, 0x0E),
    "2": (0x0E, 0x11, 0x01, 0x06, 0x08, 0x10, 0x1F),
    "3": (0x1F, 0x02, 0x04, 0x02, 0x01, 0x11, 0x0E),
    "4": (0x02, 0x06, 0x0A, 0x12, 0x1F, 0x02, 0x02),
    "5": (0x1F, 0x10, 0x1E, 0x01, 0x01, 0x11, 0x0E),
    "6": (0x06, 0x08, 0x10, 0x1E, 0x11, 0x11, 0x0E),
    "7": (0x1F, 0x01, 0x02, 0x04, 0x08, 0x08, 0x08),
    "8": (0x0E, 0x11, 0x11, 0x0E, 0x11, 0x11, 0x0E),
    "9": (0x0E, 0x11, 0x11, 0x0F, 0x01, 0x02, 0x0C),
    " ": (0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x00),
    ".": (0x00, 0x00, 0x00, 0x00, 0x00, 0x0C, 0x0C),
    ",": (0x00, 0x00, 0x00, 0x00, 0x0C, 0x04, 0x08),
    "!": (0x04, 0x04, 0x04, 0x04, 0x04, 0x00, 0x04),
    "?": (0x0E, 0x11, 0x01, 0x06, 0x04, 0x00, 0x04),
    "-": (0x00, 0x00, 0x00, 0x0E, 0x00, 0x00, 0x00),
    "'": (0x04, 0x04, 0x08, 0x00, 0x00, 0x00, 0x00),
    '"': (0x0A, 0x0A, 0x00, 0x00, 0x00, 0x00, 0x00),
    "(": (0x02, 0x04, 0x08, 0x08, 0x08, 0x04, 0x02),
    ")": (0x08, 0x04, 0x02, 0x02, 0x02, 0x04, 0x08),
    "/": (0x01, 0x02, 0x02, 0x04, 0x08, 0x08, 0x10),
    "%": (0x19, 0x1A, 0x02, 0x04, 0x08, 0x15, 0x13),
    "$": (0x04, 0x0F, 0x14, 0x0E, 0x05, 0x1E, 0x04),
    "&": (0x0C, 0x12, 0x14, 0x08, 0x15, 0x12, 0x0D),
    "+": (0x00, 0x04, 0x04, 0x1F, 0x04, 0x04, 0x00),
    "=": (0x00, 0x00, 0x1F, 0x00, 0x1F, 0x00, 0x00),
    ";": (0x00, 0x0C, 0x00, 0x00, 0x0C, 0x04, 0x08),
    "*": (0x00, 0x15, 0x0E, 0x15, 0x00, 0x00, 0x00),
    "_": (0x00, 0x00, 0x00, 0x00, 0x00, 0x00, 0x1F),
    "#": (0x0A, 0x0A, 0x1F, 0x0A, 0x1F, 0x0A, 0x0A),
    "@": (0x0E, 0x11, 0x17, 0x15, 0x16, 0x10, 0x0E),
    "[": (0x0E, 0x08, 0x08, 0x08, 0x08, 0x08, 0x0E),
    "]": (0x0E, 0x02, 0x02, 0x02, 0x02, 0x02, 0x0E),
    "<": (0x02, 0x04, 0x08, 0x10, 0x08, 0x04, 0x02),
    ">": (0x08, 0x04, 0x02, 0x01, 0x02, 0x04, 0x08),
    ":": (0x00, 0x0C, 0x0C, 0x00, 0x0C, 0x0C, 0x00),
    "^": (0x04, 0x0A, 0x11, 0x00, 0x00, 0x00, 0x00),
    "~": (0x00, 0x00, 0x09, 0x16, 0x00, 0x00, 0x00),
    "|": (0x04, 0x04, 0x04, 0x04, 0x04, 0x04, 0x04),
    "\\": (0x10, 0x08, 0x08, 0x04, 0x02, 0x02, 0x01),
    "`": (0x08, 0x04, 0x00, 0x00, 0x00, 0x00, 0x00),
    "{": (0x06, 0x08, 0x08, 0x1C, 0x08, 0x08, 0x06),
    "}": (0x0C, 0x02, 0x02, 0x07, 0x02, 0x02, 0x0C),
    "\u2014": (0x00, 0x00, 0x00, 0x1F, 0x00, 0x00, 0x00),
    "\u00b7": (0x00, 0x00, 0x00, 0x04, 0x00, 0x00, 0x00),
    "\u2022": (0x00, 0x04, 0x0E, 0x0E, 0x0E, 0x04, 0x00),
}


class Sheet:
    """A 1024x1024 RGB canvas with a tiny text engine on top."""

    def __init__(self):
        self.buf = bytearray(bytes(PAPER) * (W * H))

    def _idx(self, x, y):
        return (y * W + x) * 3

    def dot(self, x, y, color):
        if 0 <= x < W and 0 <= y < H:
            i = self._idx(x, y)
            self.buf[i] = color[0]
            self.buf[i + 1] = color[1]
            self.buf[i + 2] = color[2]

    def box(self, x, y, w, h, color):
        for yy in range(y, y + h):
            if yy < 0 or yy >= H:
                continue
            base = self._idx(max(x, 0), yy)
            row = bytes(color) * (min(x + w, W) - max(x, 0))
            self.buf[base:base + len(row)] = row

    def hline(self, x, y, w, color, thick=1):
        self.box(x, y, w, thick, color)

    def vline(self, x, y, h, color, thick=1):
        self.box(x, y, thick, h, color)

    def glyph(self, x, y, ch, scale, color):
        rows = FONT[ch]
        for r in range(7):
            bits = rows[r]
            for c in range(5):
                if (bits >> (4 - c)) & 1:
                    self.box(x + c * scale, y + r * scale, scale, scale, color)

    def text(self, x, y, s, scale, color, bold=False):
        cx = x
        for ch in s:
            if ch not in FONT:
                raise ValueError("glyph missing for %r" % ch)
            self.glyph(cx, y, ch, scale, color)
            if bold:
                self.glyph(cx + 1, y, ch, scale, color)
            cx += 6 * scale
        return cx - x - scale

    def width(self, s, scale):
        return len(s) * 6 * scale - scale

    def wrap(self, s, scale, maxw):
        lines = []
        for chunk in s.split("\n"):
            words = chunk.split(" ")
            cur = ""
            for word in words:
                trial = word if not cur else cur + " " + word
                if self.width(trial, scale) <= maxw or not cur:
                    cur = trial
                else:
                    lines.append(cur)
                    cur = word
            if cur:
                lines.append(cur)
        return lines

    def para(self, x, y, s, scale, color, maxw, leading, bold=False):
        for line in self.wrap(s, scale, maxw):
            self.text(x, y, line, scale, color, bold=bold)
            y += leading
        return y

    def centred(self, y, s, scale, color, bold=False):
        x = (W - self.width(s, scale)) // 2
        self.text(x, y, s, scale, color, bold=bold)
        return x

    def globe(self, cx, cy, r, color):
        # Simple line globe: circle plus meridians and parallels.
        steps = 360
        for d in range(steps):
            import math
            a = 2 * math.pi * d / steps
            self.dot(int(cx + r * math.cos(a)), int(cy + r * math.sin(a)), color)
        for k in range(-2, 3):
            off = k * r // 3
            half = int((r * r - off * off) ** 0.5)
            self.vline(cx + off, cy - half, 2 * half, color)
        for k in (-1, 1):
            off = k * r // 2
            half = int((r * r - off * off) ** 0.5)
            self.hline(cx - half, cy + off, 2 * half, color)

    def png(self):
        raw = bytearray()
        for yy in range(H):
            raw.append(0)
            raw += self.buf[yy * W * 3:(yy + 1) * W * 3]
        comp = zlib.compress(bytes(raw), 9)

        def chunk(tag, data):
            out = struct.pack(">I", len(data)) + tag + data
            out += struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
            return out

        ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
        return (
            b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", comp)
            + chunk(b"IEND", b"")
        )


# ---------------------------------------------------------------- stories
# Every item below was checked against reporting published on 5 Dec 2026.
# Headlines are capped at 50 chars; column bodies at 100 chars (cols A/B)
# or 78 chars (col C, which carries six stories); briefs at 53 chars.

LEAD_HEAD = "F-16 DOWN IN THE GULF"
LEAD_SUB = "PILOT RESCUED AFTER CRASH NEAR HORMUZ"
LEAD_BODY = (
    "A US F-16 crashes near the Strait of Hormuz; its pilot is rescued "
    "with the help of a drone boat.\n"
    "Iran claims another US jet shot it down; Washington has not said how."
)

COLUMNS = [
    ("WORLD", [
        ("RUSSIA HITS KYIV FOR A FIFTH DAY",
         "At least 12 killed across Ukraine as missiles strike Kyiv and a "
         "dam on the Dnipro, officials say."),
        ("BLAST KILLS FIVE AT SAROV CENTRE",
         "An explosion at Russia's Sarov nuclear weapons research centre "
         "kills five people."),
        ("PAPUA RIOTS LEAVE 64 DEAD",
         "Two days of rioting in Indonesia's Papua leave 64 dead and 69 "
         "hurt; more than 11,100 flee homes."),
        ("23 MIGRANTS DIE OFF TUNISIA",
         "At least 23 migrants, among them four children, die as a boat "
         "sinks off the coast of Tunisia."),
        ("GUNMEN STRIKE PAKISTAN MINE",
         "Gunmen kill eight at Pakistan's Reko Diq mine camp and take "
         "hostages, including two Australians."),
    ]),
    ("AMERICAS & EUROPE", [
        ("BOLTON JAILED FOR SIX MONTHS",
         "Former US national security adviser John Bolton is sentenced to "
         "six months in prison."),
        ("HASAN EXECUTED BY FIRING SQUAD",
         "The US Army executes Fort Hood shooter Nidal Hasan by firing "
         "squad at Fort Hood, Texas."),
        ("WALTZ TO BE PRESS SECRETARY",
         "Trump names UN ambassador Mike Waltz as White House press "
         "secretary, starting on 1 January."),
        ("PENTAGON SEEKS $1.5 TRILLION",
         "Defence chief Pete Hegseth presses Congress to fund President "
         "Trump's $1.5 trillion defence budget."),
        ("MI6 CHIEF WARNS OF AI RISK",
         "MI6 chief Blaise Metreweli warns of 'potentially catastrophic' "
         "AI risks, urging West-China cooperation."),
    ]),
    ("TECH, SCIENCE & SPORT", [
        ("NVIDIA MISSES SEC FILING",
         "Nvidia misses its filing deadline on 'material weaknesses'; "
         "shares fall 7.8%."),
        ("BITCOIN SLIDES BELOW $42,000",
         "Bitcoin falls below $42,000 on Saturday after Friday's rout "
         "through $50,000."),
        ("CHINA SAMPLES AN ASTEROID",
         "China's Tianwen-2 samples asteroid Kamo'oalewa, the smallest "
         "body ever sampled."),
        ("HIV JAB REACHES ZAMBIA AT $40",
         "Generic lenacapavir, a twice-yearly HIV jab, reaches Zambia at "
         "$40 a year."),
        ("NSA WARNS ON ENCRYPTION",
         "The NSA and Big Tech warn that AI advances threaten today's "
         "encryption."),
        ("UNITED 3-1 COVENTRY",
         "Protests delay kick-off 95 minutes; Cunha's double seals "
         "United's 3-1 win."),
    ]),
]

BRIEFS = [
    "GAMBIA VOTES; BARROW SEEKS THIRD TERM",
    "IRAN: TEHRAN TARGETS US BASES, ARAGHCHI SAYS",
    "SAUDI ARABIA TO HIT BACK AT THE HOUTHIS",
    "TANKER ATTACKED NEAR FUJAIRAH",
    "RUSSIA SUMMONS UK AND FRENCH ENVOYS",
    "EU, UK, NATO: PUTIN MUST SET TALKS DATE",
    "DOHA FORUM FAULTS US-IRAN EXIT PLAN",
    "RUSSIAN DEAD ABOVE 600,000, MI6 SAYS",
    "FRANCE TO HALVE VISAS FOR RUSSIANS",
    "BELGIUM: BUDGET TALKS CALLED FOR MONDAY",
    "FLOODS HIT PERU AND ECUADOR",
    "GAZA MENINGITIS OUTBREAK QUADRUPLES",
    "CHEF DIES AFTER NEW YORK SUBWAY ATTACK",
    "BOLSONARO LEAVES HOSPITAL IN BRASILIA",
    "US JOBS: 6,000 LOST; RATE FALLS TO 4.0%",
    "INDIA'S IOC APPROVES $1.8BN PROJECTS",
    "TSMC BREAKS GROUND ON FIFTH ARIZONA FAB",
    "ALIBABA RELEASES OPEN QWEN4 MODEL",
    "CHINA SAID TO HAVE HACKED US AGENCIES",
    "ANTHROPIC PUBLISHES CAPABILITY METRICS",
    "CHROME TO DROP POPULAR CERTIFICATES",
    "CHELSEA BEAT LIVERPOOL; CITY HELD 1-1",
    "VILLA COME BACK FROM 3-0 TO DRAW 3-3",
    "ENGLAND, IRELAND WOMEN REACH WORLD CUP",
]

MARKETS = [
    "S&P 500 7,297 -1.5% · NASDAQ 24,187 -2.4% · DOW 50,761 -0.8% · VIX 21.67 +17%",
    "GOLD $3,783 · BITCOIN ABOUT $44,000 · BRENT $90.94 · 10-YEAR 5.02%",
]

TIMELINE = [
    "03:00 BITCOIN NEAR $43,900, DOWN 15% IN A DAY",
    "13:05 BITCOIN $41,400, DOWN 13.8% · 13:27 NSA WARNS AI THREATENS ENCRYPTION",
    "17:25 CHINA USES WATER CANNON · 19:15 GHANA, S. AFRICA NEAR WOMEN'S WORLD CUP",
]

MARGIN = 24
COL_W = 318
COL_X = [MARGIN, MARGIN + COL_W + 13, MARGIN + 2 * (COL_W + 13)]


def draw_masthead(pg):
    pg.globe(52, 44, 20, NAVY)
    pg.centred(14, "THE WORLD IN ONE DAY", 5, INK, bold=True)
    pg.centred(60, "SATURDAY 5 DECEMBER 2026", 3, RED, bold=True)
    pg.centred(92, "ALL THE NEWS THAT FITS ON ONE PAGE", 2, GREY)
    pg.hline(MARGIN, 110, W - 2 * MARGIN, INK, 2)


def draw_lead(pg):
    y = 120
    pg.box(MARGIN, y, 6, 104, RED)
    pg.text(MARGIN + 16, y, LEAD_HEAD, 3, INK, bold=True)
    pg.text(MARGIN + 16, y + 24, LEAD_SUB, 3, RED, bold=True)
    pg.para(MARGIN + 16, y + 52, LEAD_BODY, 2, INK, W - 2 * MARGIN - 16, 16)
    pg.hline(MARGIN, 230, W - 2 * MARGIN, INK, 2)


def draw_section(pg, x, y, label):
    pg.text(x, y, label, 2, NAVY, bold=True)
    pg.hline(x, y + 18, COL_W, NAVY, 2)
    return y + 26


def draw_story(pg, x, y, head, body, gap):
    y = pg.para(x, y, head, 2, INK, COL_W, 15, bold=True)
    y = pg.para(x, y + 2, body, 2, INK, COL_W, 14)
    return y + gap


def draw_columns(pg):
    top = 238
    for i, (label, stories) in enumerate(COLUMNS):
        x = COL_X[i]
        y = draw_section(pg, x, top, label)
        gap = 5 if len(stories) == 6 else 6
        for head, body in stories:
            y = draw_story(pg, x, y, head, body, gap)
        if i < 2:
            pg.vline(x + COL_W + 6, top, 500, RULE)


def draw_briefs(pg):
    y = 744
    pg.text(MARGIN, y, "IN BRIEF — MORE OF THE DAY", 2, NAVY, bold=True)
    pg.hline(MARGIN, y + 18, W - 2 * MARGIN, NAVY, 2)
    per = 8
    for col in range(3):
        x = COL_X[col]
        yy = y + 26
        for item in BRIEFS[col * per:(col + 1) * per]:
            pg.text(x, yy, "• " + item, 1, INK)
            yy += 13


def draw_markets(pg):
    y = 878
    pg.box(MARGIN, y, W - 2 * MARGIN, 52, PANEL)
    pg.text(MARGIN + 10, y + 6, "MARKETS — FRIDAY'S CLOSE, REPORTED TODAY", 2, NAVY, bold=True)
    pg.text(MARGIN + 10, y + 26, MARKETS[0], 2, INK)
    pg.text(MARGIN + 10, y + 42, MARKETS[1], 2, INK)
    pg.hline(MARGIN, y + 56, W - 2 * MARGIN, INK, 1)


def draw_timeline(pg):
    y = 936
    pg.text(MARGIN, y, "THE DAY IN UTC", 2, NAVY, bold=True)
    pg.hline(MARGIN, y + 18, W - 2 * MARGIN, NAVY, 2)
    yy = y + 26
    for line in TIMELINE:
        pg.text(MARGIN, yy, line, 2, INK)
        yy += 14


def draw_footer(pg):
    pg.hline(MARGIN, 1010, W - 2 * MARGIN, RULE, 1)
    pg.centred(
        1014,
        "COMPILED FROM REPORTS PUBLISHED ON SATURDAY 5 DECEMBER 2026 · ALL TIMES UTC",
        1, GREY)


def build():
    pg = Sheet()
    draw_masthead(pg)
    draw_lead(pg)
    draw_columns(pg)
    draw_briefs(pg)
    draw_markets(pg)
    draw_timeline(pg)
    draw_footer(pg)
    return pg.png()


def main():
    out = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out, exist_ok=True)
    data = build()
    with open(os.path.join(out, "entry.png"), "wb") as fh:
        fh.write(data)


if __name__ == "__main__":
    main()
