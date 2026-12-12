# --- CoCo壱番屋（栄養は公式PDF、価格・写真は公式メニューページ） ---
# ノートブックの共通セルの get() / num() / re / BeautifulSoup / S を使う。PDFの読み取りは pdfplumber
# カレーの栄養はライス300g（店の標準。Webの表示価格も300g）。スープカレーは200g
# 300g以外のライス量はソースの量も変わり、公式の栄養がないので扱わない
import unicodedata
import pdfplumber

CC = "https://www.ichibanya.co.jp"
CC_PDF = CC + "/menu/pdf/nutrition.pdf"
CC_CATS = {2: "限定", 5: "その他のカレー", 1: "肉類のカレー", 4: "野菜類のカレー", 3: "魚介類のカレー", 8: "特定原材料不使用", 22: "麺類",
           16: "サラダ", 14: "ドリンク", 13: "デザート", 12: "その他"}       # 25 夜定食（20店舗のみ）・23 スモール・7 お子さまは使わない
CC_SKIP = re.compile(r"レトルト|冷凍|コンボ|ボックス|ソース（|ソース\(|ビール|一番搾り|らっきょう|あんぱん")
CC_ROW = re.compile(r"^(.*?)\s*([\d,]+)\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)$")


def cc_norm(s):
    s = unicodedata.normalize("NFKC", s or "")
    s = re.sub(r"[〜~～]", "~", s)
    s = re.sub(r"\s|<-->", "", s)
    s = s.replace("(トッピング)", "").replace("【トッピング】", "")
    return s


def cc_parse_pdf(path):
    """1行ずつ読む。名前と数字が別の行に分かれているもの（名前→数字、名前→＊注意書き＋数字）もつなぐ"""
    rows, pending, section = [], None, ""
    with pdfplumber.open(path) as pdf:
        for p in pdf.pages:
            for line in (p.extract_text() or "").splitlines():
                line = line.strip()
                if not line or line.startswith("(kcal)") or "エネルギー たんぱく質" in line:
                    if "エネルギー" in line: section = line.split("エネルギー")[0].strip() or section
                    continue
                m = CC_ROW.match(line)
                if m:
                    name = m.group(1).strip()
                    if not name or name.startswith("＊") or name.startswith("*"): name = pending
                    if name:
                        v = [float(m.group(i).replace(",", "")) for i in range(2, 7)]
                        rows.append({"name": name, "section": section, "kcal": v[0], "p": v[1], "f": v[2], "c": v[3], "salt": v[4]})
                    pending = None
                elif line.startswith("＊") or line.startswith("※") or line.startswith("●"):
                    continue
                else:
                    if line in ("期間・数量限定", "カレーメニュー", "その他のカレーメニュー"): section = line; continue
                    pending = line
    return rows


def cc_index(rows):
    idx = {}
    for r in rows: idx.setdefault(cc_norm(r["name"]), r)
    return idx


def cc_sum(parts):
    if not parts or any(p is None for p in parts): return None
    return {k: round(sum(p[k] for p in parts), 1) for k in ("kcal", "p", "f", "c", "salt")}


def cc_lookup(idx, name):
    n = cc_norm(name)
    n = {"ソーセージ(2本)サラダ": "ソーセージ(2本)サラダ", "ココイチベジソース(1人前)": "ココイチベジソース(一人前)"}.get(n, n)
    if n in idx: return idx[n]
    m = re.match(r"^(.+?)\(ライス付\)$", n)                         # 麺類のライス付＝麺＋ライス小（100g）
    if m and m.group(1) in idx and "ライス小(100g)" in idx: return cc_sum([idx[m.group(1)], idx["ライス小(100g)"]])
    m = re.match(r"^(.+?)カレー$", n)                              # とろ~りたまフライカレー＝ポークカレー＋トッピング
    if m and m.group(1) in idx and "ポークカレー" in idx: return cc_sum([idx["ポークカレー"], idx[m.group(1)]])
    return None


def cc_role(name, cat):
    n = cc_norm(name)
    if cat in ("限定", "その他のカレー", "肉類のカレー", "野菜類のカレー", "魚介類のカレー", "特定原材料不使用", "麺類"):
        return "メイン" if re.search(r"カレー|らーめん|うどん", n) else "サイド"
    if cat == "サラダ": return "サイド"
    if cat == "ドリンク": return "飲み物"
    if cat == "デザート": return "デザート"
    if re.match(r"^ライス", n): return "ごはん"
    return "サイド"


def cc_list(cid):
    h = get(f"{CC}/menu/list.html?cid={cid}")
    if not h: return []
    soup = BeautifulSoup(h, "html.parser")
    out = []
    for a in soup.select("a.lst-product__item"):
        img = a.select_one("img")
        alt = img.get("alt", "") if img else ""
        name = alt.split("｜", 1)[-1].replace("<-->", "").strip()
        m = re.search(r"税込([\d,]+)円", a.get_text(" ", strip=True)) or re.search(r"([\d,]+)円（税込）", a.get_text(" ", strip=True))
        src = img.get("src", "") if img else ""
        out.append({"id": a.get("href", "").split("=")[-1], "name": name, "price": int(m.group(1).replace(",", "")) if m else None,
                    "img": (CC + src.replace("_370.", "_1200.")) if src.startswith("/sys/") else ""})   # 写真は1200px版（一覧は370px）
    return out


def cc_toppings():
    h = get(f"{CC}/menu/topping.html")
    soup = BeautifulSoup(h or "", "html.parser")
    out = []
    for li in soup.select("li.js-lst__item--topping"):
        nm, pr, img = li.select_one(".lst-topping__name"), li.select_one(".lst-topping__price"), li.select_one("img")
        if not nm or not pr: continue
        m = re.search(r"税込([\d,]+)円", pr.get_text())
        name = re.sub(r"（一部店舗限定）", "", nm.get_text(strip=True))
        src = img.get("src", "") if img else ""
        out.append({"name": name, "price": int(m.group(1).replace(",", "")) if m else None,
                    "img": (CC + src.replace("_370.", "_1200.")) if src.startswith("/sys/") else ""})
    return out


def cc_fetch():
    r = S.get(CC_PDF, timeout=30)
    open("coco_nutrition.pdf", "wb").write(r.content)
    idx = cc_index(cc_parse_pdf("coco_nutrition.pdf"))
    items, seen, miss = [], set(), []
    for cid, cat in CC_CATS.items():
        lst = cc_list(cid)
        print(f"  {cat}: {len(lst)}品")
        for x in lst:
            if x["id"] in seen or not x["price"] or CC_SKIP.search(x["name"]): continue
            seen.add(x["id"])
            v = cc_lookup(idx, x["name"])
            if not v: miss.append(x["name"]); continue
            role = cc_role(x["name"], cat)
            items.append({"id": f"cc-{x['id']}", "name": x["name"], "size": None, "price": x["price"],
                          "kcal": v["kcal"], "p": v["p"], "f": v["f"], "c": v["c"], "salt": v["salt"], "fiber": None,
                          "cat": "curry" if role == "メイン" and "カレー" in x["name"] and not re.search(r"うどん|らーめん", x["name"]) else ("noodle" if role == "メイン" else "side"),
                          "role": role, "img": x["img"], "url": f"{CC}/menu/detail.html?id={x['id']}",
                          "rice": role == "メイン", "daypart": []})
    # トッピング：カレーに足すもの（setCat="curry"のカレーにだけ付く）
    for t in cc_toppings():
        v = cc_lookup(idx, t["name"])
        if not v or not t["price"]: miss.append("トッピング " + t["name"]); continue
        items.append({"id": "cctop-" + cc_norm(t["name"]), "name": t["name"], "size": None, "price": t["price"],
                      "kcal": v["kcal"], "p": v["p"], "f": v["f"], "c": v["c"], "salt": v["salt"], "fiber": None,
                      "cat": "topping", "setCat": "curry", "role": "トッピング", "img": t["img"], "url": f"{CC}/menu/topping.html",
                      "rice": False, "daypart": []})
    print("  栄養が見つからなかったもの:", miss)
    return items
