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
    elif chain == "kfc":
        rows = parse_simple(path, 6, ("g", "kcal", "p", "f", "c", "_"))
    for r in rows: r["key"] = norm(r["name"])
    print(json.dumps(rows[:8], ensure_ascii=False))
    print(len(rows))
    json.dump({"chain": chain, "source": path.split("/")[-1], "rows": rows}, open(f"/home/claude/gohan-navi/dev/pdfdata/{chain}.json", "w"), ensure_ascii=False, indent=0)
