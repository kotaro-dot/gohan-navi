# --- モスバーガー（公式メニューのJSON：価格・写真・栄養〔食物繊維まで〕） ---
# ノートブックの共通セルの get() / num() / re / json を使う
MOS = "https://www.mos.jp"
# お子さまセット（11）は除く。限定（26）はほかと重なるので最後に読む
MOS_CATS = [(27, "とびきり"), (1, "ハンバーガー"), (35, "ライスバーガー・ホットドッグ"), (30, "菜摘"), (33, "ソイ"),
            (32, "低アレルゲン"), (12, "朝モス"), (7, "サイド"), (34, "ドリンク・スープ"), (9, "デザート"), (26, "限定")]
MOS_SIZE = {1: "S", 2: "M", 3: "L"}
MOS_NUT = {"エネルギー": "kcal", "たんぱく質": "p", "脂質": "f", "炭水化物": "c", "食物繊維": "fiber", "食塩相当量": "salt"}
MOS_SKIP = re.compile(r"テイクアウト限定|冷凍|パック|本入り|ソース$|ディップ|ハラペーニョ|^和風ドレッシング|ジャム|フライデー")


def mos_nut(arr):
    v = {}
    for n in arr or []:
        k = MOS_NUT.get(n.get("name"))
        if k: v[k] = num(re.sub(r"[^\d.]", "", (n.get("quantity") or "").split("～")[0]))
    return v


def mos_role(cat, name):
    if cat in ("とびきり", "ハンバーガー", "ライスバーガー・ホットドッグ", "菜摘", "ソイ", "低アレルゲン"): return "バーガー"
    if cat == "朝モス": return "サイド" if re.search(r"トースト", name) else "バーガー"
    if cat == "サイド": return "サイド"
    if cat == "デザート": return "デザート"
    if re.search(r"スープ|チャウダー|ポタージュ", name): return "汁物"
    if re.search(r"シェイク", name): return "デザート"
    if cat == "ドリンク・スープ": return "飲み物"
    # 限定メニュー：名前で判断
    if re.search(r"バーガー|ドッグ", name): return "バーガー"
    if re.search(r"ケーキ|おしるこ|パンケーキ", name): return "デザート"
    if re.search(r"エール|ティー|コーヒー|ラテ|ジュース|ソーダ|コーラ", name): return "飲み物"
    return "サイド"


def mos_fetch():
    items, seen = [], set()
    for cid, cat in MOS_CATS:
        txt = get(f"{MOS}/data/menu/menu_category/{cid}.json")
        if not txt: continue
        arr = json.loads(txt)
        print(f"  {cat}: {len(arr)}件")
        for x in arr:
            if x["id"] in seen: continue
            seen.add(x["id"])
            name = re.sub(r"\s+", " ", x["name"]).strip()
            if MOS_SKIP.search(name): continue
            note = " ".join(str(x.get(k) or "") for k in ("descrip_2", "descrip_3"))
            role = mos_role(cat, name)
            daypart = ["朝"] if cat == "朝モス" else (["夕"] if re.search(r"15時", name + note) else [])
            parts = []
            if x.get("group"):
                for g in sorted(x["group"].values(), key=lambda g: g.get("size") or 0):
                    parts.append((g["menu_id"], MOS_SIZE.get(g.get("size")), g.get("price"), g.get("image4"), mos_nut(g.get("nutrition"))))
            else:
                parts.append((x["id"], None, x.get("price"), x.get("image4"), mos_nut(x.get("nutrition"))))
            for mid, size, price, img, v in parts:
                if not price or any(v.get(k) is None for k in ("kcal", "p", "f", "c")): continue
                items.append({
                    "id": f"mos-{mid}", "name": name, "size": size, "price": int(price),
                    "kcal": v["kcal"], "p": v["p"], "f": v["f"], "c": v["c"], "fiber": v.get("fiber"), "salt": v.get("salt"),
                    "cat": cat, "role": role, "daypart": daypart,
                    "url": f"{MOS}/menu/detail/?menu_id={x['id']}&c_id={cid}",
                    "img": f"{MOS}/img/menu/{mid}/{img}" if img else (f"{MOS}/img/menu/{x['id']}/{x['image4']}" if x.get("image4") else ""),
                })
    return items


# セット：バーガーに「セット料金」を足すと、サイド＋ドリンクが付く（公式のセット説明から料金を読む）
MOS_SET_DEF = [  # (セット名, サイドの商品名, サイドのサイズ)
    ("レギュラーセット", "フレンチフライポテト", "M"), ("レギュラーセット", "オニポテ", None),
    ("ポテトSセット", "フレンチフライポテト", "S"), ("ポテトLセット", "フレンチフライポテト", "L"),
    ("サラダセット", "こだわりサラダ", None), ("モスチキンセット", "モスチキン", None),
]
# セットのドリンク（Mサイズ。＋料金なしで選べるもの）
MOS_SET_DRINK = re.compile(r"ペプシ|ジンジャーエール|メロンソーダ|ウーロン|アイスコーヒー|アイスティー|ブレンドコーヒー|^紅茶")


def mos_sets(items):
    html = get(f"{MOS}/common/inc/menu/detail_parts_set_menu.html") or ""
    text = re.sub(r"<[^>]+>", " ", html)
    price = {m.group(1): int(m.group(2).replace(",", "")) for m in re.finditer(r"(\S+セット)\s*¥\s*([\d,]+)", text)}
    drinks = [i for i in items if i["role"] == "飲み物" and i["size"] in ("M", None) and MOS_SET_DRINK.search(i["name"])
              and "限定" not in i["cat"]]
    out = []
    for sname, side_name, size in MOS_SET_DEF:
        if sname not in price: continue
        side = next((i for i in items if i["name"].startswith(side_name) and i["size"] == size), None)
        if side: out.append({"name": sname, "add": price[sname], "side": side["id"], "drinks": [d["id"] for d in drinks]})
    return out
