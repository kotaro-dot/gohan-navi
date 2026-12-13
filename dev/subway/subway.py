# --- サブウェイ（価格・写真・栄養はすべて公式の商品ページ） ---
# ノートブックの共通セルの get() / num() / re / BeautifulSoup を使う
# カテゴリ一覧 /menu/category/<sandwich・wrap・salad・sidemenu・morning>/ → 商品ページ /menu/<slug>/
# 商品ページ：h1 が名前、「単品 ¥ 630」または「レギュラー ¥ 430」、「フットロング ¥ 1,210」、
#   栄養は「エネルギー たんぱく質 328kcal 15.5g 脂質 炭水化物 12.2g 40.9g … 食塩相当量 1111mg 2.8g」（レギュラー1本・おすすめのパンの値）
# フットロングはレギュラーの2本分として栄養を2倍にする。ポテトはS（公式の栄養）とM（カロリーの比で計算）
# モーニングの「サンドセット」「ドリンクセット」はドリンク付きの価格（栄養はサンドだけ）で朝だけ。スープセット・ドリンクセット（サイド）・お子さまは使わない
from urllib.parse import urljoin
SW = "https://subway.co.jp"
SW_CATS = ["sandwich", "wrap", "salad", "sidemenu", "morning"]
SW_NUT = re.compile(r"エネルギー\s*たんぱく質\s*([\d.]+)\s*kcal\s*([\d.]+)\s*g\s*脂質\s*炭水化物\s*([\d.]+)\s*g\s*([\d.]+)\s*g.*?食塩相当量\s*[\d.,]+\s*mg\s*([\d.]+)\s*g")


def sw_role(cat, name):
    if cat in ("sandwich", "wrap", "morning"): return "メイン"
    if cat == "salad": return "メイン"     # 800円台からの食事サラダ（サンドの代わりに1つ）
    if re.search(r"スープ", name): return "汁物"
    if re.search(r"クッキー|チョコチップ|マカダミア", name) or cat == "sidemenu" and re.search(r"クッキー", name): return "デザート"
    return "サイド"


def sw_fetch():
    items, seen = [], set()
    for cat in SW_CATS:
        soup = BeautifulSoup(get(f"{SW}/menu/category/{cat}/") or "", "html.parser")
        links = list(dict.fromkeys(a["href"] for a in soup.select("a[href]") if re.fullmatch(r"/menu/[^/]+/", a["href"]) and not re.search(r"category|allergy|how-to|order", a["href"])))
        print(f"  {cat}: {len(links)}ページ")
        for href in links:
            if (cat, href) in seen: continue
            seen.add((cat, href))
            h = get(urljoin(SW, href))
            if not h: continue
            s2 = BeautifulSoup(h, "html.parser")
            for x in s2(["script", "style"]): x.decompose()
            t = re.sub(r"\s+", " ", s2.get_text(" ", strip=True))
            h1 = s2.select_one("h1") or s2.select_one("h2")
            name = h1.get_text(" ", strip=True) if h1 else ""
            m = SW_NUT.search(t)
            if not name or not m or re.search(r"ご注文方法|スープセット|ドリンクセット$|ポテトドリンク|クッキードリンク|スープドリンク|キッズ|お子さま", name): continue
            kcal, p, f, c, salt = (float(x) for x in m.groups())
            og = s2.select_one('meta[property="og:image"]')
            img = og["content"] if og else ""
            slug = href.strip("/").split("/")[-1]
            base = {"salt": salt, "fiber": None, "cat": cat, "daypart": ["朝"] if cat == "morning" else [], "img": img, "url": urljoin(SW, href)}
            disp = name + "（サラダ）" if cat == "salad" else name     # サンドと同じ名前（ハムなど）があるので
            reg = re.search(r"(?:単品|レギュラー)\s*¥\s*([\d,]+)", t)
            if cat == "sidemenu" and re.search(r"（S）\s*¥", t):        # ポテト：S と M
                ms = re.search(r"（S）\s*¥\s*([\d,]+)\s*([\d.]+)\s*kcal", t)
                mm = re.search(r"（M）\s*¥\s*([\d,]+)\s*([\d.]+)\s*kcal", t)
                for sz, mt in (("S", ms), ("M", mm)):
                    if not mt: continue
                    k = float(mt.group(2)); r = k / kcal if kcal else 1
                    items.append({"id": f"sw-{slug}-{sz}", "name": name, "displayName": f"{name}（{sz}）", "size": sz,
                                  "price": int(mt.group(1).replace(",", "")), "kcal": k, "p": round(p * r, 1), "f": round(f * r, 1), "c": round(c * r, 1),
                                  **{**base, "salt": round(salt * r, 1)}, "role": "サイド"})
                continue
            if not reg:
                reg = re.search(r"¥\s*([\d,]+)", t)                         # スープ・クッキー・モーニングのセット（「¥ 580～」）
            if not reg: continue
            withDrink = cat == "morning" and "セット" in name
            items.append({"id": f"sw-{slug}", "name": name, "displayName": disp + ("（ドリンク付き）" if withDrink else ""), "size": None,
                          "price": int(reg.group(1).replace(",", "")), "kcal": kcal, "p": p, "f": f, "c": c, **base,
                          "role": sw_role(cat, name), "withDrink": withDrink})
            fl = re.search(r"フットロング\s*¥\s*([\d,]+)", t)
            if fl and cat in ("sandwich", "wrap"):
                items.append({"id": f"sw-{slug}-fl", "name": name, "displayName": f"{name}（フットロング）", "size": "フットロング",
                              "price": int(fl.group(1).replace(",", "")), "kcal": kcal * 2, "p": round(p * 2, 1), "f": round(f * 2, 1), "c": round(c * 2, 1),
                              **{**base, "salt": round(salt * 2, 1)}, "role": "メイン", "withDrink": False})
    return items
