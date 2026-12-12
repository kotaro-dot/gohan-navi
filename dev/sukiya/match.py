"""すき家：Webの価格 × PDFの栄養 を結びつける"""
import re, unicodedata

ALIAS = {  # Webの名前 → PDFの名前（正規化後）
    "焼鮭定食": "鮭定食", "塩さば定食": "さば定食", "焼鮭・納豆定食": "鮭・納豆定食",
    "塩さば・納豆定食": "さば納豆定食", "山かけ牛皿定食": "山かけとろろ牛皿定食",
    "オレンジ": "オレンジジュース", "黒烏龍茶": "黒鳥龍茶", "白ぶどうジュース": "ぶどうジュース",
    "とろ~り3種のチーズ": "とろ~り3種チーズ", "マヨネーズ": "すき家特製マヨネーズ", "のり": "味付のり",
    "炙り塩さば": "塩サバ", "焼鮭": "鮭", "山かけ": "山かけ",
    "牛すき鍋(たまご1個)": "牛すき鍋(たまご1個)", "牛・胡麻麻辣湯鍋": "牛・胡麻麻辣湯鍋",
    "サラダ": "サラダ", "オクラサラダ": "オクラサラダ",
}
DROP = re.compile(r"\((ドレッシング除く|わさび付|砂糖・ミルクを除く)\)|単品|\s")


def norm_name(s):
    s = unicodedata.normalize("NFKC", s or "")
    s = re.sub(r"[〜~～]", "~", s)
    s = DROP.sub("", s)
    return s


def norm_size(s):
    s = unicodedata.normalize("NFKC", s or "").strip()
    if s in ("ごはん少なめ",) or s.startswith("ごはんミニ肉") or s.startswith("ごはん並肉") or s.startswith("ごはん大盛肉"):
        return s
    s = re.sub(r"\(.*?\)", "", s)             # 特盛(肉2倍ごはん大盛) → 特盛
    s = re.sub(r"^(ごはん|お肉)", "", s)
    if s == "並": s = "並盛"
    if s in ("1本", "1個"): s = ""
    return s


def build_pdf_index(rows):
    idx = {}
    for r in rows:
        idx.setdefault(norm_name(r["name"]), {})[norm_size(r["size"])] = r
    return idx


def find_pdf(name, idx):
    n = norm_name(name)
    n = ALIAS.get(n, n)
    if n in idx:
        return n
    # 「白髪ねぎ牛すき鍋定食」のようにPDFにない派生はマッチさせない（誤マッチ防止）
    return None


def match_items(web_items, rows):
    """web_items: [(cat, id, name, [(size, price), ...])] → (items, unmatched)"""
    idx = build_pdf_index(rows)
    items, unmatched = [], []
    for cat, wid, name, sizes in web_items:
        key = find_pdf(name, idx)
        if not key or not sizes:
            unmatched.append((cat, name, "名前")); continue
        table = idx[key]
        for size, price in sizes:
            ns = norm_size(size)
            r = table.get(ns)
            if r is None and len(table) == 1 and len(sizes) == 1:
                r = next(iter(table.values()))      # サイズ表記なしの1品同士
            if r is None and ns == "" and len(sizes) == 1 and "並盛" in table:
                r, ns = table["並盛"], "並盛"         # Webはサイズなし・PDFは並盛ほか
            if r is None:
                unmatched.append((cat, f"{name} [{size}]", "サイズ")); continue
            items.append({"id": f"suk-{wid}-{ns or 'x'}", "name": name.replace("　", " ").strip(),
                          "size": ns, "price": int(price), "kcal": r["kcal"], "p": r["p"], "f": r["f"],
                          "c": r["c"], "salt": r["salt"], "cat": cat, "pdf_cat": r["cat"].split("※")[0]})
    return items, unmatched


SET_PARTS = [("追い牛", ["牛小鉢"]), ("シーザーサラダ", ["シーザーサラダ"]), ("オクラサラダ", ["オクラサラダ"]),
             ("サラダ", ["サラダ"]), ("冷やっこ", ["冷やっこ"]), ("たまご", ["たまご"]), ("おしんこ", ["おしんこ"]),
             ("3点", ["3点セット", "-みそ汁"])]


def build_sets(sets_by_cat, rows):
    """セット（みそ汁・とん汁など＋α）の追加料金と栄養を計算"""
    idx = build_pdf_index(rows)
    def nut(n):
        t = idx.get(norm_name(n))
        return next(iter(t.values())) if t and len(t) == 1 else None
    out, skipped = {}, set()
    for cat, groups in sets_by_cat.items():
        lst = []
        for base, entries in groups:
            for title, price in entries:
                rest = title.replace(base, "", 1) if title.startswith(base) else title
                rest = rest.replace("セット", "")
                parts = [base]
                for key, comps in SET_PARTS:
                    if key in rest:
                        parts += comps
                        rest = rest.replace(key, "")
                if rest.strip():            # ミニカレーなど栄養が分からない部品
                    skipped.add(title); continue
                tot = {"kcal": 0, "p": 0, "f": 0, "c": 0, "salt": 0}
                ok = True
                for comp in parts:
                    sign = -1 if comp.startswith("-") else 1
                    r = nut(comp.lstrip("-"))
                    if not r: ok = False; break
                    for k in tot: tot[k] += sign * r[k]
                if not ok:
                    skipped.add(title); continue
                lst.append({"name": title, "add": int(price), **{k: round(v, 1) for k, v in tot.items()}})
        out[cat] = lst
    return out, sorted(skipped)
