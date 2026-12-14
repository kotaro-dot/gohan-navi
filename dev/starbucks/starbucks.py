# --- スターバックス（フード。栄養は公式の栄養成分ページが読むJSON、価格・写真は公式メニューの商品ページ） ---
# ノートブックの共通セルの get() / re / json を使う
# 栄養：product.starbucks.co.jp/allergy/json/nutritions.json（公式「栄養成分情報」ページが読み込む公開のJSON。robots は /line/qr/ だけ禁止）
#   STARBUCKS.food.kbn_1.categories.<c01…>.menu_groups[]：url_jan_code・product_name_ja・nutrition_by_milk.STANDARD[0]
#   （calory・protein・lipid・carbohydrate・salt_eq・dietary_fiber）
# 価格：menu.starbucks.co.jp/<JANコード>（静的HTML、p.product-information__price の「¥310」＝店内飲食の税込価格。robots は /search だけ禁止）
# 写真：asset.menu.starbucks.co.jp/public/sku_images/<JAN>/<JAN>_1_s.jpg（500px。_m 1000px、_l 2000px もある）
# カテゴリ：季節のおすすめ・デザート・ペストリー・サンドイッチ・パッケージフード（袋菓子なので除く）・その他フード
# 【一部店舗】の商品は除く。チョコ・あん・ベリーの甘いサンドはスイーツ扱い
# ドリンクは今は入れない（Bowlet にドリンクの設定がまだないため）
SB_NUT = "https://product.starbucks.co.jp/allergy/json/nutritions.json"
SB_MENU = "https://menu.starbucks.co.jp/"
SB_IMG = "https://asset.menu.starbucks.co.jp/public/sku_images/{0}/{0}_1_s.jpg"
SB_MEAL = re.compile(r"サンド|フィローネ|トルティーヤ|ベーグル|キッシュ|ソーセージパイ|ラップ|カンパーニュ|ホットドッグ|パニーニ|ピザ|グラタン|ドリア|スープ|サラダ")


SB_SWEET = re.compile(r"チョコ|あん|ブルーベリー|ストロベリー|スコーン|ケーキ|タルト|ドーナツ")


def sb_role(cat, name):
    if SB_SWEET.search(name): return "スイーツ"
    if cat == "サンドイッチ" or SB_MEAL.search(name): return "メイン"
    return "スイーツ"


def sb_fetch():
    try:
        nut = json.loads(get(SB_NUT) or "{}")
        cats = nut["STARBUCKS"]["food"]["kbn_1"]["categories"]
    except Exception as e:
        print("  栄養のJSONを読めませんでした:", e); return []
    items, seen, noprice = [], set(), []
    for c in cats.values():
        cat = c.get("category_name_ja", "")
        if cat == "パッケージフード": continue
        for g in c.get("menu_groups", []):
            jan = g.get("url_jan_code"); name = re.sub(r"\s*※.*$", "", re.sub(r"&reg;", "®", g.get("product_name_ja", ""))).strip()
            name = re.sub(r"[\s　]+", " ", name)
            if not jan or jan in seen or not g.get("is_menu_product", True) or "一部店舗" in name: continue
            seen.add(jan)
            n = (g.get("nutrition_by_milk") or {}).get("STANDARD") or []
            if not n: continue
            n = n[0]
            h = get(SB_MENU + jan) or ""
            m = re.search(r'product-information__price[^>]*>\s*¥\s*([\d,]+)', h)
            if not m: noprice.append(name); continue
            fl = lambda k: n.get(k) if isinstance(n.get(k), (int, float)) else None
            items.append({"id": "sb-" + jan, "name": name, "displayName": name, "price": int(m.group(1).replace(",", "")),
                          "kcal": fl("calory"), "p": fl("protein"), "f": fl("lipid"), "c": fl("carbohydrate"),
                          "salt": fl("salt_eq"), "fiber": fl("dietary_fiber"), "cat": cat, "role": sb_role(cat, name),
                          "daypart": [], "img": SB_IMG.format(jan)})
            time.sleep(0.3)
    print("  価格が見つからなかったもの:", noprice)
    return [i for i in items if i["kcal"] is not None]
