# --- サイゼリヤ ---
# 価格・カロリー・食塩：公式（allergy.saizeriya.co.jp のアレルゲン・カロリー塩分一覧のデータ）
# PFC：公式の表示がないため、材料と量の見積もり（dev/estimate/recipes.py）と日本食品標準成分表から計算した推定値を使う
#   （公開中の pfc_estimates.json を共通セルの load_estimates() で読み、est_apply() で公式カロリーに合わせる）
import unicodedata

SZ_OFFICIAL = "https://allergy.saizeriya.co.jp/view?lg=ja"
SZ_POPULAR = "https://www.saizeriya.co.jp/menu-popular/"
SZ_ASA = "https://www.saizeriya.co.jp/asasaize/"

def sz_norm(s):
    s = unicodedata.normalize("NFKC", s or "")
    s = re.sub(r"^ランチ\)", "", s)
    s = re.sub(r"[（(].*?[)）]", "", s)
    s = re.sub(r"※.*$", "", s)
    return re.sub(r"[\s・]", "", s).replace("ぺ", "ペ")

def sz_images():
    """公式サイトの1品ずつの写真 → {正規化名: URL}
    人気メニュー（/menu-popular/<コード>/ の og:image）と、朝サイゼのページ（/asasaize/：写真のすぐ後に商品コードと名前）"""
    imgs = {}
    h = get(SZ_POPULAR)
    if h:
        links = {}
        for a in BeautifulSoup(h, "html.parser").select('a[href*="/menu-popular/"]'):
            if re.search(r"/menu-popular/\d{4}", a["href"]) and a.get_text(strip=True):
                links[a["href"]] = a.get_text(strip=True)
        for href, name in links.items():
            ph = get(href)
            m = re.search(r'<meta property="og:image" content="([^"]+)"', ph or "")
            if m: imgs[sz_norm(name)] = m.group(1)
    h = get(SZ_ASA)
    if h:
        last = None
        for el in BeautifulSoup(h, "html.parser").find_all(["img", "h2"]):
            if el.name == "img":
                src = el.get("src") or el.get("data-src") or ""
                if re.search(r"/asasaize_block\d[_-]\d\.webp", src): last = src
            elif last and not re.fullmatch(r"\d{4}", el.get_text(strip=True)) and el.find_previous("h2") and re.fullmatch(r"\d{4}", el.find_previous("h2").get_text(strip=True)):
                name = re.sub(r"[（(].*?[)）]", "", el.get_text(strip=True))
                key = sz_norm(name)
                if key == "フォッカチオ": key = "フォッカチオモーニング"   # グランドのフォッカチオと区別
                imgs.setdefault(key, last); last = None
    return imgs

SZ_SKIP = re.compile(r"トッピング|スパイス|ドレッシング|食卓塩|ペッパー|オイル※|ホットソース|ドリンクバー|ドライゼロ")

def sz_role(name):
    n = name
    if re.search(r"ティラミス|プリン|ジェラート|ケーキ|アイス|タルト|プロフィットロール|ゼリー", n): return "デザート"
    if re.search(r"スープ|ズッパ|ミネストローネ", n): return "汁物"
    if re.search(r"サラダ|ラぺ|ラペ|カプレーゼ|カクテル|蒸し鶏|生ハム|ほうれん草|ポップコーンシュリンプ$|ポテト|チョリソー|辛味チキン|アロスティチーニ|エスカルゴ|ムール貝|オリーブオイル焼き", n): return "副菜"
    if re.search(r"フォッカチオ|ライス|パニーニ", n) and "モーニング" not in n: return "主食"
    return "メイン"

def sz_fetch():
    data = json.loads(get(SZ_OFFICIAL) or "{}").get("body", [])
    est, imgs = load_estimates("saizeriya"), sz_images()
    items, stat = [], Counter()
    for x in data:
        cat, name = x.get("category", ""), x.get("name", "")
        price = re.sub(r"[^\d]", "", x.get("includigTaxPrice") or "")
        if cat == "テイクアウト" or not price or SZ_SKIP.search(name): continue
        kcal, salt = num(x.get("calorie")), num(x.get("salt"))
        if kcal is None: continue
        key = sz_norm(name)
        it = {"id": "sz-" + str(x.get("id", ""))[:8], "name": name.replace("ランチ)", "ランチ ").strip(), "price": int(price),
              "kcal": kcal, "salt": salt, "cat": cat, "role": sz_role(name),
              "daypart": ["朝"] if cat == "モーニング" else (["昼"] if cat == "ランチ" else []),
              "img": imgs.get(key, "")}
        est_apply(it, est_get(est, it["name"]))      # 推定PFC（材料から計算）を公式カロリーに合わせて付ける
        stat[it["pfc_source"]] += 1
        items.append(it)
    return items, stat
