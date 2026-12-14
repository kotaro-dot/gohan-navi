# --- カフェ・ベローチェ（価格・写真は公式メニュー、栄養は公式PDF「カロリー・アレルゲン情報 フード」） ---
# ノートブックの共通セルの get() / num() / re / BeautifulSoup / load_pdfdata() / pdf_norm() を使う
# メニュー c-united.co.jp/veloce/products/<morning・sandwich・hotfood・rice・pasta・sweets・others>/ の .p-products-item
#   （h4.p-products-item__head-title の英語の span を除いた文字が名前、.p-products-item__middle-price の表に価格、写真は img）
#   モーニングは「単品」の価格（ドリンクなし）を使う。フードセット（Set）はドリンク込みの価格なので使わない。焼き菓子・グッズ（others）も除く
# 栄養は dev/pdfdata/veloce.json（parse_pdfs.py veloce、PDFはアップロードしてもらう。エネルギー・たんぱく質・脂質・炭水化物・食塩）
# robots.txt はない（404）
VL = "https://c-united.co.jp/veloce/products/"
VL_CATS = ["morning", "sandwich", "hotfood", "rice", "pasta", "sweets", "others"]   # others は焼き菓子（ドリップバッグ・お酒は栄養がないので落ちる）
VL_ALIAS = {}


def vl_key(s):
    s = pdf_norm(s)
    s = s.replace("醬", "醤")
    return re.sub(r"[～~〜\-－‐ー（）()「」『』・&＆!！]", "", s)


def vl_fetch():
    pdf = {}
    for r in load_pdfdata("veloce", rows=True): pdf.setdefault(vl_key(r["name"]), r)
    items, miss = [], []
    for cat in VL_CATS:
        soup = BeautifulSoup(get(VL + cat + "/") or "", "html.parser")
        boxes = soup.select(".p-products-item")
        print(f"  {cat}: {len(boxes)}品")
        for b in boxes:
            h4 = b.select_one("h4")
            if not h4: continue
            for sp in h4.select(".hp-text-small"): sp.decompose()
            img = b.select_one(".p-products-item__middle-picture img")
            name = re.sub(r"\s+", " ", h4.get_text(" ", strip=True)) or (img.get("alt", "") if img else "")
            if not name: continue
            price = None
            for tr in b.select(".p-products-item__middle-price tr"):
                th, td = tr.find("th"), tr.find("td")
                if not td: continue
                m = re.search(r"([\d,]+)", td.get_text("", strip=True))
                if not m: continue
                if cat == "morning" and th and "単品" not in th.get_text(): continue
                price = int(m.group(1).replace(",", "")); break
            if cat == "morning" and price is None:          # 表の作りが「セット 単品 / ¥550～¥650 ¥350」のとき
                nums = re.findall(r"¥\s*([\d,]+)", b.select_one(".p-products-item__middle-price").get_text(" ", strip=True))
                if nums: price = int(nums[-1].replace(",", ""))
            if price is None: continue
            note = b.select_one(".p-products-item__bottom-annotation")
            note = note.get_text(" ", strip=True) if note else ""
            if re.search(r"店舗限定|一部店舗のみ", note): continue
            k = vl_key(VL_ALIAS.get(name, name))
            r = pdf.get(k) or next((v for kk, v in pdf.items() if kk.startswith(k) or k.startswith(kk) and len(kk) >= 4), None)
            if not r:      # PDFの誤字（スクランブエッグ）など：頭の10文字が同じものが1つだけならそれ
                c2 = [v for kk, v in pdf.items() if kk[:10] == k[:10]]
                r = c2[0] if len(c2) == 1 else None
            if not r: miss.append(name); continue
            items.append({"id": f"vl-{cat}-{len(items)}", "name": name, "displayName": name, "price": price,
                          "kcal": r["kcal"], "p": r.get("p"), "f": r.get("f"), "c": r.get("c"), "salt": r.get("salt"), "fiber": None,
                          "cat": cat, "role": "デザート" if cat in ("sweets", "others") else "メイン",
                          "daypart": ["朝"] if cat == "morning" else [], "after11": "AM11:00から" in note,
                          "img": img["src"] if img and img.get("src") else ""})
    print("  栄養が見つからなかったもの:", miss)
    return items
