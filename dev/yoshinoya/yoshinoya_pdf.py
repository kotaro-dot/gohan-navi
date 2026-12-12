# --- 吉野家 栄養PDF（/pdf/allergy/）の読み取り：日本語のページ（「吉野家メニュー」の表）だけ使う ---
# 列の位置（PDFの座標）：名前 180〜515、サイズ 515〜615、熱量 615〜690、たんぱく質 725〜795、脂質 820〜890、炭水化物 905〜985、食塩 1030〜1085
import re
import pdfplumber

YS_COLS = [(615, 690), (725, 795), (820, 890), (905, 985), (1030, 1085)]
YS_SIZE = re.compile(r"^(小盛|並盛|アタマの大盛|大盛|特盛|超特盛|一枚盛|二枚盛|三枚盛|三人前|四人前|3人前|4人前|ご飯増量|肉2倍盛|肉増量|ミニ|[0-9０-９]+(P|Ｐ|個|本|袋|皿|ｇ|g|パック)|[1１]パック|1杯|１P|1皿)$")
YS_NUM = re.compile(r"^[\d,]+(\.\d+)?$")


def ys_parse_page(p, pno):
    ws = p.extract_words(keep_blank_chars=False)
    ws = [w for w in ws if not (len(w["text"]) == 1 and 150 <= w["x0"] < 225)]   # 縦書きの分類（丼・定食・朝定食・単品…）は名前に入れない
    # 名前の欄の区切り線（細い長方形）
    seps = sorted({round(r["top"], 1) for r in p.rects if (r["bottom"] - r["top"]) < 3 and r["x0"] <= 240 and r["x1"] >= 500})
    def cell(y):
        lo = max([s for s in seps if s <= y], default=0); hi = min([s for s in seps if s > y], default=p.height)
        return lo, hi
    # 数値の行
    rows = {}
    for w in ws:
        for ci, (a, b) in enumerate(YS_COLS):
            if a <= w["x0"] < b and YS_NUM.match(w["text"]):
                rows.setdefault(round(w["top"] / 3), {}).setdefault(ci, []).append(w)
    out = []
    for key in sorted(rows):
        r = rows[key]
        if len(r) != 5: continue
        top = min(w["top"] for c in r.values() for w in c)
        vals = []
        for ci in range(5):
            t = "".join(w["text"] for w in sorted(r[ci], key=lambda w: w["x0"])).replace(",", "")
            try: vals.append(float(t))
            except ValueError: vals = None; break
        if not vals: continue
        size = "".join(w["text"] for w in sorted([w for w in ws if 515 <= w["x0"] < 615 and abs(w["top"] - top) <= 6], key=lambda w: w["x0"]))
        # 名前の欄で、サイズの欄より左から始まる文字（「玉子セット」「から揚げ 1個」のような1行の商品）
        left = "".join(w["text"] for w in sorted([w for w in ws if 180 <= w["x0"] < 515 and abs(w["top"] - top) <= 6 and w["x1"] > 515], key=lambda w: w["x0"]))
        lo, hi = cell(top + 4)
        lines = {}
        for w in ws:
            if 180 <= w["x0"] < 515 and lo <= w["top"] < hi and w["x1"] <= 600:
                lines.setdefault(round(w["top"] / 4), []).append(w)
        texts = []
        for k in sorted(lines):
            t = "".join(w["text"] for w in sorted(lines[k], key=lambda w: w["x0"]))
            if "※" in t: break                       # 注意書きから下は名前ではない
            texts.append(t)
        name = "".join(texts)
        item = None
        if size and not YS_SIZE.match(size):          # サイズの欄に商品名が入っている行（朝定食・セットなど）
            item = (left + size).strip()
            m = re.match(r"^(.+?)\s*([0-9０-９]+個)$", item)
            if m: item, size = m.group(1), m.group(2)
            else: size = ""
        out.append({"page": pno, "group": name, "name": item or name, "size": size, "top": top,
                    "kcal": vals[0], "p": vals[1], "f": vals[2], "c": vals[3], "salt": vals[4]})
    return out


def ys_parse_pdf(path):
    out = []
    with pdfplumber.open(path) as pdf:
        for pno, p in enumerate(pdf.pages, 1):
            txt = p.extract_text() or ""
            if "メニュー別・栄養成分・アレルギー物質一覧" not in txt or "（kcaｌ）" not in txt: continue   # 英語・中国語・韓国語のページは使わない
            out += ys_parse_page(p, pno)
    return out
