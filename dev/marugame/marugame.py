# --- 丸亀製麺（価格・写真・栄養はすべて公式の商品ページ） ---
# ノートブックの共通セルの get() / num() / re / json を使う
# 一覧 /menu/<カテゴリ>/ と商品ページ /menu/<カテゴリ>/<id>/ の __NEXT_DATA__（Next.js のデータ）を読む
#   一覧：props.pageProps.menus.shop（id・名前・attributes）
#   商品：detail.price（small/regular/large/xlarge/piece）、detail.image.url、nutritionItemData.items（温冷・サイズごとの栄養）
# うどんは並・大・得を1品ずつ（温と冷の両方があるものは別の商品）。お子さま・家族うどん・お持ち帰り専用は除く。薬味・トッピングは使わない
MG = "https://www.marugame.com"
MG_CATS = ["udon", "tempura", "gohanmono"]
MG_SIZE = {"小": "small", "並": "regular", "大": "large", "得": "xlarge", "": "piece"}


def mg_data(url):
    h = get(url) or ""
    m = re.search(r'<script id="__NEXT_DATA__"[^>]*>(.*?)</script>', h, re.S)
    return json.loads(m.group(1))["props"]["pageProps"] if m else {}


def mg_role(cat, d):
    name = d.get("name", "")
    if cat == "tempura": return "サイド"
    if cat == "gohanmono": return "ごはん"      # 白ごはん・おむすび・いなり・ミニ丼（うどんに付ける）
    return "メイン"


def mg_fetch():
    items, seen = [], set()
    for cat in MG_CATS:
        lst = (mg_data(f"{MG}/menu/{cat}/").get("menus") or {}).get("shop") or []
        print(f"  {cat}: {len(lst)}品")
        for x in lst:
            mid, name = x.get("id"), x.get("name", "")
            at = x.get("attributes") or {}
            if not mid or mid in seen: continue
            seen.add(mid)
            if re.search(r"お子さま|家族", name) or at.get("takeout_only") or at.get("kids_12_and_under") or at.get("limited_kids"): continue
            P = mg_data(f"{MG}/menu/{cat}/{mid}/")
            d, nut = P.get("detail") or {}, (P.get("nutritionItemData") or {}).get("items") or []
            price = d.get("price") or {}
            temps = {n.get("temperature", "") for n in nut}
            if cat == "gohanmono" and not re.search(r"いなり|ごはん|丼", name): name = f"おむすび（{name}）"   # 「鮭」「梅」だけでは分かりにくい
            img = ((d.get("image") or {}).get("url") or "")
            for n in nut:
                size, temp = n.get("size", ""), n.get("temperature", "")
                pr = price.get(MG_SIZE.get(size, "")) or (price.get("piece") if not size else None) or (price.get("regular") if not size else None)
                kcal = num(n.get("energy"))
                if not pr or kcal is None: continue
                tag = "・".join(x for x in (size, temp if len(temps) > 1 else "") if x)
                disp = name + (f"（{tag}）" if tag else "")
                items.append({"id": f"mg-{mid}-{size or 'x'}-{temp or 'x'}", "name": name, "displayName": disp,
                              "size": size or None, "temp": temp or None, "price": int(pr),
                              "kcal": kcal, "p": num(n.get("protein")), "f": num(n.get("fat")), "c": num(n.get("carbohydrate")),
                              "salt": num(n.get("saltEquivalent")), "fiber": None,
                              "cat": "set" if d.get("is_set_menu") else cat, "role": mg_role(cat, d),
                              "rice": bool(d.get("is_set_menu")) or cat == "gohanmono",
                              "daypart": [], "img": img, "url": f"{MG}/menu/{cat}/{mid}/"})
    return items
