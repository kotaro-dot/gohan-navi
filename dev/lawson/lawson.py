# --- ローソン（関東の栄養値） ---
LAW = "https://www.lawson.co.jp"
LAW_CATS = [  # (URLのパス, カテゴリ名)
    ("rice", "おにぎり"), ("sushi", "お寿司"), ("bento", "お弁当"), ("chilledbento", "チルド弁当"),
    ("sandwich", "サンドイッチ・ロールパン"), ("bakery", "パン（ベーカリー）"), ("pasta", "パスタ"),
    ("noodle", "そば・うどん・中華麺"), ("salad", "サラダ"), ("select/osozai", "お惣菜"), ("soup", "スープ"),
    ("gratin", "グラタン・ドリア"), ("konamono", "お好み焼・たこ焼き"), ("fry", "揚げ物"),
    ("chukaman", "中華まん"), ("oden", "おでん"), ("machikadochubo", "まちかど厨房"),
    ("machikadochubo/sandwich", "まちかど厨房 サンド"), ("machikadochubo/bento", "まちかど厨房 弁当"),
    ("machikadochubo/rice", "まちかど厨房 おにぎり"), ("machikadochubo/osozai", "まちかど厨房 惣菜"),
    ("coffee", "コーヒー"), ("dessert", "デザート"),
]
# 関東で買えない商品の注記を1文ずつ判定する
def law_kanto_ok(note):
    for sent in [x.strip() for x in (note or "").split("※") if x.strip()]:
        kanto = re.search(r"関東(?!\(一部\))", sent)
        if re.search(r"のみの?お?取り?扱い", sent):          # 「〇〇地域のみのお取り扱い」
            if "関東" not in sent: return False
            continue
        if re.search(r"取り?扱いして(おり)?ません|販売しておりません", sent) and kanto: return False
        if re.search(r"(地域|エリア)限定", sent) and "関東" not in sent: return False
    return True

def law_list(path):
    html = get(f"{LAW}/recommend/original/{path}/")
    if not html: return []
    soup = BeautifulSoup(html, "html.parser")
    out = []
    for a in soup.select('a[href*="/recommend/original/detail/"]'):
        if not a.select_one("p.ttl"): continue
        note = " ".join(x.get_text(" ", strip=True) for x in a.select(".smalltxt li"))
        out.append((a["href"], note))
    return out

LAW_NUT = {"熱量": "kcal", "たんぱく質": "p", "脂質": "f", "炭水化物": "c", "食物繊維": "fiber", "食塩相当量": "salt"}
def law_item(href, cat):
    html = get(LAW + href if href.startswith("/") else href)
    if not html: return None
    soup = BeautifulSoup(html, "html.parser")
    name = soup.select_one(".rightBlock h2.ttl") or soup.select_one("h2.ttl")
    price = soup.select_one("dl.price dd span")
    vals = {}
    for dl in soup.select(".nutritionFacts_table dl"):
        dt, dd = dl.find("dt"), dl.find("dd")
        if dt and dd and dt.get_text(strip=True) in LAW_NUT:
            vals[LAW_NUT[dt.get_text(strip=True)]] = num(re.sub(r"[^\d.]", "", dd.get_text()))
    if not (name and price and all(vals.get(k) is not None for k in ("kcal", "p", "f", "c"))): return None
    img = soup.select_one(".leftBlock img")
    return {
        "id": "law-" + re.search(r"detail/(\d+)_", href).group(1),
        "name": name.get_text(strip=True), "price": int(num(price.get_text())),
        "kcal": vals["kcal"], "p": vals["p"], "f": vals["f"], "c": vals["c"],
        "fiber": vals.get("fiber"), "salt": vals.get("salt"), "cat": cat,
        "url": LAW + href, "img": (LAW + img["src"]) if img and img.get("src", "").startswith("/") else (img["src"] if img else ""),
    }
