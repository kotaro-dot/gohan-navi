import nbformat as nbf

nb = nbf.v4.new_notebook()
cells = []

def md(s): cells.append(nbf.v4.new_markdown_cell(s))
def code(s): cells.append(nbf.v4.new_code_cell(s))

md("""# 食事提案アプリ用 データ取得ノートブック（セブン・マック・すき家）

**使い方**：上のメニューの「ランタイム」→「すべてのセルを実行」を押すだけです。
- セブン（関東）：約10〜15分、マック：約5分、すき家：約3分かかります（サイトに負担をかけないよう、1ページごとに少し待っています）
- 最後に `food_data.json` が自動でダウンロードされます
- 途中の「確認」セルに件数とサンプルが出るので、おかしければその出力をそのまま送ってください""")

code(r'''# 共通の準備
import re, json, time, math, datetime
import requests
from bs4 import BeautifulSoup

S = requests.Session()
S.headers.update({"User-Agent": "Mozilla/5.0 (personal meal planner; low-rate)",
                  "Accept-Language": "ja"})
WAIT = 0.8  # 1ページごとの待ち時間（秒）

def get(url, tries=3):
    for i in range(tries):
        try:
            r = S.get(url, timeout=20)
            time.sleep(WAIT)
            if r.status_code == 200:
                r.encoding = r.apparent_encoding if r.encoding in (None, "ISO-8859-1") else r.encoding
                return r.text
            if r.status_code == 404:
                return None
        except requests.RequestException as e:
            print("  再試行:", url, e)
        time.sleep(2 * (i + 1))
    print("  取得失敗:", url)
    return None

def num(s):
    try: return float(str(s).replace(",", ""))
    except: return None

# 接続テスト（ここで失敗する場合は、Colabからのアクセスが拒否されています）
for u in ["https://www.sej.co.jp/products/", "https://www.mcdonalds.co.jp/menu/", "https://www.sukiya.jp/menu/"]:
    r = S.get(u, timeout=20)
    print(r.status_code, u)
''')

md("## セブン‐イレブン（関東）")

code(r'''SEJ = "https://www.sej.co.jp"
AREA = "kanto"

# カテゴリ一覧（サブカテゴリがあるものは cat/ID で指定）
SEJ_LISTS = [
    "cat/010010010000000", "cat/010010020000000", "cat/010010030000000",   # おにぎり
    "cat/010030010000000", "cat/010030020000000", "cat/010030030000000",   # お寿司
    "cat/010020010000000", "cat/010020020000000",                          # お弁当・チルド弁当
    "sandwich",
    "cat/050010020000000", "cat/050020010000000", "cat/050020020000000",   # 食事パン・菓子パン・惣菜パン
    "donut",
    "cat/030010010000000", "cat/030010020000000", "cat/030010030000000", "cat/030010040000000",  # 麺
    "pasta", "gratin", "dailydish",
    "cat/040020010000000", "cat/040020020000000", "cat/040020030000000", "cat/080080030000000",  # サラダ類
    "cat/060010010000000", "cat/060010020000000",                          # 洋菓子・和菓子
    "cat/090030010000000", "cat/090030020000000",                          # 揚げ物・その他ホットスナック
    "oden", "chukaman", "sevencafe",
]

def sej_list(path):
    """カテゴリの全ページを回って (商品URL, カテゴリ名) を返す"""
    out, page, catname = [], 1, path
    while True:
        html = get(f"{SEJ}/products/a/{path}/{AREA}/{page}/l100/")
        if not html: break
        m = re.search(r"<title>([^｜<]+)", html)
        if m: catname = m.group(1).strip()
        urls = list(dict.fromkeys(re.findall(r"/products/a/item/\d+/%s/" % AREA, html)))
        out += urls
        m = re.search(r"(\d+)件中", html)
        total = int(m.group(1)) if m else len(urls)
        if page * 100 >= total: break
        page += 1
    return catname, out

sej_index = {}   # url -> カテゴリ名
for p in SEJ_LISTS:
    cat, urls = sej_list(p)
    for u in urls:
        sej_index.setdefault(u, cat)
    print(f"{cat}: {len(urls)}件")
print("合計（重複除く）:", len(sej_index))
''')

code(r'''NUT_RE = re.compile(
    r"熱量[：:]\s*([\d.]+)\s*kcal.*?たんぱく質[：:]\s*([\d.]+)\s*g.*?脂質[：:]\s*([\d.]+)\s*g"
    r".*?炭水化物[：:]\s*([\d.]+)\s*g.*?食塩相当量[：:]\s*([\d.]+)\s*g", re.S)
PRICE_RE = re.compile(r"([\d,]+)円（税込([\d,.]+)円）")

def sej_item(url, cat):
    html = get(SEJ + url)
    if not html: return None
    soup = BeautifulSoup(html, "html.parser")
    text = soup.get_text(" ", strip=True)
    h1 = soup.find("h1")
    n = NUT_RE.search(text)
    pr = PRICE_RE.search(text)
    if not (h1 and n and pr): return None
    area = re.search(r"販売地域[：:]\s*([^\s]+)", text)
    return {
        "id": "sej-" + re.search(r"item/(\d+)", url).group(1),
        "name": re.sub(r"\s+", " ", h1.get_text(strip=True)),
        "price": int(num(pr.group(2))),        # 税込（テイクアウト8%）、1円未満切り捨て
        "kcal": num(n.group(1)), "p": num(n.group(2)), "f": num(n.group(3)),
        "c": num(n.group(4)), "salt": num(n.group(5)),
        "cat": cat, "area": area.group(1) if area else "",
        "url": SEJ + url,
    }

sej_items, sej_fail = [], []
for i, (u, cat) in enumerate(sej_index.items(), 1):
    it = sej_item(u, cat)
    (sej_items.append(it) if it else sej_fail.append(u))
    if i % 50 == 0: print(f"{i}/{len(sej_index)} 件処理")
print("取得成功:", len(sej_items), " 栄養表示なし等で除外:", len(sej_fail))
''')

md("## マクドナルド")

code(r'''MCD = "https://www.mcdonalds.co.jp"

# 1) 栄養一覧表（全単品）
html = get(MCD + "/quality/allergy_Nutrition/nutrient/")
soup = BeautifulSoup(html, "html.parser")
table = soup.find_all("table")[0]
GROUPS = ["バーガー", "サイド", "ドリンク", "カフェ・スイーツ"]   # 表の区切り順
mcd_nut = {}
for gi, tb in enumerate(table.find_all("tbody")):
    for tr in tb.find_all("tr"):
        tds = tr.find_all("td")
        a = tr.find("a")
        if len(tds) < 8 or not a: continue
        pid = re.search(r"/products/(\d+)/", a["href"]).group(1)
        v = [num(td.get_text(strip=True)) for td in tds[1:8]]
        mcd_nut[pid] = {"name": a.get_text(strip=True), "group": GROUPS[gi] if gi < len(GROUPS) else "その他",
                        "kcal": v[0], "p": v[1], "f": v[2], "c": v[4], "salt": v[6]}
print("栄養一覧:", len(mcd_nut), "品")

# 2) セット商品のIDをメニューページから集める
set_ids = set()
for m in ["set", "morning", "dinner", ""]:
    h = get(f"{MCD}/menu/{m}/" if m else f"{MCD}/menu/")
    if h: set_ids |= set(re.findall(r"/products/(\d+)/", h))
set_ids -= set(mcd_nut)
print("セット候補:", len(set_ids))
''')

code(r'''DETAIL_RE = re.compile(r'"detail":\{"products":\[\{"id":"(\d+)","name":"([^"]*)".*?"is_set":"(\w+)","category":"([^"]*)".*?"price":"(\d+)"', re.S)

def mcd_page(pid):
    h = get(f"{MCD}/products/{pid}/")
    if not h: return None, None
    m = DETAIL_RE.search(h)
    if not m: return None, h
    dp = sorted(set(re.findall(r"data-daypart=['\"]([^'\"]+)['\"]", h)))
    return {"id": m.group(1), "name": m.group(2), "is_set": m.group(3) == "yes",
            "category": m.group(4), "price": int(m.group(5)), "daypart": dp}, h

def parse_set(h):
    soup = BeautifulSoup(h, "html.parser")
    out = {"burger": [], "side": [], "drink": []}
    for sec in soup.find_all("div", class_="set-detail-section"):
        h2 = sec.find("h2")
        key = None
        t = h2.get_text() if h2 else ""
        if "バーガー" in t: key = "burger"
        elif "サイド" in t: key = "side"
        elif "ドリンク" in t: key = "drink"
        if not key: continue
        for gi in sec.find_all("div", class_="grid-item"):
            a = gi.find("a", href=re.compile(r"/products/\d+/"))
            if not a: continue
            pid = re.search(r"/products/(\d+)/", a["href"]).group(1)
            name = gi.find("h3").get_text(strip=True) if gi.find("h3") else ""
            add = re.search(r"[+＋]\s*[￥¥]\s*(\d+)", gi.get_text(" "))
            out[key].append({"id": pid, "name": name, "add": int(add.group(1)) if add else 0})
    return out

mcd_items, mcd_sets, mcd_fail = [], [], []
ids = list(mcd_nut) + sorted(set_ids)
for i, pid in enumerate(ids, 1):
    info, h = mcd_page(pid)
    if not info:
        mcd_fail.append(pid); continue
    if info["is_set"]:
        st = parse_set(h)
        if st["burger"]:
            mcd_sets.append({**info, "id": "mcd-" + pid, **st})
    elif pid in mcd_nut:
        n = mcd_nut[pid]
        mcd_items.append({"id": "mcd-" + pid, "name": n["name"], "price": info["price"],
                          "kcal": n["kcal"], "p": n["p"], "f": n["f"], "c": n["c"], "salt": n["salt"],
                          "cat": n["group"], "daypart": info["daypart"], "url": f"{MCD}/products/{pid}/"})
    if i % 50 == 0: print(f"{i}/{len(ids)} 件処理")
print("単品:", len(mcd_items), " セット:", len(mcd_sets), " 価格なし等:", len(mcd_fail))
''')

md("## すき家\n価格はメニューページ、栄養は公式PDFから取って、商品名とサイズで結びつけます。")

code(r'''!pip -q install pdfplumber
''')

code(r'''# --- PDFの読み取り ---
"""すき家 栄養成分PDF → 行データ（カテゴリ・メニュー名・サイズ・栄養）"""
import re, sys, json
import pdfplumber

HEADER = {"カテゴリー", "メニュー", "サイズ", "メニューカロリー"}
NUM = re.compile(r"^-?\d+(\.\d+)?$")
SIZE_ORDER = ["ごはん少なめ", "ミニ", "S", "並盛", "M", "中盛", "大盛", "L", "特盛", "メガ",
              "２倍盛", "３倍盛", "４倍盛", "５倍盛", "２個", "６個",
              "ごはんミニ肉２倍", "ごはん並肉２倍", "ごはん大盛肉２倍"]
def rank(s): return SIZE_ORDER.index(s) if s in SIZE_ORDER else 99


def parse_page(p, pno):
    hl = [r for r in p.rects if (r["bottom"] - r["top"]) < 2.5 and (r["x1"] - r["x0"]) > 300]
    menu_b = sorted({round(r["top"], 1) for r in hl if r["x0"] <= 101})
    cat_b = sorted({round(r["top"], 1) for r in hl if r["x0"] <= 53})
    ws = [w for w in p.extract_words() if w["text"] not in HEADER]

    def interval(bounds, y):
        return (max([b for b in bounds if b <= y], default=160.0),
                min([b for b in bounds if b > y], default=p.height))

    # 1) 数値5つの行を集める
    buckets = {}
    for w in ws:
        if w["x0"] > 262 and NUM.match(w["text"]):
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
                and rank(r["size"]) > rank(runs[-1][-1]["size"]) and r["top"] - runs[-1][-1]["top"] < 14):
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


def parse(path):
    out = []
    with pdfplumber.open(path) as pdf:
        for pno, p in enumerate(pdf.pages, 1):
            out += parse_page(p, pno)
    # カテゴリが空の行は後ろ（同じページ）→前から補う
    for i, r in enumerate(out):
        if not r["cat"]:
            for j in list(range(i + 1, len(out))) + list(range(i - 1, -1, -1)):
                if out[j]["cat"] and (j < i or out[j]["page"] == r["page"]):
                    r["cat"] = out[j]["cat"]; break
    return out



SUK_PDF = "https://images.zensho.co.jp/materials/sukiya/allergen/nutrition.pdf"
r = S.get(SUK_PDF, timeout=30)
open("sukiya_nutrition.pdf", "wb").write(r.content)
suk_rows = parse("sukiya_nutrition.pdf")
print("PDFの行数:", len(suk_rows), " 商品数:", len({x["name"] for x in suk_rows}))
''')

code(r'''# --- メニューページ（価格） ---
SUK = "https://www.sukiya.jp"
SUK_CATS = ["gyudon", "gyusuki", "unagi", "curry", "don", "morning", "dinner", "special", "oshokujisalad", "side", "drink"]
suk_web, suk_sets_raw = [], {}
for c in SUK_CATS:
    h = get(f"{SUK}/menu/in/{c}/")
    if not h: continue
    ids = list(dict.fromkeys(re.findall(r"/menu/in/%s/(\\d+)/" % c, h)))
    for pid in ids:
        ph = get(f"{SUK}/menu/in/{c}/{pid}/index.html")
        if not ph: continue
        soup = BeautifulSoup(ph, "html.parser")          # コメントアウトされた古い価格は自動で無視される
        name = soup.title.get_text().split("|")[0].strip() if soup.title else ""
        sizes = []
        for li in soup.select("li.pro_page_size_li"):
            sz = li.select_one(".size"); pr = li.select_one(".price")
            p = re.sub(r"[^\\d]", "", pr.get_text()) if pr else ""
            if p: sizes.append(((sz.get_text(strip=True) if sz else ""), int(p)))
        suk_web.append((c, pid, name, sizes))
        if c not in suk_sets_raw:
            groups = []
            for h4 in soup.select("h4.ac-parent"):
                ul = h4.find_next_sibling("ul")
                ent = []
                for li in (ul.select("li.deal_li") if ul else []):
                    t = li.select_one(".deal_pro_title"); pr = li.select_one(".price")
                    if t and pr: ent.append((t.get_text(strip=True), int(re.sub(r"[^\\d]", "", pr.get_text()))))
                groups.append((h4.get_text(strip=True), ent))
            if groups: suk_sets_raw[c] = groups
    print(f"{c}: {len(ids)}品")
''')

code(r'''# --- 結びつけ ---
"""すき家：Webの価格 × PDFの栄養 を結びつける"""
import re, unicodedata

ALIAS = {  # Webの名前 → PDFの名前（正規化後）
    "焼鮭定食": "鮭定食", "塩さば定食": "さば定食", "焼鮭・納豆定食": "鮭・納豆定食",
    "塩さば・納豆定食": "さば納豆定食", "山かけ牛皿定食": "山かけとろろ牛皿定食",
    "オレンジ": "オレンジジュース", "黒烏龍茶": "黒鳥龍茶", "白ぶどうジュース": "ぶどうジュース",
    "とろ~り3種のチーズ": "とろ~り3種チーズ", "マヨネーズ": "すき家特製マヨネーズ", "のり": "味付のり",
    "炙り塩さば": "塩サバ", "焼鮭": "鮭", "山かけ": "山かけ",
    "牛すき鍋(たまご1個)": "牛すき鍋(たまご1個)", "牛・胡麻麻辣湯鍋": "牛・胡麻麻辣湯鍋",
    "サラダ": "サラダ", "オクラサラダ": "オクラサラダ",
}
DROP = re.compile(r"\((ドレッシング除く|わさび付|砂糖・ミルクを除く)\)|単品|\s")


def norm_name(s):
    s = unicodedata.normalize("NFKC", s or "")
    s = re.sub(r"[〜~～]", "~", s)
    s = DROP.sub("", s)
    return s


def norm_size(s):
    s = unicodedata.normalize("NFKC", s or "").strip()
    if s in ("ごはん少なめ",) or s.startswith("ごはんミニ肉") or s.startswith("ごはん並肉") or s.startswith("ごはん大盛肉"):
        return s
    s = re.sub(r"\(.*?\)", "", s)             # 特盛(肉2倍ごはん大盛) → 特盛
    s = re.sub(r"^(ごはん|お肉)", "", s)
    if s == "並": s = "並盛"
    if s in ("1本", "1個"): s = ""
    return s


def build_pdf_index(rows):
    idx = {}
    for r in rows:
        idx.setdefault(norm_name(r["name"]), {})[norm_size(r["size"])] = r
    return idx


def find_pdf(name, idx):
    n = norm_name(name)
    n = ALIAS.get(n, n)
    if n in idx:
        return n
    # 「白髪ねぎ牛すき鍋定食」のようにPDFにない派生はマッチさせない（誤マッチ防止）
    return None


def match_items(web_items, rows):
    """web_items: [(cat, id, name, [(size, price), ...])] → (items, unmatched)"""
    idx = build_pdf_index(rows)
    items, unmatched = [], []
    for cat, wid, name, sizes in web_items:
        key = find_pdf(name, idx)
        if not key or not sizes:
            unmatched.append((cat, name, "名前")); continue
        table = idx[key]
        for size, price in sizes:
            ns = norm_size(size)
            r = table.get(ns)
            if r is None and len(table) == 1 and len(sizes) == 1:
                r = next(iter(table.values()))      # サイズ表記なしの1品同士
            if r is None and ns == "" and len(sizes) == 1 and "並盛" in table:
                r, ns = table["並盛"], "並盛"         # Webはサイズなし・PDFは並盛ほか
            if r is None:
                unmatched.append((cat, f"{name} [{size}]", "サイズ")); continue
            items.append({"id": f"suk-{wid}-{ns or 'x'}", "name": name.replace("　", " ").strip(),
                          "size": ns, "price": int(price), "kcal": r["kcal"], "p": r["p"], "f": r["f"],
                          "c": r["c"], "salt": r["salt"], "cat": cat, "pdf_cat": r["cat"].split("※")[0]})
    return items, unmatched


SET_PARTS = [("追い牛", ["牛小鉢"]), ("シーザーサラダ", ["シーザーサラダ"]), ("オクラサラダ", ["オクラサラダ"]),
             ("サラダ", ["サラダ"]), ("冷やっこ", ["冷やっこ"]), ("たまご", ["たまご"]), ("おしんこ", ["おしんこ"]),
             ("3点", ["3点セット", "-みそ汁"])]


def build_sets(sets_by_cat, rows):
    """セット（みそ汁・とん汁など＋α）の追加料金と栄養を計算"""
    idx = build_pdf_index(rows)
    def nut(n):
        t = idx.get(norm_name(n))
        return next(iter(t.values())) if t and len(t) == 1 else None
    out, skipped = {}, set()
    for cat, groups in sets_by_cat.items():
        lst = []
        for base, entries in groups:
            for title, price in entries:
                rest = title.replace(base, "", 1) if title.startswith(base) else title
                rest = rest.replace("セット", "")
                parts = [base]
                for key, comps in SET_PARTS:
                    if key in rest:
                        parts += comps
                        rest = rest.replace(key, "")
                if rest.strip():            # ミニカレーなど栄養が分からない部品
                    skipped.add(title); continue
                tot = {"kcal": 0, "p": 0, "f": 0, "c": 0, "salt": 0}
                ok = True
                for comp in parts:
                    sign = -1 if comp.startswith("-") else 1
                    r = nut(comp.lstrip("-"))
                    if not r: ok = False; break
                    for k in tot: tot[k] += sign * r[k]
                if not ok:
                    skipped.add(title); continue
                lst.append({"name": title, "add": int(price), **{k: round(v, 1) for k, v in tot.items()}})
        out[cat] = lst
    return out, sorted(skipped)

suk_items, suk_unmatched = match_items(suk_web, suk_rows)
suk_sets, suk_skipped = build_sets(suk_sets_raw, suk_rows)
print("結びついた商品（サイズ別）:", len(suk_items))
print("栄養が見つからず除外:", [u[1] for u in suk_unmatched])
print("セット:", {k: len(v) for k, v in suk_sets.items()}, " 除外:", suk_skipped)
''')

md("## 役割（主食・主菜など）を付ける\n組み合わせが変にならないよう、商品ごとに「何の料理か」を付けます。")

code(r'''SOUP_KW = re.compile(r"汁|スープ|ポタージュ|みそ|味噌|けんちん|すいとん|chowder|チャウダー")
EXCLUDE_KW = re.compile(r"ソース|シロップ|シーズニング|バターパット|ドレッシング|ケチャップ|マスタード")

def sej_role(it):
    c, n, p = it["cat"], it["name"], it["p"] or 0
    if re.search(r"おにぎり|おむすび|寿司", c): return "主食"
    if "弁当" in c: return "弁当"
    if re.search(r"そば|うどん|中華麺|焼きそば|パスタ|スパゲティ|グラタン|ドリア", c): return "麺・一品"
    if re.search(r"サンドイッチ|食事パン|惣菜パン|中華まん", c): return "主食"
    if re.search(r"菓子パン|ドーナツ", c): return "主食"
    if re.search(r"洋菓子|和菓子|スイーツ", c): return "デザート"
    if re.search(r"セブンカフェ", c): return "飲み物"
    if re.search(r"サラダ|副菜|カット野菜", c): return "副菜"
    if SOUP_KW.search(n): return "汁物"
    # 惣菜・揚げ物・おでん：たんぱく質が多ければ主菜、少なければ副菜
    return "主菜" if p >= 8 else "副菜"

def mcd_role(it):
    if EXCLUDE_KW.search(it["name"]): return "除外"
    return {"バーガー": "バーガー", "サイド": "サイド", "ドリンク": "飲み物"}.get(it["cat"], "デザート・カフェ")

TOPPING_KW = re.compile(r"ねぎ|のり|マヨ|高菜|にんにく|コチュジャン|キムチ|チーズ|ポン酢|オイル|かつぶしオクラ|山かけ|おろし|青ねぎ")

def suk_role(it):
    n, pc = it["name"], it["pdf_cat"]
    if "ドリンク" in pc: return "飲み物"
    if pc == "一品":
        if n == "ごはん": return "ごはん"
        if re.search(r"みそ汁|とん汁", n) and "らーめん" not in n: return "汁物"
        if TOPPING_KW.search(n) and it["kcal"] < 200: return "トッピング"
        return "サイド"
    return "メイン"

for it in suk_items:
    it["role"] = suk_role(it)
    it["rice"] = not re.search(r"皿$|鍋|お食事サラダ|ライト", it["name"])   # ごはんが付いているか
    it["daypart"] = ["朝"] if it["cat"] == "morning" and it["role"] == "メイン" else (["夜"] if it["cat"] == "dinner" else [])

for it in sej_items: it["role"] = sej_role(it)
for it in mcd_items: it["role"] = mcd_role(it)
''')

md("## 確認")

code(r'''from collections import Counter
print("セブン 役割別:", Counter(i["role"] for i in sej_items))
print("マック 役割別:", Counter(i["role"] for i in mcd_items))
print("すき家 役割別:", Counter(i["role"] for i in suk_items))
print("\nセブン サンプル:")
for it in sej_items[:5]: print(" ", it["role"], it["name"], it["price"], "円", it["kcal"], "kcal P", it["p"], "F", it["f"], "C", it["c"])
print("\nマック サンプル:")
for it in mcd_items[:5]: print(" ", it["role"], it["name"], it["price"], "円", it["kcal"], "kcal", it["daypart"])
print("\nすき家 サンプル:")
for it in suk_items[:4]: print(" ", it["role"], it["name"], it["size"], it["price"], "円", it["kcal"], "kcal P", it["p"])
if mcd_sets:
    s = mcd_sets[0]
    print("\nセット例:", s["name"], s["price"], "円", s["daypart"])
    print("  バーガー:", [b["name"] for b in s["burger"]])
    print("  サイド:", [(x["name"], x["add"]) for x in s["side"]])
    print("  ドリンク:", [(x["name"], x["add"]) for x in s["drink"]][:6], "…")
''')

code(r'''# 保存してダウンロード
data = {
    "updated": datetime.datetime.now().strftime("%Y-%m-%d %H:%M"),
    "chains": {
        "seven": {"name": "セブン‐イレブン", "region": "関東", "items": sej_items},
        "mcd": {"name": "マクドナルド", "items": mcd_items, "sets": mcd_sets},
        "sukiya": {"name": "すき家", "items": suk_items, "sets": suk_sets},
    },
}
with open("food_data.json", "w", encoding="utf-8") as f:
    json.dump(data, f, ensure_ascii=False)
print("保存しました:", round(len(json.dumps(data, ensure_ascii=False).encode()) / 1024), "KB")

from google.colab import files
files.download("food_data.json")
''')

nb["cells"] = cells
nb.metadata["colab"] = {"name": "meal_data_fetch.ipynb"}
nb.metadata["kernelspec"] = {"name": "python3", "display_name": "Python 3"}
nbf.write(nb, "/home/claude/meal_data_fetch.ipynb")
print("ok")
