# 公式の栄養PDF → 商品ごとの栄養の一覧（dev/pdfdata/<chain>.json、公開してノートブックが読む）
# 使い方：python3 dev/pdfdata/parse_pdfs.py <chain> <pdf>
import sys, re, json, unicodedata, pdfplumber

NUM = r"(\d+(?:\.\d+)?)"
SIZES = ("小", "中", "大", "並", "並盛", "大盛", "特盛", "ご飯増量", "二枚盛", "S", "M", "L", "R")


def norm(s):
    s = unicodedata.normalize("NFKC", s or "")
    return re.sub(r"[\s　]", "", s)


def lines_of(pdf_path, y_tol=3):
    """ページごとに、文字の行（[(x0, text), ...]）を上から順に返す"""
    with pdfplumber.open(pdf_path) as pdf:
        for pi, pg in enumerate(pdf.pages):
            ws = pg.extract_words(x_tolerance=1.5, keep_blank_chars=False)
            rows = []
            for w in sorted(ws, key=lambda w: (w["top"], w["x0"])):
                if rows and abs(rows[-1][0] - w["top"]) <= y_tol:
                    rows[-1][1].append(w)
                else:
                    rows.append([w["top"], [w]])
            for top, ws_ in rows:
                yield pi, top, sorted([(w["x0"], w["text"]) for w in ws_])


def split_row(words, ncols):
    """行の中で、数字が ncols 個続く最初の場所を探す → (左の文字, 数字のリスト, 数字の最初のx)"""
    toks = [t for _, t in words]
    for i in range(len(toks) - ncols + 1):
        seg = toks[i:i + ncols]
        if all(re.fullmatch(r"\d+(?:\.\d+)?", t) for t in seg):
            return words[:i], [float(t) for t in seg], words[i][0]
    return None


def parse_simple(path, ncols, order, name_min_x=0, skip=(), alt=None):
    """1行に「名前 … 数字」が並ぶ表（ミスド・フレッシュネス・てんや・ケンタッキー）
    order：数字の並び（例 ("kcal","p","f","c","salt")）。'_' は読み飛ばす列"""
    out = []
    for pi, top, words in lines_of(path):
        r, od = split_row(words, ncols), order
        if not r and alt:
            r, od = split_row(words, alt[0]), alt[1]
        if not r: continue
        left, nums, x = r
        name = "".join(t for x0, t in left if x0 >= name_min_x)
        if not name or any(s in name for s in skip): continue
        if re.fullmatch(r"[\x20-\x7e]+", name): continue          # 英語の表の行は使わない
        row = {"name": name, "page": pi + 1}
        for k, v in zip(od, nums):
            if k != "_": row[k] = v
        out.append(row)
    return out


def parse_ohsho(path):
    """大阪王将：「商品名 … カロリー 食塩」。左端の縦書きの分類（x<40）は使わない"""
    out = []
    for pi, top, words in lines_of(path):
        ws = [(x, t) for x, t in words if x >= 40 and t not in ("●", "△")]
        if len(ws) < 3: continue
        if not (re.fullmatch(r"\d+", ws[-2][1]) and re.fullmatch(r"\d+\.\d", ws[-1][1])): continue
        name = "".join(t for x, t in ws[:-2])
        if not name or re.fullmatch(r"[\x20-\x7e]+", name): continue
        out.append({"name": name, "page": pi + 1, "kcal": float(ws[-2][1]), "salt": float(ws[-1][1])})
    return out


def parse_hamasushi(path):
    """はま寿司：「分類（x<85、何行かに1回だけ）｜商品名（x≈89）｜熱量（x≈265〜280）｜アレルゲン」"""
    out, cat = [], ""
    for pi, top, words in lines_of(path):
        left = "".join(t for x, t in words if x < 85)
        names = [(x, t) for x, t in words if 85 <= x < 255]
        kc = [t for x, t in words if 255 <= x < 285 and re.fullmatch(r"\d+", t)]
        if left and not re.search(r"分類", left):
            cat = left if not cat.endswith("…") else cat
        if not names or not kc: continue
        name = "".join(t for x, t in names)
        if "商品名" in name: continue
        out.append({"name": name, "page": pi + 1, "cat": cat, "kcal": float(kc[0])})
    return out


def parse_wendys(path):
    """ウェンディーズ・ファーストキッチン：pdftotext -layout の行末「熱量 たんぱく質 脂質 炭水化物 糖質 食物繊維 食塩」。
    千の位が「1, 119」と名前の後ろに割れるので戻す。アレルギーの記号は消す"""
    import subprocess
    txt = subprocess.run(["pdftotext", "-layout", path, "-"], capture_output=True, text=True).stdout
    out = []
    for l in txt.splitlines():
        m = re.search(r"((?:[\d.]+|―|-)\s+){6}[\d.―-]+\s*$", l)
        if not m: continue
        nums = l[m.start():].split()
        name = re.sub(r"[▲△○★※]", "", l[:m.start()]).strip()
        name = re.sub(r"\s+", " ", name)
        k = re.search(r"\s(\d),$", name)
        if k: nums[0] = k.group(1) + nums[0]; name = name[:k.start()].strip()
        f = lambda v: None if v in ("―", "-") else float(v)
        if not name or f(nums[0]) is None: continue
        out.append({"name": name, "kcal": f(nums[0]), "p": f(nums[1]), "f": f(nums[2]), "c": f(nums[3]),
                    "fiber": f(nums[5]), "salt": f(nums[6])})
    return out


def parse_yude(path):
    """ゆで太郎：「名称 売価 深夜価格 (テイクアウト…) 温kcal 冷kcal」。熱量は温・冷（どちらかが―）"""
    import subprocess
    txt = subprocess.run(["pdftotext", "-layout", path, "-"], capture_output=True, text=True).stdout
    out = []
    for l in txt.splitlines():
        if "円" not in l: continue
        m = re.match(r"^\s*(?:\S\s{2,})?(?:\S\s{2,})?(.+?)\s+(\d+)円\s+(\d+)円(.*)$", l)
        if not m: continue
        name = re.sub(r"\s+", " ", m.group(1)).strip()
        rest = re.sub(r"[●]", " ", m.group(4))
        rest = re.sub(r"[\d,]+円", " ", rest)
        toks = [t for t in rest.split() if re.fullmatch(r"[\d,]+|[―－]", t)]
        nums = [None if t in ("―", "－") else float(t.replace(",", "")) for t in toks]
        out.append({"name": name, "price": int(m.group(2)), "price_night": int(m.group(3)), "tail": nums})
    return out


def parse_veloce(path):
    """ベローチェ：日本語の名前の行のすぐ後に「英語名 kcal P F C 食塩 ●…」の行。サンドイッチ・陳列パンは関東→関西→福岡の順に並ぶので、同じ名前は最初（関東）を使う"""
    import pypdf      # pdftotext だと数字が1つずつの行に分かれるので pypdf の文字の順で読む
    txt = "\n".join(p.extract_text() for p in pypdf.PdfReader(path).pages)
    L = [l.strip() for l in txt.splitlines()]
    out, seen = [], set()
    for i in range(1, len(L)):
        m = re.search(r"\s([\d,]+)\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)(?:\s+●.*)?$", " " + L[i])
        if not m or not re.search(r"[A-Za-z]", L[i]): continue
        name = L[i - 1]
        if not re.search(r"[ぁ-んァ-ヶ一-龥]", name): continue
        if re.search(r"関西|福岡|広島|名古屋|コトチカ", name): continue
        name = re.sub(r"\s*[（(]関東[/／]仙台[)）]\s*$", "", name).replace("　", " ")
        if name in seen: continue
        seen.add(name)
        v = [float(x.replace(",", "")) for x in m.groups()]
        out.append({"name": name, "kcal": v[0], "p": v[1], "f": v[2], "c": v[3], "salt": v[4]})
    return out


def parse_hanamaru(path):
    """はなまるうどん：サイズ（小・中・大）の行が並び、商品名はその間の行にある"""
    out, block, pending = [], [], []
    def flush():
        nonlocal block, pending
        if block:
            name = "".join(pending) or block[0].get("_name", "")
            for b in block:
                b["name"] = b.pop("_name", "") or name
                if not b["name"]: b["name"] = name
            out.extend(block)
        block, pending = [], []
    for pi, top, words in lines_of(path):
        r = split_row(words, 5)
        if not r:
            txt = "".join(t for x0, t in words if 120 < x0 < 330)
            if txt and not re.search(r"メニュー|熱量|kcal|栄養|アレルギ|情報|改定|ｇ|（|\(1食", txt) or (txt and block and txt.startswith("（")):
                pending.append(txt)
            continue
        left, nums, x = r
        size = left[-1][1] if left and left[-1][1] in SIZES else None
        name_here = "".join(t for x0, t in left if 120 < x0 and t not in SIZES and not re.fullmatch(r"\d+[gｇ]|\d+cc|\d+枚|\d+個|本店|国産米", t))
        if size in ("小", "並", "並盛", "S") or not size:
            flush()
        row = {"size": size, "kcal": nums[0], "p": nums[1], "f": nums[2], "c": nums[3], "salt": nums[4], "page": pi + 1, "_name": name_here}
        block.append(row)
        if name_here: pending.insert(0, name_here) if not pending else None
        if not size: flush()
    flush()
    return out


if __name__ == "__main__":
    chain, path = sys.argv[1], sys.argv[2]
    if chain == "hanamaru":
        rows = parse_hanamaru(path)
    elif chain == "misterdonut":
        rows = parse_simple(path, 5, ("kcal", "p", "f", "c", "salt"))
    elif chain == "freshness":
        rows = parse_simple(path, 7, ("kcal", "p", "f", "c", "_", "fiber", "salt"), alt=(6, ("kcal", "p", "f", "c", "fiber", "salt")))
    elif chain == "tenya":
        rows = parse_simple(path, 5, ("kcal", "p", "f", "c", "salt"))
    elif chain == "ohsho":
        rows = parse_ohsho(path)
    elif chain == "hamasushi":
        rows = parse_hamasushi(path)
    elif chain == "wendys":
        rows = parse_wendys(path)
    elif chain == "veloce":
        rows = parse_veloce(path)
    elif chain == "yude":
        rows = parse_yude(path)
    elif chain == "kfc":
        rows = parse_simple(path, 6, ("g", "kcal", "p", "f", "c", "_"))
    for r in rows: r["key"] = norm(r["name"])
    print(json.dumps(rows[:8], ensure_ascii=False))
    print(len(rows))
    json.dump({"chain": chain, "source": path.split("/")[-1], "rows": rows}, open(f"/home/claude/gohan-navi/dev/pdfdata/{chain}.json", "w"), ensure_ascii=False, indent=0)
