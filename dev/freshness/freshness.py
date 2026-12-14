# --- フレッシュネスバーガー（価格・写真は公式のメニュー一覧、栄養は公式PDF「栄養成分表」） ---
# ノートブックの共通セルの get() / re / BeautifulSoup / load_pdfdata() / pdf_norm() を使う
# 一覧 /menu/<hamburger・sidemenu> の a.menulist_list（h4 が名前（<br>を消す）、.price_detail がサイズつき価格、.price_num が価格、img が写真）
# 栄養は dev/pdfdata/freshness.json（PDFは半角カナ → NFKC でそろえる。ポテトは「フライドポテトS/R/L」。サイドの表には食物繊維の列がなく0になっているので None にする）
# セット（/menu/set の画像）：好きなバーガー＋レギュラーセット570円＝サイド（北海道産フライドポテトR・れんこんフライ・コールスローサラダ）＋ドリンクT（コーヒー・紅茶など0kcalを選ぶ想定）
#   → 「セット（ポテトR＋ドリンク）」などの商品（role セット、価格570円、栄養はサイドの分）にする（2026-12-14時点の画像を読んだ）
# 店舗限定・ドッグ・モーニング・フレバル（お酒のおつまみ）・スイーツ・キッズは除く（PDFにないものは自動で落ちる）
from urllib.parse import urljoin
FR = "https://www.freshnessburger.co.jp"
FR_SET = 570
FR_SET_SIDES = [("フライドポテトR", "ポテトR"), ("れんこんフライ", "れんこんフライ"), ("コールスローサラダ", "コールスロー")]


def fr_key(s):
    s = pdf_norm(s)
    s = re.sub(r"^(北海道産|国産)", "", s)
    s = re.sub(r"\([^)]*\)", "", s)
    return s.replace("ポテト", "ポテト").replace("フレンチフライポテト", "フレンチフライ")


def fr_fetch():
    pdf = {}
    for r in load_pdfdata("freshness", rows=True):
        if re.search(r"[A-Za-z]{4}", r["name"]) and not re.search(r"(BLT|BLE|WW)", r["name"]): continue   # 英語の行
        pdf.setdefault(fr_key(r["name"]), r)
    items, seen, miss = [], set(), []
    for cat in ["hamburger", "sidemenu"]:
        soup = BeautifulSoup(get(f"{FR}/menu/{cat}") or "", "html.parser")
        for a in soup.select("a.menulist_list"):
            h4 = a.select_one("h4")
            if not h4: continue
            name = h4.get_text("", strip=True)
            if name in seen or re.search(r"ドッグ|キッズ", name): continue
            seen.add(name)
            img = a.select_one("img")
            sizes = [(re.sub(r"[\d,〜~]", "", d.get_text()).strip(), d.select_one(".price_num")) for d in a.select(".price_detail")]
            if not sizes: sizes = [("", a.select_one(".price_num"))]
            for sz, pn in sizes:
                if not pn: continue
                m = re.search(r"\d+", pn.get_text().replace(",", ""))
                if not m: continue
                r = pdf.get(fr_key(name) + sz) or (pdf.get(fr_key(name)) if not sz else None)
                if not r: miss.append(name + sz); continue
                role = "バーガー" if cat == "hamburger" else ("汁物" if "ポタージュ" in name else "サイド")
                items.append({"id": "fr-" + a.get("href", "").rstrip("/").split("/")[-1] + (f"-{sz}" if sz else ""),
                              "name": name, "displayName": name + (f"（{sz}）" if sz else ""), "size": sz or None,
                              "price": int(m.group()), "kcal": r["kcal"], "p": r.get("p"), "f": r.get("f"), "c": r.get("c"),
                              "salt": r.get("salt"), "fiber": r.get("fiber") or None, "cat": cat, "role": role, "daypart": [],
                              "img": urljoin(FR, img.get("src", "").split("?")[0]) if img else ""})
    for key, label in FR_SET_SIDES:
        r = pdf.get(fr_key(key))
        side = next((i for i in items if fr_key(i["name"]) + (i["size"] or "") == fr_key(key)), None)
        if not r: miss.append("セット:" + key); continue
        items.append({"id": "fr-set-" + label, "name": f"レギュラーセット（{label}＋ドリンク）", "displayName": f"セット（{label}＋ドリンクT）",
                      "price": FR_SET, "kcal": r["kcal"], "p": r.get("p"), "f": r.get("f"), "c": r.get("c"), "salt": r.get("salt"),
                      "fiber": r.get("fiber") or None, "cat": "set", "role": "セット", "daypart": [], "img": side["img"] if side else ""})
    print("  栄養が見つからなかったもの:", miss)
    return items
