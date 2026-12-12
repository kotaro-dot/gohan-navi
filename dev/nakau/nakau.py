# --- なか卯（栄養は公式PDF、価格・写真は商品ページ。ごはん・麺の量ごとに1商品として扱う） ---
# ノートブックの共通セルの get() / num() / re / BeautifulSoup / S を使う。PDFの読み取りは pdfplumber
# PDFの表の作りはすき家と同じ（同じ会社）なので、すき家の読み取り方をそのまま使う
import unicodedata
import pdfplumber

NK = "https://www.nakau.co.jp"
NK_PDF = "https://images.zensho.co.jp/materials/nakau/allergen/nutrition.pdf"
NK_CATS = {1: "don", 2: "don", 3: "udon", 8: "don", 9: "side", 7: None, 6: "morning"}   # 5（お子様）は使わない。7（おすすめ）はほかと重なる
NK_HEADER = {"カテゴリー", "メニュー", "サイズ", "メニューカロリー"}
NK_NUM = re.compile(r"^-?\d+(\.\d+)?$")
NK_SIZE_ORDER = ["小盛", "小", "並盛", "並", "大盛", "大", "特盛", "特", "豪快盛", "2倍盛", "1個", "2個", "3個", "4個", "5個"]
def nk_rank(s): return NK_SIZE_ORDER.index(s) if s in NK_SIZE_ORDER else 99


def nk_parse_page(p, pno):
    hl = [r for r in p.rects if (r["bottom"] - r["top"]) < 2.5 and (r["x1"] - r["x0"]) > 300]
    menu_b = sorted({round(r["top"], 1) for r in hl if r["x0"] <= 101})
    cat_b = sorted({round(r["top"], 1) for r in hl if r["x0"] <= 53})
    ws = [w for w in p.extract_words() if w["text"] not in NK_HEADER]

    def interval(bounds, y):
        return (max([b for b in bounds if b <= y], default=160.0),
                min([b for b in bounds if b > y], default=p.height))

    # 1) 数値5つの行を集める
    buckets = {}
    for w in ws:
        if w["x0"] > 262 and NK_NUM.match(w["text"]):
            buckets.setdefault(round(w["top"]), []).append(w)
    merged = []
    for k in sorted(buckets):
        if merged and k - merged[-1][0] <= 2:
            merged[-1][1].extend(buckets[k])
        else:
            merged.append([k, list(buckets[k])])
    rows = []
    for top, cells in merged:
        if len(cells) != 5:
            continue
        cells.sort(key=lambda w: w["x0"])
        size = "".join(w["text"] for w in ws if 211 <= w["x0"] < 262 and abs(w["top"] - top) <= 3).strip()
        rows.append({"top": top, "size": size, "v": [float(c["text"]) for c in cells]})

    # 2) 同じ商品のサイズ違いを「ひとまとまり（run）」にする
    runs = []
    for r in rows:
        r["grp"] = interval(menu_b, r["top"] + 4)
        if (runs and r["size"] and runs[-1][-1]["size"] and runs[-1][-1]["grp"] == r["grp"]
                and nk_rank(r["size"]) > nk_rank(runs[-1][-1]["size"]) and r["top"] - runs[-1][-1]["top"] < 14):
            runs[-1].append(r)
        else:
            runs.append([r])

    # 3) 商品名の行（名前列のテキスト）
    name_ws = sorted([w for w in ws if 100 <= w["x0"] < 211], key=lambda w: (w["top"], w["x0"]))
    lines = []
    for w in name_ws:
        if lines and abs(w["top"] - lines[-1]["top"]) <= 2:
            lines[-1]["ws"].append(w)
        else:
            lines.append({"top": w["top"], "ws": [w]})
    for L in lines:
        L["text"] = "".join(w["text"] for w in L["ws"])
        L["mid"] = L["top"] + 5

    out = []
    for run in runs:
        lo, hi = run[0]["grp"]
        cand = [L for L in lines if lo <= L["mid"] < hi]
        runs_in_grp = sum(1 for rr in runs if rr[0]["grp"] == (lo, hi))
        if runs_in_grp == 1:
            name = "".join(L["text"] for L in cand)          # 区切り線で囲まれた1商品（折り返しも連結）
        else:
            c = (run[0]["top"] + run[-1]["top"]) / 2 + 4      # 区切り線のない連続行：一番近い名前
            name = min(cand, key=lambda L: abs(L["mid"] - c))["text"] if cand else ""
        clo, chi = interval(cat_b, run[0]["top"] + 4)
        cat = "".join(w["text"] for w in sorted([w for w in ws if w["x0"] < 99 and clo <= (w["top"] + w["bottom"]) / 2 < chi],
                                               key=lambda w: w["top"]))
        for r in run:
            v = r["v"]
            out.append({"page": pno, "cat": cat, "name": name.strip(), "size": r["size"],
                        "kcal": v[0], "p": v[1], "f": v[2], "c": v[3], "salt": v[4]})
    return out


def nk_parse_pdf(path):
    out = []
    with pdfplumber.open(path) as pdf:
        for pno, p in enumerate(pdf.pages, 1):
            out += nk_parse_page(p, pno)
    # カテゴリが空の行は後ろ（同じページ）→前から補う
    for i, r in enumerate(out):
        if not r["cat"]:
            for j in list(range(i + 1, len(out))) + list(range(i - 1, -1, -1)):
                if out[j]["cat"] and (j < i or out[j]["page"] == r["page"]):
                    r["cat"] = out[j]["cat"]; break
    return out




# ---------- 名前・サイズをそろえる ----------
def nk_norm(s):
    s = unicodedata.normalize("NFKC", s or "")
    s = re.sub(r"[〜~～]", "~", s)
    s = re.sub(r"\(単品\)|\s", "", s)
    return s

NK_ALIAS = {"ごはん": "ライス", "京風つけもの": "つけもの", "青ネギ": "追加青ネギ", "こだわり卵のプリン": "こだわり卵のプリン(カスタード)",
            "ミルク葛アイス(ごろっと苺)シングル": "ミルク葛アイス(ごろっと苺)", "ミルク葛アイス(ごろっと苺)ダブル": "Wミルク葛アイス(ごろっと苺)",
            "痺辛麻辣(白髪ねぎ)": "痺辛麻辣", "わさびマヨ(オニオン)": "わさびマヨ", "とん汁": "具だくさんとん汁", "卵": "こだわり卵",
            "温小うどん": "はいからうどん|小", "冷小うどん": "冷やしはいからうどん|小"}
NK_ADDONS = ["鶏小鉢", "牛小鉢", "納豆", "ベーコン"]     # 朝食の「〜納豆朝食」などは、元の朝食＋小鉢で計算する


def nk_size(s):
    s = nk_norm(s)
    s = re.sub(r"^ごはん", "", s)
    return s


def nk_index(rows):
    idx = {}
    for r in rows:
        if r["name"].startswith("＋"): continue                  # 「＋ごはん小盛」の行は読み取りが崩れるので使わない
        t = idx.setdefault(nk_norm(r["name"]), {})
        t.setdefault(nk_size(r["size"]), r)                      # 同じサイズが2回出たら最初の行
    return idx


def nk_lookup(idx, name, size=""):
    """名前とサイズ → 栄養（見つからなければ None）。朝食の派生や「X＋ごはん(小盛)」は足し算で作る"""
    n = nk_norm(name)
    a = NK_ALIAS.get(n, n)
    if "|" in a: a, size = a.split("|")
    n = a
    m = re.match(r"^(.+?)(\d個)$", n)                           # 鶏から1個 → 鶏から の 1個
    if m and m.group(1) in idx and m.group(2) in idx[m.group(1)]: return idx[m.group(1)][m.group(2)]
    if m and m.group(1) in idx and len(idx[m.group(1)]) == 1: return next(iter(idx[m.group(1)].values()))   # とり天2個
    m = re.match(r"^(.+?)ベーコンエッグ\+ごはん\(小盛\)$", n)
    if m:
        base = nk_lookup(idx, m.group(1) + "ベーコンエッグ", size); rice = nk_lookup(idx, "ライス", "小盛")
        return nk_sum([base, rice])
    m = re.match(r"^(.+?)\((小盛|並盛|大盛|特盛|豪快盛|ごはん小盛)\)$", n)    # 天然いくら丼(並盛)・カツ丼(ごはん小盛)
    if m: n, size = m.group(1), nk_size(m.group(2))
    m = re.match(r"^(.+?)\((小|並|大)\)$", n)                     # はいからうどん(小)
    if m: n, size = m.group(1), m.group(2)
    size = nk_size(size)
    if n in idx:
        t = idx[n]
        if size in t: return t[size]
        if len(t) == 1 and (size == "" or size == n): return next(iter(t.values()))
        return None
    m = re.match(r"^(.+?)ベーコンエッグ$", n)
    if m and (m.group(1) + "&ベーコンエッグ") in idx: return nk_lookup(idx, m.group(1) + "&ベーコンエッグ", size)
    if n.endswith("朝食"):
        for k in sorted(NK_ADDONS, key=len, reverse=True):
            for pat in (k + "朝食", "の" + k + "朝食", k):
                if pat in n:
                    base = n.replace(pat, "朝食" if pat.endswith("朝食") else "", 1)
                    if base.endswith("の朝食"): base = base[:-3] + "朝食"
                    b = nk_lookup(idx, base, size); add = nk_lookup(idx, k)
                    if b and add: return nk_sum([b, add])
    return None


def nk_sum(parts):
    if not parts or any(p is None for p in parts): return None
    return {k: round(sum(p[k] for p in parts), 1) for k in ("kcal", "p", "f", "c", "salt")}


def nk_set_parts(title):
    """セットの名前 → 部品（名前, サイズ）のリスト"""
    t = nk_norm(title)
    m = re.search(r"\(([^()]+)\)$", t)
    if m and "セット" in t:                                       # 鶏からごはんセット(ごはん小盛・鶏から1個)
        out = []
        for p in m.group(1).split("・"):
            mm = re.match(r"^ごはん(小盛|並盛|大盛)$", p)
            out.append(("ライス", mm.group(1)) if mm else (p, ""))
        return out
    return [(p, "") for p in t.split("&")]                       # みそ汁&彩り野菜サラダ・担々うどん(小)


# ---------- 商品ページ ----------
def nk_page(url):
    html = get(NK + url if url.startswith("/") else url)
    if not html: return None
    soup = BeautifulSoup(html, "html.parser")
    name = soup.title.get_text().split("｜")[0].strip() if soup.title else ""
    img = soup.select_one(".c-product_detail_vision img")
    sizes, sets = [], []
    for tbody, dest in ((soup.select_one("tbody.size"), sizes), (soup.select_one("tbody.setmenu"), sets)):
        for tr in (tbody.select("tr") if tbody else []):
            t, pr = tr.select_one(".c-type01"), tr.select_one(".c-text01")
            if t and pr and num(pr.get_text(strip=True)) is not None:
                dest.append((t.get_text(" ", strip=True), int(num(pr.get_text(strip=True)))))
    return {"name": name, "img": img["src"] if img and img.get("src") else "", "sizes": sizes, "sets": sets}


def nk_role(name, cat):
    n = nk_norm(name)
    if re.search(r"アイス|プリン", n): return "デザート"                    # おすすめのページにあるデザート・ドリンクはメインではない
    if re.search(r"ラテ|ジュース|茶$", n): return "飲み物"
    if cat in ("don", "udon", "morning") and not re.search(r"^(銀鮭|目玉焼き|鶏小鉢|牛小鉢|こだわり卵|納豆|とろろ|小鉢ごぼうサラダ|鶏そぼろ|かつお節オクラ|ベーコン|のり)$", n): return "メイン"
    if n in ("ごはん", "ライス"): return "ごはん"
    if re.search(r"みそ汁|とん汁|肉すい", n): return "汁物"
    if re.search(r"皿$", n): return "メイン"                        # 親子皿など（ごはんなし）
    if re.search(r"アイス|プリン", n): return "デザート"
    if re.search(r"茶|ジュース|コーヒー|ラテ", n): return "飲み物"
    if re.search(r"^(とろ~りチーズ|痺辛|わさびマヨ|\+|青ネギ|マヨネーズ|カレールー)", n): return "トッピング"
    return "サイド"


def nk_fetch():
    r = S.get(NK_PDF, timeout=30)
    open("nakau_nutrition.pdf", "wb").write(r.content)
    idx = nk_index(nk_parse_pdf("nakau_nutrition.pdf"))
    items, sets_by, seen, miss, done = [], {}, set(), [], set()
    for c, cat in NK_CATS.items():
        h = get(f"{NK}/jp/menu/category/{c}.html")
        if not h: continue
        links = list(dict.fromkeys(re.findall(r'href="(?:https://www\.nakau\.co\.jp)?(/jp/menu/detail/in/\d+\.html)"', h)))
        print(f"  カテゴリ{c}: {len(links)}品")
        for u in links:
            if u in seen: continue
            seen.add(u)
            pg = nk_page(u)
            if not pg: continue
            mcat = cat or ("udon" if re.search(r"うどん|そば", pg["name"]) else "don")
            role = nk_role(pg["name"], mcat)
            for size, price in pg["sizes"]:
                sz = "" if nk_norm(size) in (nk_norm(pg["name"]), nk_norm(pg["name"]) + "(単品)") or nk_norm(size).endswith("(単品)") else nk_size(size)
                v = nk_lookup(idx, pg["name"], sz)
                if not v: miss.append(f"{pg['name']} [{size}]"); continue
                if (pg["name"], sz) in done: continue                    # 同じ商品が2つのカテゴリにある（朝食とサイドなど）
                done.add((pg["name"], sz))
                pid = re.search(r"(\d+)\.html", u).group(1)
                items.append({"id": f"nk-{pid}" + (f"-{sz}" if sz else ""), "name": pg["name"], "size": sz or None, "price": price,
                              "kcal": v["kcal"], "p": v["p"], "f": v["f"], "c": v["c"], "salt": v["salt"], "fiber": None,
                              "cat": mcat if role == "メイン" else "side", "role": role, "img": pg["img"], "url": NK + u,
                              "rice": role == "メイン" and not re.search(r"皿$", pg["name"]),
                              "daypart": ["朝"] if mcat == "morning" else []})
            if role == "メイン" and mcat in ("don", "udon") and mcat not in sets_by and pg["sets"]:
                sets_by[mcat] = pg["sets"]
    # セット（丼に付けるうどん・みそ汁＆サラダなど／うどんに付けるミニ丼など）：部品の栄養を足す
    for mcat, lst in sets_by.items():
        for title, price in lst:
            parts = nk_set_parts(title)
            v = nk_sum([nk_lookup(idx, n, s) for n, s in parts])
            if not v: miss.append(f"セット {title}"); continue
            nm = re.sub(r"\s*\n.*$", "", title.strip())
            items.append({"id": f"nkset-{mcat}-{nk_norm(title)}", "name": nm, "size": None, "price": price,
                          "kcal": v["kcal"], "p": v["p"], "f": v["f"], "c": v["c"], "salt": v["salt"], "fiber": None,
                          "cat": "set", "setCat": mcat, "role": "サイドセット", "parts": [n + (f"（{s}）" if s else "") for n, s in parts],
                          "img": "", "url": "", "rice": False, "daypart": []})
    print("  栄養が見つからなかったもの:", miss)
    return items
