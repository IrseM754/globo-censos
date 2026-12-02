"""Minimal PDF text extractor for simple office-generated PDFs (Armstat census tables): one item
(page, x, y, vertical, text) per text-showing operator, with the text decoded through the font's ToUnicode map
(Type0/Identity-H fonts) or as cp1252 (simple TrueType fonts). Unlike `pdftotext -raw`, it keeps the position of
every string, so rotated column headers can be ordered by x and numbers written with a space as thousands
separator ("132 925") stay one item. Standard library only; uncompressed or FlateDecode streams; no object streams.
"""
import re, zlib

def _objs(b):
    """{object number: body}, including objects stored in object streams (/Type/ObjStm)."""
    objs = {int(m.group(1)): m.group(2) for m in re.finditer(rb"(?<!\d)(\d+) 0 obj(.*?)endobj", b, re.S)}
    for o in list(objs.values()):
        if re.search(rb"/Type\s*/ObjStm", o):
            data = _stream(o)
            first = int(re.search(rb"/First\s+(\d+)", o).group(1))
            nums = [int(x) for x in data[:first].split()]
            pairs = list(zip(nums[::2], nums[1::2]))
            for i, (num, off) in enumerate(pairs):
                end = pairs[i + 1][1] if i + 1 < len(pairs) else len(data) - first
                objs.setdefault(num, data[first + off:first + end])
    return objs


def _pages(objs):
    """Page object numbers in reading order (page tree from the catalog)."""
    root = next(o for o in objs.values() if re.search(rb"/Type\s*/Catalog", o))
    out, todo = [], [_ref(root, b"Pages")]
    while todo:
        o = objs[todo.pop(0)]
        kids = re.search(rb"/Kids\s*\[([^\]]*)\]", o)
        if kids:
            todo = [int(r) for r in re.findall(rb"(\d+) 0 R", kids.group(1))] + todo
        else:
            out.append(next(k for k, v in objs.items() if v is o))
    return out

def _stream(o):
    m = re.search(rb"stream\r?\n(.*?)\r?\nendstream", o, re.S)
    return zlib.decompress(m.group(1)) if b"FlateDecode" in o[:m.start()] else m.group(1)

def _ref(o, key):
    m = re.search(rb"/" + key + rb"\s*(\d+) 0 R", o)
    return int(m.group(1)) if m else None

def _cmap(data):
    m = {}
    for blk in re.findall(rb"beginbfchar(.*?)endbfchar", data, re.S):
        for a, u in re.findall(rb"<([0-9A-Fa-f]+)>\s*<([0-9A-Fa-f]+)>", blk):
            m[int(a, 16)] = bytes.fromhex(u.decode()).decode("utf-16-be")
    for blk in re.findall(rb"beginbfrange(.*?)endbfrange", data, re.S):
        for a, z, u in re.findall(rb"<([0-9A-Fa-f]+)>\s*<([0-9A-Fa-f]+)>\s*<([0-9A-Fa-f]+)>", blk):
            base = int(u, 16)
            for i, c in enumerate(range(int(a, 16), int(z, 16) + 1)):
                m[c] = chr(base + i)
    return m

def _font_refs(objs, pk):
    """[(resource name, object number)] of the fonts of page `pk` (inline, indirect or inherited resources)."""
    o = objs[pk]
    while True:
        res = re.search(rb"/Resources\s*(\d+) 0 R", o)
        body = objs[int(res.group(1))] if res else o
        font = re.search(rb"/Font\s*(\d+) 0 R", body)
        fd = objs[int(font.group(1))] if font else (re.search(rb"/Font\s*<<(.*?)>>", body, re.S) or [None, None])[1]
        if fd is not None:
            return [(n, int(r)) for n, r in re.findall(rb"/(\w+)\s+(\d+) 0 R", fd)]
        parent = _ref(o, b"Parent")
        if parent is None:
            return []
        o = objs[parent]


TOKEN = re.compile(rb"\((?:\.|[^\)])*\)|<[0-9A-Fa-f\s]*>|\[|\]|/[^\s/\[\]()<>]+|[-+]?\d*\.?\d+|[A-Za-z'\"*]+")

def _lit(s):
    s = s[1:-1]
    out, i = bytearray(), 0
    esc = {b"n": 10, b"r": 13, b"t": 9, b"b": 8, b"f": 12, b"(": 40, b")": 41, b"\\": 92}
    while i < len(s):
        c = s[i:i + 1]
        if c == b"\\":
            n = s[i + 1:i + 2]
            if n in esc:
                out.append(esc[n]); i += 2
            elif n.isdigit():
                j = i + 1
                while j < len(s) and j < i + 4 and s[j:j + 1].isdigit():
                    j += 1
                out.append(int(s[i + 1:j], 8) & 255); i = j
            else:
                i += 2
        else:
            out.append(s[i]); i += 1
    return bytes(out)

def extract(path) -> list[tuple[int, float, float, bool, str]]:
    b = open(path, "rb").read()
    objs = _objs(b)
    pages = _pages(objs)
    out = []
    for pno, pk in enumerate(pages):
        po = objs[pk]
        fonts = {}
        for name, ref in _font_refs(objs, pk):
            fo = objs[ref]
            tu = _ref(fo, b"ToUnicode")
            fonts[name] = ("cid", _cmap(_stream(objs[tu]))) if b"Type0" in fo else ("simple", None)
        cref = re.search(rb"/Contents\s*(\[[^\]]*\]|\d+ 0 R)", po).group(1)
        data = b"".join(_stream(objs[int(r)]) for r in re.findall(rb"(\d+) 0 R", cref))
        stack, font, tm, tlm, tl, saved = [], None, [1, 0, 0, 1, 0, 0], [1, 0, 0, 1, 0, 0], 0, []
        def show(parts):
            kind, cmap = fonts.get(font, ("simple", None))
            txt = ""
            for p in parts:
                if isinstance(p, (int, float)):
                    if p < -200: txt += " "
                    continue
                raw = bytes.fromhex(p[1:-1].decode()) if p.startswith(b"<") else _lit(p)
                if kind == "cid":
                    txt += "".join(cmap.get(int.from_bytes(raw[i:i + 2], "big"), "") for i in range(0, len(raw), 2))
                else:
                    txt += raw.decode("cp1252", errors="replace")
            out.append((pno, round(tm[4], 1), round(tm[5], 1), abs(tm[1]) > 0.5, txt))
        def td(tx, ty):
            nonlocal tm, tlm
            a, bb, c, d, e, f = tlm
            tlm = [a, bb, c, d, tx * a + ty * c + e, tx * bb + ty * d + f]
            tm = list(tlm)
        for tok in TOKEN.findall(data):
            if tok == b"[":
                stack.append("["); continue
            if tok == b"]":
                arr = []
                while stack and stack[-1] != "[":
                    arr.insert(0, stack.pop())
                stack.pop(); stack.append(arr); continue
            if tok[:1] in b"(<" or tok[:1] == b"/" or re.fullmatch(rb"[-+]?\d*\.?\d+", tok):
                if tok[:1] in b"(</":
                    stack.append(tok)
                else:
                    stack.append(float(tok))
                continue
            op = tok
            if op == b"q":
                saved.append(font)
            elif op == b"Q":
                font = saved.pop() if saved else font
            elif op == b"BT":
                tm, tlm = [1, 0, 0, 1, 0, 0], [1, 0, 0, 1, 0, 0]
            elif op == b"Tf":
                font = stack[-2][1:]
            elif op == b"Tm":
                tm = [float(x) for x in stack[-6:]]; tlm = list(tm)
            elif op in (b"Td", b"TD"):
                if op == b"TD": tl = -stack[-1]
                td(stack[-2], stack[-1])
            elif op == b"TL":
                tl = stack[-1]
            elif op == b"T*":
                td(0, -tl)
            elif op == b"Tj":
                show([stack[-1]])
            elif op == b"TJ":
                show(stack[-1])
            elif op in (b"'", b'"'):
                td(0, -tl); show([stack[-1]])
            stack = []
    return out
