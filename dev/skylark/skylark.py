# --- すかいらーくグループ（ガスト…）：価格・カロリー・食塩・写真は公式の商品ページが読む公開JSON、PFCは材料からの推定 ---
# ノートブックの共通セルの get() / num() / re / load_estimates() / est_get() / est_apply() を使う
# 公式：/<brand>/menu/json/menu_detail.json（商品ページ /<brand>/menu/menu_detail.html?mid=… の body の data-json）
#   list[]: menu_name・category_name・menu_time（"OPEN～10:30" は朝）・valiation[]（money「￥1,299<span>(税込￥1,429)</span>」・calorie・salt）・menu_image
# PFC：dev/estimate/recipes_skylark.py（名前ごとの材料と量）→ pfc_estimates.json。新メニューはレシピを足すまで提案に出ない
# ランチの「（ライス付き）」は公式カロリーがライスなしの値なので、ライスのカロリーと推定を足す。
#   「…ランチ(セットサラダ・ドリンクバー付き)」はカロリーにサラダが入っているので、推定にサラダを足す
import unicodedata, json
SK = "https://www.skylark.co.jp"
SK_SKIP_CAT = r"アルコール|ハッピーアワー|ドリンク|キッズ|お子様|お子さま|低アレルゲン|ラッキー|トッピング|ランチ特別価格|サワー|ハイボール|ビール|焼酎|紹興酒|ワイン|梅酒|宴会|晩酌|^日替わりランチ$"
SK_SKIP_NAME = r"【お得】|［追加］|\[追加\]|追加　|限定】|ドリンクバーセット|日替わりランチ|ポタージュセット|おかわり|醤油（小）ラーメン|醤油小ラーメン付き|スープバー"


def sk_norm(s): return re.sub(r"[\s　]", "", unicodedata.normalize("NFKC", s or ""))


def sk_role(cat, name):
    n = name
    if re.search(r"デザート|サンデー|ゼリー", cat) or (re.search(r"パンケーキ／ミニ", cat) and "セット" not in n): return "デザート"
    if re.fullmatch(r"豚汁|味噌汁|とうもろこしのポタージュ", n): return "汁物"
    if re.fullmatch(r"ライス|少なめライス|大ライス|ひじき雑穀ごはん|ソフトフランスパン|ハーフソフトフランスパン|トースト", n): return "白ごはん"
    if re.match(r"ミニ.*丼", n): return "ごはん"
    if re.fullmatch(r"和食セット|豚汁セット", n) or re.match(r"ライス\s*or\s*パン", n): return "セット"
    if re.search(r"小さなおかず|サラダ／スープ", cat): return "サイド"
    if re.search(r"ちょいピザ|〔ハーフ〕|ミニ大葉おろしうどん|ゆで卵|^温泉卵$|^パンケーキ$", n): return "サイド"
    if re.match(r"(から好しから揚げ|博多明太から揚げ\[)", n) and "定食" not in n: return "サイド"
    return "メイン"


def bm_role(cat, n):
    """バーミヤン"""
    if "デザ" in cat: return "デザート"
    if n == "ごはん": return "白ごはん"
    if cat.startswith("セット") and n.endswith("セット"): return "セット"
    if re.search(r"逸品|ぴったりサイズ|点心|前菜|揚げ物", cat) or re.fullmatch(r"海老チーズボール|鱈の唐揚げ|海老春巻（2本）|青菜炒め", n): return "サイド"
    return "メイン"


def bm_rice(n):
    """ごはんが付いているか（ラーメン・麺は付いていないので、半チャーハン・ごはんのセットを足せる）"""
    return bool(re.search(r"チャーハン|丼|天津飯|ごはん|定食|ランチ|ホイコーソース$", n))


def sk_rice(name):
    return bool(re.search(r"定食|膳|丼|重|カレー|オムライス|ドリア|ごはん付|ライス付|ランチ\(セットサラダ|雑炊|うどん|ちゃんぽん|パスタ|ミートソース|"
                          r"カルボナーラ|出汁醤油|ピザ|バーガー|サンド|トースト|パンケーキ|モーニングプレート|豚チゲ", name))


SK_CFG = {"gusto": (sk_role, sk_rice), "bamiyan": (bm_role, bm_rice)}


def sk_price(v):
    """表示と同じ計算：tax 0＝税込、1・2＝税抜（×1.1）、3＝×1.08、4＝文字列（「税込￥1,429」）"""
    t, money = str(v.get("tax") or ""), str(v.get("money") or "")
    if t == "4" or not re.fullmatch(r"[\d,]+", money):
        m = re.search(r"税込\s*[￥¥]\s*([\d,]+)", money) or re.search(r"[￥¥]\s*([\d,]+)", money)
        return int(m.group(1).replace(",", "")) if m else None
    n = int(money.replace(",", ""))
    return n if t == "0" else round(n * 1.08) if t == "3" else round(n * 1.1)


def sk_fetch(brand, prefix):
    role_fn, rice_fn = SK_CFG[brand]
    est = load_estimates(brand)
    print(f"  推定PFCのレシピ: {len(est)}品")
    raw = get(f"{SK}/{brand}/menu/json/menu_detail.json")
    L = json.loads(raw)["list"] if raw else []
    print(f"  公式JSON: {len(L)}品")
    rice_kcal = next((num(v["calorie"]) for m in L if m["menu_name"] in ("ライス", "ごはん") for v in m.get("valiation") or []), 247)
    rice_est = est_get(est, "ライス"); salad_est = est_get(est, "トマトのグリーンサラダ")
    items, seen, nopfc = [], set(), []
    for m in L:
        name, cat = (m.get("menu_name") or "").strip(), m.get("category_name") or ""
        if re.search(SK_SKIP_CAT, cat) or re.search(SK_SKIP_NAME, name): continue
        for v in m.get("valiation") or [{}]:
            price, kcal = sk_price(v), num(v.get("calorie"))
            if not price or not kcal: continue
            nm = name + (f"（{v['name']}）" if v.get("name") else "")
            morning = (m.get("menu_time") or "").startswith("OPEN")
            key = (sk_norm(nm), morning)          # 朝の「追加」（ライス・トースト・味噌汁…）は朝だけの安い価格なので別の商品
            if key in seen: continue
            seen.add(key)
            lunch = "ランチ" in cat or (m.get("menu_time") or "").startswith("平日")
            e = est_get(est, nm)
            if lunch and e is None:               # ランチは同じ料理の推定＋ライス・サラダ
                base = re.sub(r"ランチ?\((ライス付き|セットサラダ・ドリンクバー付き)\)$|\((ライス付き)\)$", "", nm)
                b = est_get(est, base) or next((x for k, x in est.items() if sk_norm(k) == sk_norm(base)), None)
                add = rice_est if "ライス付き" in nm else salad_est if "セットサラダ" in nm else None
                if b and add: e = {k: b[k] + add[k] for k in ("kcal", "p", "f", "c", "fiber")}
                if "ライス付き" in nm: kcal += rice_kcal
            it = {"id": f"{prefix}-{m['menu_uid']}" + (f"-{v['name']}" if v.get("name") else ""), "name": nm, "price": price, "kcal": kcal, "salt": num(v.get("salt")),
                  "cat": cat, "role": role_fn(cat, nm), "rice": rice_fn(nm),
                  "miso": bool(re.search(r"定食|膳|味噌汁・漬物付|和食セット", nm)),
                  "isMiso": bool(re.fullmatch(r"豚汁|味噌汁|和食セット|豚汁セット", nm)),
                  "daypart": ["朝"] if morning else ["昼"] if lunch else [],
                  "img": SK + m["menu_image"] if m.get("menu_image") else ""}
            items.append(est_apply(it, e))
            if it["p"] is None: nopfc.append(f'{nm}（{it["pfc_source"]}）')
    print(f"  {len(items)}品、推定PFCを付けられなかったもの（提案には使わない）:", nopfc)
    return items
