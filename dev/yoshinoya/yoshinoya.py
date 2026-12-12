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


# ---------- Webの価格・写真と結びつける ----------
# ノートブックの共通セルの get() / num() / re / BeautifulSoup / S を使う
import unicodedata
YS = "https://www.yoshinoya.com"
YS_PDF = YS + "/pdf/allergy/"
YS_CATS = ["gentei", "gyudon", "menset", "yoshinoyanodon", "karaage", "set", "yoshinomi", "curry", "unajyu", "morningset", "sidemenu"]   # お子様（kids）は使わない
YS_SKIP = re.compile(r"ファミリーパック|油そば|坦々|ビール|冷酒|温め直し|お子様|ハイボール|サワー")
YS_ALIAS = {"クワトロチーズ": "チーズ", "特製とろろ": "とろろ", "鬼おろしポン酢": "鬼おろしポン酢", "サラダセット": "ミニサラダセット",
            "特朝定食": "特朝定食(鮭)", "焼魚定食": "焼魚定食(鮭)", "から揚げ単品(1個)": "から揚げ", "牛スンドゥブチゲ鍋": "牛スンドゥブチゲ",
            "ねぎ玉": "ねぎ玉子", "とん汁": "豚汁", "牛スンドゥブチゲ鍋膳": "牛スンドゥブチゲ御膳"}
# 「チーズ牛丼」「鬼おろしポン酢から揚げ丼」のような、トッピング＋元の丼は足し算で作る
YS_TOPS = ["肉味噌ねぎ", "特製とろろ", "明太高菜マヨ", "鬼おろしポン酢", "肉だく", "ねぎだく", "ねぎ玉", "チーズ", "キムチ", "ねぎラー油"]
YS_TOP_PDF = {"特製とろろ": "とろろ", "肉だく": "肉だく(牛小鉢)", "ねぎ玉": "ねぎ玉子"}


def ys_norm(s):
    s = unicodedata.normalize("NFKC", s or "")
    s = re.sub(r"\s", "", s)
    s = re.sub(r"\((単品|タレ・カラシ・ネギ含む|マヨソース含む|マヨソースを含む)\)", "", s)
    return s


def ys_index(rows):
    idx = {}
    for r in rows:
        n = ys_norm(r["name"])
        if n.startswith("(沖縄)") or n.startswith("ブルーシール"): continue      # 沖縄だけの商品
        idx.setdefault(n, {}).setdefault(unicodedata.normalize("NFKC", r["size"]), r)
    return idx


def ys_lookup(idx, name, size):
    n = ys_norm(name)
    n = YS_ALIAS.get(n, n)
    size = unicodedata.normalize("NFKC", size or "")
    def pick(t):
        if size in t: return t[size]
        if size == "" and "並盛" in t: return t["並盛"]          # Webで値段が1つだけ（カレー・ご飯・鍋膳）は並盛
        if size == "" and len(t) == 1: return next(iter(t.values()))
        if len(t) == 1 and "" in t and re.match(r"^\d+個$", size): return t[""]
        return None
    if n in idx: return pick(idx[n])
    m = re.match(r"^(.+?)セット$", n)                             # キムチセット＝キムチ＋みそ汁
    if m and m.group(1) in idx and "みそ汁" in idx:
        a = pick(idx[m.group(1)]) or idx[m.group(1)].get("1個"); b = idx["みそ汁"].get("")
        return ys_sum([a, b])
    for t in sorted(YS_TOPS, key=len, reverse=True):
        if n.startswith(t) and n[len(t):] in idx:
            tn = ys_norm(YS_TOP_PDF.get(t, t)); tn = YS_ALIAS.get(tn, tn)
            if tn in idx: return ys_sum([pick(idx[n[len(t):]]), idx[tn].get("") or next(iter(idx[tn].values()))])
    return None


def ys_sum(parts):
    if not parts or any(p is None for p in parts): return None
    return {k: round(sum(p[k] for p in parts), 1) for k in ("kcal", "p", "f", "c", "salt")}


def ys_page(url):
    html = get(url)
    if not html: return None
    soup = BeautifulSoup(html, "html.parser")
    h1 = soup.select_one("h1")
    name = h1.get_text(strip=True) if h1 else soup.title.get_text().split("|")[0].strip()
    og = soup.select_one('meta[property="og:image"]')
    t = soup.select_one(".menu__price__table")                      # 1つ目が店内価格（2つ目はテイクアウト）
    prices = []
    for w in (t.select(".menu__price__wrapper") if t else []):
        lab, pin = w.select_one(".menu__label"), w.select_one(".menu__price__taxin")
        if pin and num(pin.get_text(strip=True)) is not None:
            prices.append(((lab.get_text(strip=True) if lab else ""), int(num(pin.get_text(strip=True)))))
    return {"name": name, "img": og["content"] if og else "", "prices": prices}


def ys_role(name, cat):
    n = ys_norm(name)
    if cat == "sidemenu":
        if n == "ご飯": return "ごはん"
        if re.search(r"汁$", n): return "汁物"
        if re.search(r"セット$", n): return "サイドセット"
        if re.search(r"^(肉味噌ねぎ|特製とろろ|明太高菜マヨ|ねぎだく|玉子|半熟玉子|ねぎ玉子|クワトロチーズ|鬼おろしポン酢|ねぎラー油|のり)$", n): return "トッピング"
        return "サイド"
    return "メイン"


def ys_fetch():
    r = S.get(YS_PDF, timeout=30)
    open("yoshinoya_nutrition.pdf", "wb").write(r.content)
    idx = ys_index(ys_parse_pdf("yoshinoya_nutrition.pdf"))
    items, seen, miss = [], set(), []
    for c in YS_CATS:
        h = get(f"{YS}/menu/{c}/")
        if not h: continue
        links = list(dict.fromkeys(re.findall(rf'href="((?:{YS})?/menu/{c}/[^"/#?]+/)"', h)))
        print(f"  {c}: {len(links)}品")
        for u in links:
            u = u if u.startswith("http") else YS + u
            if u in seen: continue
            seen.add(u)
            pg = ys_page(u)
            if not pg or not pg["prices"] or YS_SKIP.search(pg["name"]): continue
            role = ys_role(pg["name"], c)
            n = ys_norm(pg["name"])
            for size, price in pg["prices"]:
                v = ys_lookup(idx, pg["name"], size)
                if not v: miss.append(f"{pg['name']} [{size}]"); continue
                sz = size if size and not re.match(r"^\d+個$", size) else ""
                slug = u.rstrip("/").split("/")[-1]
                teishoku = role == "メイン" and re.search(r"定食|膳|セット$", n) is not None
                items.append({"id": f"ys-{slug}" + (f"-{sz}" if sz else ""), "name": pg["name"], "size": sz or None, "price": price,
                              "kcal": v["kcal"], "p": v["p"], "f": v["f"], "c": v["c"], "salt": v["salt"], "fiber": None,
                              "cat": c, "role": role, "img": pg["img"], "url": u,
                              "rice": role == "メイン" and not re.search(r"皿$|鍋\(単品\)|単品\)$", n),
                              "miso": teishoku,                                         # 定食・膳・朝食はみそ汁付き
                              "isMiso": role == "汁物" or (role == "サイドセット"),       # みそ汁・とん汁・〜セット（みそ汁付き）
                              "daypart": ["朝"] if c == "morningset" else []})
    print("  栄養が見つからなかったもの:", miss)
    return items
