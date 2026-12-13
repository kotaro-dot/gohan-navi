# --- 松のや（松屋と同じ会社で、商品ページの作りも同じ。価格・栄養・写真は商品ページ） ---
# 定食の栄養はみそ汁込み（ページに「みそ汁も含まれ」と書いてある → miso）
# ノートブックの共通セルの get() / num() / re / BeautifulSoup を使う
from urllib.parse import urljoin

MN = "https://www.matsuyafoods.co.jp"
# おこさまメニューは除く。期間限定（limited）はほかのカテゴリーと重なるので最後に読む
# お子様（okosama）は除く。おすすめ（osusume）はほかのカテゴリーと重なるので最後に読む。惣菜（souzai）は単品のかつ・フライ
MN_CATS = ["teishoku", "moriawase", "donburi", "morning", "souzai", "side_menu", "osusume"]
MN_MAIN_CATS = {"teishoku", "moriawase", "donburi", "morning", "osusume"}
MN_NUT_RE = re.compile(r"カロリー／([\d.]+)\s*kcal.*?たんぱく質／([\d.]+)(?:～[\d.]+)?\s*g.*?脂質／([\d.]+)\s*g"
                       r".*?炭水化物／([\d.]+)\s*g.*?食塩相当量／([\d.]+)\s*g", re.S)
MN_SKIP = re.compile(r"＜選べる|個セット|惣菜セット|（弁当）|\(弁当\)|オードブル|ビール|サワー|ジョッキ|ハイボール|酎ハイ")   # セットに含まれる選択肢・持ち帰り弁当・お酒


def mn_list(cat):
    url = f"{MN}/matsunoya/menu/{cat}/index.html"
    html = get(url)
    if not html: return []
    soup = BeautifulSoup(html, "html.parser")
    links = [urljoin(url, a["href"]) for a in soup.select(".item_inner a[href]")]
    links = [re.sub(r"/[^/]+/\.\./", "/", u) for u in links]   # 「/menu/../matsunoya/」を「/matsunoya/」に
    return list(dict.fromkeys(links))


def mn_parse(html, url, cat):
    """商品ページ → サイズごとの商品のリスト"""
    soup = BeautifulSoup(html, "html.parser")
    h1 = soup.select_one("h1.ttl")
    if not h1: return []
    name = h1.get_text(strip=True)
    if MN_SKIP.search(name): return []
    img = soup.select_one(".article-thumb img")
    img = urljoin(url, img["src"]) if img and img.get("src") else ""
    prices = {}
    for li in soup.select("ul.ul-text li"):
        th, pr = li.select_one(".th"), li.select_one(".td .clr")
        if pr and num(pr.get_text(strip=True)) is not None:
            prices[th.get_text(strip=True) if th else ""] = int(num(pr.get_text(strip=True)))
    nuts = {}
    for li in soup.select(".nourishment li"):
        p = li.find("p")
        if not p: continue
        m = MN_NUT_RE.search(p.get_text(" ", strip=True))
        if not m: continue
        h = li.select_one(".txt")
        nuts[h.get_text(strip=True) if h else ""] = [float(x) for x in m.groups()]
    # 1サイズだけの商品は、価格・栄養のどちらかにサイズ名がないことがある
    if len(prices) == 1 and len(nuts) == 1:
        nuts = {next(iter(prices)): next(iter(nuts.values()))}
    slug = re.sub(r"\.html$", "", url.rsplit("/", 1)[-1])
    miso = "みそ汁も含まれ" in html
    out = []
    for size, price in prices.items():
        v = nuts.get(size)
        if not v: continue          # 栄養がないサイズは使わない
        out.append({
            "id": f"mn-{slug}" + (f"-{size}" if size else ""), "name": name, "size": size or None,
            "price": price, "kcal": v[0], "p": v[1], "f": v[2], "c": v[3], "salt": v[4], "fiber": None,
            "cat": cat, "url": url, "img": img, "miso": miso,
        })
    return out


def mn_role(it):
    c, n = it["cat"], it["name"]
    if re.search(r"^(単品)?(マヨネーズ|タルタルソース|鬼おろしポン酢|味噌ソース)$|ソース$", n): return "トッピング"
    if c in MN_MAIN_CATS: return "メイン"
    if c == "souzai" and re.search(r"かつ|フライ|唐揚", n): return "メイン"      # 単品のかつ（ごはんなし。ライスを付けられる）
    if c == "topping": return "サイドセット"       # 生野菜生玉子セットなど（メインと一緒に頼むセット）
    if c == "drink": return "飲み物"
    if re.match(r"^(ライス|ごはん|単品ライス)", n): return "ごはん"
    if re.search(r"みそ汁|豚汁|チゲ", n): return "汁物"
    if re.search(r"マヨネーズ|焼きのり|青ネギ|鬼おろし|たっぷりチーズ", n): return "トッピング"
    if re.search(r"ゼリー", n): return "デザート"
    return "サイド"


def mn_fetch():
    items, seen = [], set()
    for cat in MN_CATS:
        links = mn_list(cat)
        print(f"  {cat}: {len(links)}件")
        for u in links:
            if u in seen: continue
            seen.add(u)
            html = get(u)
            if html: items += mn_parse(html, u, cat)
    for it in items:
        it["role"] = mn_role(it)
        # ごはんが付いていないメイン（単品・皿）には、ライスを付けられる
        it["rice"] = it["role"] == "メイン" and it["cat"] != "souzai" and not re.search(r"単品", it["name"])
        it["daypart"] = ["朝"] if it["cat"] == "morning" else []
        it["isMiso"] = it["role"] == "汁物"
    return items
