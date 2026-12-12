# --- サイゼリヤ ---
# 価格・カロリー・食塩：公式（allergy.saizeriya.co.jp のアレルゲン・カロリー塩分一覧のデータ）
# PFC：公式の表示がないため、外部サイトの推定値を使う（カロミー＝AI推定、Nutrola＝管理栄養士監修の推定）
#   ・推定値はエネルギー比（P:F:Cの割合）にして、公式カロリーに合わせて補正する
#   ・2つのサイトに載っている商品は割合を比べ、大きく食い違えば推定値を使わない
import unicodedata

SZ_OFFICIAL = "https://allergy.saizeriya.co.jp/view?lg=ja"
SZ_CALME = "https://calme-jp.com/foods/brand/saizeriya/"
SZ_NUTROLA = "https://nutrola.app/ja/blog/saizeriya-calorie"
SZ_POPULAR = "https://www.saizeriya.co.jp/menu-popular/"
SZ_ASA = "https://www.saizeriya.co.jp/asasaize/"

def sz_norm(s):
    s = unicodedata.normalize("NFKC", s or "")
    s = re.sub(r"^ランチ\)", "", s)
    s = re.sub(r"[（(].*?[)）]", "", s)
    s = re.sub(r"※.*$", "", s)
    return re.sub(r"[\s・]", "", s).replace("ぺ", "ペ")

def sz_ratio(p, f, c):
    e = p * 4 + f * 9 + c * 4
    return (p * 4 / e, f * 9 / e, c * 4 / e) if e > 0 else None

def sz_estimates():
    """外部サイトの推定PFC → {正規化名: {"calme": 割合, "nutrola": 割合}}"""
    est = {}
    h = get(SZ_CALME)
    if h:
        for tr in BeautifulSoup(h, "html.parser").select("table tr"):
            a = tr.select_one("td.cell-name a")
            nums = [num(td.get_text(strip=True)) for td in tr.select("td.cell-num")]
            if a and len(nums) >= 4 and None not in nums[:4]:
                r = sz_ratio(nums[1], nums[2], nums[3])
                if r: est.setdefault(sz_norm(a.get_text()), {})["calme"] = r
    h = get(SZ_NUTROLA)
    if h:
        for tr in BeautifulSoup(h, "html.parser").select("table tr"):
            tds = [td.get_text(" ", strip=True) for td in tr.find_all("td")]
            if len(tds) >= 6:
                v = [num(re.sub(r"[^\d.]", "", x)) for x in tds[2:6]]   # kcal, P, C, F の順
                if None not in v:
                    r = sz_ratio(v[1], v[3], v[2])
                    if r: est.setdefault(sz_norm(tds[0]), {})["nutrola"] = r
    return est

def sz_pick_ratio(e):
    """使う割合と、その確からしさ（2サイト一致／1サイトのみ／食い違いで不使用）"""
    if not e: return None, "なし"
    if "calme" in e and "nutrola" in e:
        diff = max(abs(a - b) for a, b in zip(e["calme"], e["nutrola"]))
        if diff > 0.15: return None, "食い違い"
        return tuple((a + b) / 2 for a, b in zip(e["calme"], e["nutrola"])), "2サイト一致"
    return (e.get("calme") or e.get("nutrola")), "1サイト"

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
    est, imgs = sz_estimates(), sz_images()
    items, stat = [], Counter()
    for x in data:
        cat, name = x.get("category", ""), x.get("name", "")
        price = re.sub(r"[^\d]", "", x.get("includigTaxPrice") or "")
        if cat == "テイクアウト" or not price or SZ_SKIP.search(name): continue
        kcal, salt = num(x.get("calorie")), num(x.get("salt"))
        if kcal is None: continue
        key = sz_norm(name)
        ratio, conf = sz_pick_ratio(est.get(key))
        stat[conf] += 1
        it = {"id": "sz-" + str(x.get("id", ""))[:8], "name": name.replace("ランチ)", "ランチ ").strip(), "price": int(price),
              "kcal": kcal, "salt": salt, "cat": cat, "role": sz_role(name),
              "daypart": ["朝"] if cat == "モーニング" else (["昼"] if cat == "ランチ" else []),
              "img": imgs.get(key, ""), "pfc_source": conf}
        if ratio:   # 公式カロリーに合わせて推定PFCを補正
            it.update({"p": round(kcal * ratio[0] / 4, 1), "f": round(kcal * ratio[1] / 9, 1), "c": round(kcal * ratio[2] / 4, 1), "pfc_est": True})
        else:
            it.update({"p": None, "f": None, "c": None, "pfc_est": True})
        items.append(it)
    return items, stat
