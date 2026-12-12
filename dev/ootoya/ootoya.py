# --- 大戸屋（店舗ごとのメニュー一覧に価格、商品ページに栄養〔食物繊維まで〕と写真） ---
# ノートブックの共通セルの get() / num() / re / BeautifulSoup を使う
# メニューと価格は店舗ごと。OD_STORE は店舗の番号（27186 = 池袋東口店、東京都）
# 定食（ご飯・味噌汁・漬物付き）と単品の両方がある商品は、2つの商品にする。炭水化物は「糖質＋食物繊維」
import unicodedata
OD = "https://www.ootoya.com"
OD_SKIP_SEC = re.compile(r"キッズ|アルコール|お酒|アレルギー|店舗情報")
OD_SKIP = re.compile(r"お子様|<変更>|〈変更〉|ビール|ハイボール|サワー|酒|弁当|オードブル|ドリンクバー")
OD_NUT = {"エネルギー": "kcal", "たんぱく質": "p", "脂質": "f", "糖質": "sugar", "炭水化物": "c", "食物繊維": "fiber", "食塩相当量": "salt"}


def od_list():
    html = get(f"{OD}/menu_list/index/{OD_STORE}")
    if not html: return []
    soup = BeautifulSoup(html, "html.parser")
    out, seen, sec, done = [], set(), "", False
    for el in soup.find_all(["h3", "a"]):
        if el.name == "h3":
            if "c-heading-no2" not in (el.get("class") or []): continue
            if sec == "デザート": done = True        # デザートの後ろはテイクアウト（限定・弁当・惣菜・オードブル）
            sec = el.get_text(" ", strip=True); continue
        if done: break
        if "c-card-01" not in (el.get("class") or []): continue
        u = el.get("href") or ""
        u = u if u.startswith("http") else OD + u
        if u in seen or OD_SKIP_SEC.search(sec): continue
        seen.add(u)
        t = el.select_one(".c-card-01__title"); p = el.select_one(".c-card-01__price"); sp = el.select_one(".c-card-01__single-price")
        pr = lambda e: int(num(re.sub(r"[^\d,]", "", e.get_text("", strip=True).split("円")[0]))) if e else None
        out.append({"sec": sec, "url": u, "name": unicodedata.normalize("NFKC", t.get_text(" ", strip=True)) if t else "",
                    "price": pr(p), "single": pr(sp)})
    return out


def od_nutrition(html):
    """商品ページ → {タブ名: 栄養}（タブがない商品は「単品」）"""
    soup = BeautifulSoup(html, "html.parser")
    labels = {b.get("aria-controls"): b.get_text(strip=True) for b in soup.select(".c-tab-01__control button")}
    out = {}
    for panel in soup.select(".c-tab-01__content"):
        lab = labels.get(panel.get("id"), "単品")
        v = {}
        for tr in panel.select("tr"):
            th, td = tr.find("th"), tr.find("td")
            if th and td and th.get_text(strip=True) in OD_NUT:
                x = num(re.sub(r"[^\d.]", "", td.get_text(strip=True)))
                if x is not None: v[OD_NUT[th.get_text(strip=True)]] = x
        if "c" not in v and "sugar" in v: v["c"] = round(v["sugar"] + v.get("fiber", 0), 1)
        if all(k in v for k in ("kcal", "p", "f", "c")): out[lab] = v
    return out


def od_role(sec, name):
    if re.search(r"限定メニュー|定食", sec) and not re.search(r"汁|牡蠣フライ\s*2個", name): return "メイン"
    if re.search(r"麺のセット|蕎麦|うどん", name): return "メイン"
    if re.search(r"^(ご飯|五穀ご飯)", name): return "ごはん"
    if re.search(r"味噌汁|みそ汁|汁$", name): return "汁物"
    if "デザート" in sec: return "デザート"
    if re.search(r"ドリンク|カフェ", sec): return "飲み物"
    return "サイド"


def od_fetch():
    items = []
    lst = od_list()
    print(f"  一覧: {len(lst)}品")
    for x in lst:
        if not x["name"] or not x["price"] or OD_SKIP.search(x["name"]): continue
        html = get(x["url"])
        if not html: continue
        nut = od_nutrition(html)
        if not nut: continue
        mid = re.search(r"/(\d+)/?$", x["url"]).group(1)
        role = od_role(x["sec"], x["name"])
        base = {"name": x["name"], "img": f"{OD}/files/menu_img/{mid}.jpg", "url": x["url"], "role": role,
                "cat": "main" if role == "メイン" else "side", "daypart": ["朝"] if "朝" in x["sec"] else []}
        def add(id_, price, v, **kw):
            items.append({**base, "id": id_, "size": None, "price": price, "kcal": v["kcal"], "p": v["p"], "f": v["f"], "c": v["c"],
                          "salt": v.get("salt"), "fiber": v.get("fiber"), **kw})
        if role == "メイン" and "ご飯" in nut:
            add(f"od-{mid}", x["price"], nut["ご飯"], rice=True, miso=True)                       # 定食（ご飯・味噌汁・漬物付き）
            if x["single"] and "単品" in nut:
                add(f"od-{mid}-s", x["single"], nut["単品"], rice=bool(re.search(r"丼|重|ご飯", x["name"])), displayName=x["name"] + "（単品）", single=True)
        else:
            v = nut.get("単品") or next(iter(nut.values()))
            teishoku = role == "メイン" and "定食" in x["name"]                                     # 毎日定食など（ご飯・味噌汁付きの値）
            add(f"od-{mid}", x["price"], v, rice=role == "メイン" and (teishoku or bool(re.search(r"丼|重|セット|ご飯", x["name"]))),
                miso=teishoku, isMiso=role == "汁物")
    return items
