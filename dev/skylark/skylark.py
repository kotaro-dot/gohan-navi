# --- すかいらーくグループ（ガスト…）：価格・カロリー・食塩・写真は公式の商品ページが読む公開JSON、PFCは材料からの推定 ---
# ノートブックの共通セルの get() / num() / re / load_estimates() / est_get() / est_apply() を使う
# 公式：/<brand>/menu/json/menu_detail.json（商品ページ /<brand>/menu/menu_detail.html?mid=… の body の data-json）
#   list[]: menu_name・category_name・menu_time（"OPEN～10:30" は朝）・valiation[]（money「￥1,299<span>(税込￥1,429)</span>」・calorie・salt）・menu_image
# PFC：dev/estimate/recipes_skylark.py（名前ごとの材料と量）→ pfc_estimates.json。新メニューはレシピを足すまで提案に出ない
# 公式カロリーがライスなしの値の商品（ガストの「(ライス付き)」ランチ、ジョナサンの「（ライス付）」・グリルランチ・膳・和朝食など。
#   説明文に「ライスの塩分・カロリーは含まれておりません」）は、ライスのカロリーと推定を足す（SK_CFG の rice_add）。
#   ガストの「…ランチ(セットサラダ・ドリンクバー付き)」はカロリーにサラダが入っているので、推定にサラダを足す
# ジョナサンのライス・和食セットは公式カロリーがないので、カロリーも材料からの推定（kcal_est）
import unicodedata, json
SK = "https://www.skylark.co.jp"
SK_SKIP_CAT = r"アルコール|ハッピーアワー|ドリンク|キッズ|お子様|お子さま|おこさま|低アレルゲン|ラッキー|トッピング|ランチ特別価格|サワー|ハイボール|ビール|焼酎|紹興酒|ワイン|梅酒|宴会|晩酌|^日替わりランチ$|ほろ夢|飲み放題|日本酒|コース|お酒"
SK_SKIP_NAME = r"【お得】|［追加］|\[追加\]|追加　|限定】|ドリンクバーセット|日替わりランチ|ポタージュセット|おかわり|醤油（小）ラーメン|醤油小ラーメン付き|スープバー|アペタイザーセット|プレミアムセット|日替）|昼プチセット|よるジョナ|〆セット|ドリンクバー（お料理|鍋用|十三穀米）$"


def sk_norm(s): return re.sub(r"[\s　]", "", unicodedata.normalize("NFKC", s or ""))


def sk_role(cat, name):
    n = name
    if re.search(r"デザート|サンデー|ゼリー", cat) or (re.search(r"パンケーキ／ミニ", cat) and "セット" not in n): return "デザート"
    if re.fullmatch(r"豚汁|味噌汁|とうもろこしのポタージュ", n): return "汁物"
    if re.fullmatch(r"ライス|少なめライス|大ライス|ひじき雑穀ごはん|ソフトフランスパン|ハーフソフトフランスパン|トースト", n): return "白ごはん"
    if re.match(r"ミニ.*丼", n): return "ごはん"
    if re.fullmatch(r"和食セット|豚汁セット", n) or re.match(r"ライス\s*or\s*パン", n): return "セット"
    if re.search(r"小さなおかず|サラダ／スープ", cat): return "サイド"
    if cat == "追加": return "サイド"                      # 朝の追加（納豆・温泉卵・パンケーキ…）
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


def jn_role(cat, n):
    """ジョナサン"""
    if re.search(r"デザート|ハーゲンダッツ", cat) or re.search(r"アイス$", n): return "デザート"
    if re.match(r"ライス・ご飯|米粉入りパン|セット米粉入りパン|トースト（単品）|パンケーキ（単品）", n): return "白ごはん"
    if n in ("和食セット", "セットリゾット"): return "セット"
    if re.fullmatch(r"オニオングラタンスープ|北海道産とうもろこしのポタージュ|みそ汁", n): return "汁物"
    if re.search(r"ごはん$|ガーリックライス|メキシカンピラフ|ちいさなビーフライスカレー", n) and n.startswith(("ちいさな", "ガーリック", "メキシカン")): return "ごはん"
    if n.startswith("ちいさな") and "モーニング" not in n: return "サイド"
    if re.search(r"ちいさなサイズ|おつまみ|サイドメニュー|単品|お料理とセット", cat) or re.fullmatch(r"納豆|たまご|セットサラダ.*", n): return "サイド"
    return "メイン"


def jn_rice(n):
    if re.match(r"(目玉焼き|スクランブルエッグ)モーニング", n): return False
    return bool(re.search(r"ライス|ご飯|ごはん|丼|重|膳|ピラフ|ドリア|カレー|オムライス|ガパオ|うどん|麺|らーめん|たんめん|パスタ|ピザ|マルゲリータ|"
                          r"トースト|サンド|パンケーキ|リゾット|ビンバ|モーニング|BEST3|ランチ$", n))


def ym_role(cat, n):
    """夢庵"""
    if re.search(r"スイーツ|ソフトクリーム", cat): return "デザート"
    if n in ("御飯", "小御飯", "大盛り御飯"): return "白ごはん"
    if n == "お味噌汁": return "汁物"
    if re.match(r"小.+丼$", n) or n in ("焼きおにぎり", "江戸前風深川御飯", "本ずわい蟹のせいろ御飯", "花鯛といくらのせいろ御飯"): return "ごはん"
    if re.search(r"おつまみ|サラダ|追加の一品", cat) or (cat == "天ぷら" and not re.search(r"丼|重$", n)): return "サイド"
    if re.search(r"唐揚げ（\d個）$|牡蠣フライ（\d個）$", n): return "サイド"   # おつまみと同じ品（季節のおすすめに先に出てくる）
    if cat.startswith("小丼"): return "サイド"
    return "メイン"


def ym_rice(n):
    return bool(re.search(r"御飯|ごはん|丼|重|膳|定食|ランチ|鍋セット|そば|うどん|せいろ|おにぎり", n))


JN_RICE_ADD = r"（ライス付）|（ご飯付）|ランチ$|\+ご飯|^(広島県産カキフライ膳|自家製厚切りひれかつ膳|若鶏のみぞれ煮膳)$|ごはん・みそ汁・海苔付"
# brand: (役割, ごはんの有無, ライスを足す商品の名前, ランチの名前から元の料理の名前にする関数, ライスの商品名, 公式カロリーがなくても推定で入れる商品)
SK_CFG = {
    "gusto": (sk_role, sk_rice, r"\(ライス付き\)$",
              lambda n: re.sub(r"ランチ?\((ライス付き|セットサラダ・ドリンクバー付き)\)$|\((ライス付き)\)$", "", n), "ライス", ()),
    "bamiyan": (bm_role, bm_rice, None, lambda n: n, "ごはん", ()),
    "jonathan": (jn_role, jn_rice, JN_RICE_ADD,
                 lambda n: re.sub(r"^【ジョナ得ランチ】|^（ジョナ得ランチ）|（ライス付）$|（ご飯付）$|ランチ$", "", n).strip(),
                 "ライス・ご飯・十三穀米（単品）", ("ライス・ご飯・十三穀米（単品）", "和食セット")),
    "yumean": (ym_role, ym_rice, None, lambda n: n, "御飯", ()),
}
MORNING_RE = r"^(OPEN|\d{1,2}:\d{2}～10:30)"
LUNCH_TIME_RE = r"^(平日|月～金\s*10:30)"


def sk_price(v):
    """表示と同じ計算：tax 0＝税込、1・2＝税抜（×1.1）、3＝×1.08、4＝文字列（「税込￥1,429」）"""
    t, money = str(v.get("tax") or ""), str(v.get("money") or "")
    if t == "4" or not re.fullmatch(r"[\d,]+", money):
        m = re.search(r"税込\s*[￥¥]\s*([\d,]+)", money) or re.search(r"[￥¥]\s*([\d,]+)", money)
        return int(m.group(1).replace(",", "")) if m else None
    n = int(money.replace(",", ""))
    return n if t == "0" else round(n * 1.08) if t == "3" else round(n * 1.1)


def sk_fetch(brand, prefix):
    role_fn, rice_fn, rice_add, base_fn, rice_name, kcal_est_ok = SK_CFG[brand]
    est = load_estimates(brand)
    print(f"  推定PFCのレシピ: {len(est)}品")
    raw = get(f"{SK}/{brand}/menu/json/menu_detail.json")
    L = json.loads(raw)["list"] if raw else []
    print(f"  公式JSON: {len(L)}品")
    rice_est = est_get(est, rice_name)
    rice_kcal = next((num(v["calorie"]) for m in L if m["menu_name"] == rice_name for v in m.get("valiation") or [] if num(v.get("calorie"))), None)
    if rice_kcal is None and rice_est: rice_kcal = round(rice_est["kcal"])          # ジョナサン：ライスの公式カロリーがない
    salad_est = est_get(est, "トマトのグリーンサラダ")
    def find(n): return est_get(est, n) or next((x for k, x in est.items() if sk_norm(k) == sk_norm(n)), None)
    items, seen, nopfc = [], set(), []
    for m in L:
        name, cat = (m.get("menu_name") or "").strip(), m.get("category_name") or ""
        if re.search(SK_SKIP_CAT, cat) or re.search(SK_SKIP_NAME, name): continue
        mt = (m.get("menu_time") or "").strip()
        for v in m.get("valiation") or [{}]:
            price, kcal = sk_price(v), num(v.get("calorie"))
            nm = name + (f"（{v['name']}）" if v.get("name") else "")
            kcal_est = False
            if not kcal and name in kcal_est_ok and find(name) and "十三穀米" not in (v.get("name") or ""):
                kcal, kcal_est, nm = round(find(name)["kcal"]), True, name
            if not price or not kcal: continue
            morning = bool(re.match(MORNING_RE, mt))
            key = (sk_norm(nm), morning)          # 朝の「追加」（ライス・トースト・味噌汁…）は朝だけの安い価格なので別の商品
            if key in seen: continue
            seen.add(key)
            lunch = "ランチ" in cat or bool(re.match(LUNCH_TIME_RE, mt))
            e = find(nm)
            add_rice = bool(rice_add and re.search(rice_add, nm)) and rice_kcal is not None
            if e is None:                         # ランチなど：元の料理の推定＋ライス（またはサラダ）
                base = base_fn(nm)
                b = next((find(c) for c in (base, base + "（単品）", "アンガス" + base) if base != nm and find(c)), None)
                if b:
                    add = rice_est if add_rice and not re.search(rice_add, base) else salad_est if "セットサラダ" in nm else None
                    e = {k: b[k] + (add[k] if add else 0) for k in ("kcal", "p", "f", "c", "fiber")}
            if add_rice: kcal += rice_kcal
            it = {"id": f"{prefix}-{m['menu_uid']}" + (f"-{v['name']}" if v.get("name") else ""), "name": nm, "price": price, "kcal": kcal, "salt": num(v.get("salt")),
                  "cat": cat, "role": role_fn(cat, nm), "rice": rice_fn(nm) or add_rice,
                  "miso": bool(re.search(r"定食|膳|味噌汁・漬物付|和食セット|みそ汁|味噌汁", nm)),
                  "isMiso": bool(re.fullmatch(r"豚汁|味噌汁|お味噌汁|みそ汁|和食セット|豚汁セット", nm)),
                  "daypart": ["朝"] if morning else ["昼"] if lunch else [],
                  "img": SK + m["menu_image"] if m.get("menu_image") else ""}
            if kcal_est: it["kcal_est"] = True
            if add_rice: it["kcal_note"] = "ライスの分は推定" if brand == "jonathan" else "ライスの分を足した"
            items.append(est_apply(it, e))
            if it["p"] is None: nopfc.append(f'{nm}（{it["pfc_source"]}）')
    print(f"  {len(items)}品、推定PFCを付けられなかったもの（提案には使わない）:", nopfc)
    return items
