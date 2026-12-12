# --- ほっともっと（価格・写真・栄養〔食物繊維まで〕は商品ページ。ごはんの量ごとに1商品として扱う） ---
# ノートブックの共通セルの get() / num() / re / BeautifulSoup を使う
# メニューと価格は都道府県ごとに違う。HM_PREF は都道府県の番号（13 = 東京都）
HM = "https://www.hottomotto.com"
HM_PREF = 13
HM_TABS = ["お弁当", "おかずのみ", "サイドメニュー"]          # 4つ目の「イベント用」は使わない
HM_SKIP_SEC = re.compile(r"PARTY|シェア盛|ドラえもん|オードブル|特注|スポーツ")
HM_SKIP = re.compile(r"BOX|セット\(|パーティ|ファミリー|シェア盛")
HM_SIZES = ["ミニ盛", "並盛", "大盛"]                         # 中盛は使わない（候補が増えすぎるため）
HM_NUT = {"熱量": "kcal", "蛋白質": "p", "たんぱく質": "p", "脂質": "f", "炭水化物": "c", "食物繊維": "fiber", "食塩相当量": "salt"}


def hm_list():
    """メニュー一覧 → [(タブ名, 見出し, 商品ページURL)]"""
    html = get(f"{HM}/menu_list/index/{HM_PREF}")
    if not html: return []
    soup = BeautifulSoup(html, "html.parser")
    out, seen = [], set()
    for ti, li in enumerate(soup.select("#box-category > li")[:len(HM_TABS)]):
        sec = ""
        for el in li.find_all(["h2", "a"]):
            if el.name == "h2":
                sec = el.get_text(" ", strip=True)
            elif "/menu_list/view/" in (el.get("href") or ""):
                u = el["href"] if el["href"].startswith("http") else HM + el["href"]
                if u in seen or HM_SKIP_SEC.search(sec): continue
                seen.add(u)
                out.append((HM_TABS[ti], sec, u))
    return out


def hm_parse(html, url, tab, sec):
    """商品ページ → ごはんの量ごとの商品のリスト"""
    soup = BeautifulSoup(html, "html.parser")
    h1 = soup.find("h1")
    if not h1: return []
    name = h1.get_text(" ", strip=True)
    if HM_SKIP.search(name): return []
    pr = soup.select_one(".c-price")
    if not pr: return []
    m = re.search(r"税込[：:]\s*<span>([\d,]+)</span>", str(pr)) or re.search(r"税込[：:]\s*([\d,]+)", pr.get_text())
    if not m: return []
    base = int(num(m.group(1)))
    # ごはんの量による価格の差（例「大盛 +56円(税込60円)」「ミニ盛 -28円(税込30円)」）
    diff = {"並盛": 0}
    for sz, sign, v in re.findall(r"(ミニ盛|中盛|大盛|並盛)\s*([+＋\-－])\s*[\d,]+円\s*[（(]税込\s*([\d,]+)円", pr.get_text(" ")):
        diff[sz] = int(num(v)) * (-1 if sign in "-－" else 1)
    # 栄養（ごはんの量のタブがある商品と、1つだけの商品がある）
    h2 = soup.find(id="nutritional-information")
    sec_el = h2.find_parent("section") if h2 else None
    if not sec_el: return []
    labels = [s.get_text(strip=True) for s in sec_el.select(".c-tab__list--secondary li span")]
    conts = sec_el.select(".c-tab__cont > li")
    if not labels: labels = [""] * len(conts)
    img = soup.find("meta", property="og:image")
    img = re.sub(r"/sp_(\d+)", r"/\1", img["content"]) if img and img.get("content") else ""
    mid = url.rstrip("/").rsplit("/", 1)[-1]
    out = []
    for lab, li in zip(labels, conts):
        v = {}
        for dl in li.select("dl"):
            dt, dd = dl.find("dt"), dl.find("dd")
            if not dt or not dd: continue
            key = HM_NUT.get(re.sub(r"[（(].*$", "", dt.get_text(strip=True)))
            if key: v[key] = num(dd.get_text(strip=True))
        if v.get("kcal") is None or v.get("p") is None: continue
        size = lab.replace("ごはん", "") if lab else None
        if size and (size not in HM_SIZES or size not in diff): continue
        out.append({
            "id": f"hm-{mid}" + (f"-{size}" if size else ""), "name": name, "size": size,
            "price": base + diff.get(size or "並盛", 0), "kcal": v["kcal"], "p": v["p"], "f": v.get("f"), "c": v.get("c"),
            "fiber": v.get("fiber"), "salt": v.get("salt"), "cat": tab, "sec": sec, "url": url, "img": img,
        })
    return out


def hm_cat(it):
    """一覧のタブがうまく見分けられないことがあるので、名前とサイズで決め直す"""
    n = it["name"]
    if re.search(r"おかずのみ|ルーのみ", n): return "おかずのみ"
    if it.get("size") or re.search(r"弁当|丼|重|カレー|ランチ", n): return "お弁当"
    return "サイドメニュー"


def hm_role(it):
    it["cat"] = hm_cat(it)
    t, n, s = it["cat"], it["name"], it["sec"]
    if t == "お弁当": return "メイン"
    if t == "おかずのみ": return "メイン"
    if re.search(r"ごはん|ライス", n): return "ごはん"
    if re.search(r"汁|スープ", n) or "カップスープ" in s: return "汁物"
    if re.search(r"ぜんざい|プリン|ゼリー|ケーキ|わらび|大福", n): return "デザート"
    return "サイド"


def hm_fetch():
    items = []
    links = hm_list()
    print(f"  商品ページ: {len(links)}件")
    for tab, sec, u in links:
        html = get(u)
        if html: items += hm_parse(html, u, tab, sec)
    for it in items:
        it["role"] = hm_role(it)
        # お弁当はごはん付き。おかずのみ・カレーのルーのみは、ごはんを付けられる
        it["rice"] = it["cat"] == "お弁当"
        it["daypart"] = []
    return items
