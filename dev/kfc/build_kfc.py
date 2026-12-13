# ケンタッキー：robots.txt で自動取得が禁止されているため、公式PDFを手動でもらって作る（ノートブックでは取得しない）
#   栄養：公式「栄養成分表」PDF（www.kfc.co.jp/api/assets/food-info-nutrition）→ dev/pdfdata/parse_pdfs.py の読み方
#   価格：公式のメニューPDF（www.kfc.co.jp/api/assets/menu-pdf-ja、画像のPDF）を目で読んで KFC_PRICES に書いた（2026-12-02時点）
# 使い方：python3 dev/kfc/build_kfc.py <栄養PDF>  → dev/pdfdata/kfc_items.json（food_data.json に入れる）
import sys, re, json, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "pdfdata"))
from parse_pdfs import lines_of, split_row, norm

# 名前（栄養PDFの表記）: (価格, 役割, 表示名)
KFC_PRICES = {
    "オリジナルチキン": (330, "チキン", "オリジナルチキン"),
    "骨なしオリジナルチキン": (350, "チキン", "骨なしオリジナルチキン"),
    "生姜香る温辛チキン": (350, "チキン", "生姜香る温辛チキン"),
    "ナゲット5ピース": (480, "サイド", "ナゲット 5ピース"),
    "カーネルクリスピー": (290, "サイド", "カーネルクリスピー"),
    "オリジナルチキンバーガー": (490, "バーガー", "オリジナルチキンバーガー"),
    "オリジナルチキンチーズバーガー": (540, "バーガー", "オリジナルチキンチーズバーガー"),
    "オリジナルチキンてりやきバーガー": (540, "バーガー", "オリジナルチキンてりやきバーガー"),
    "オリジナルチキンレッドホットバーガー": (540, "バーガー", "オリジナルチキンレッドホットバーガー"),
    "プレミアバーガー": (750, "バーガー", "プレミアバーガー"),
    "プレミアチーズバーガー": (790, "バーガー", "プレミアチーズバーガー"),
    "背徳バーガーズマッケンチーズチキンバーガー": (650, "バーガー", "マッケンチーズチキンバーガー"),
    "背徳バーガーズガリマヨ厚切りベーコンチキンバーガー": (620, "バーガー", "ガリマヨ厚切りベーコンチキンバーガー"),
    "和風チキンカツバーガー": (490, "バーガー", "和風チキンカツバーガー"),
    "ペッパーマヨツイスター": (390, "バーガー", "ペッパーマヨツイスター"),
    "てりやきツイスター": (390, "バーガー", "てりやきツイスター"),
    "チキンクリームポットパイ": (490, "バーガー", "チキンクリームポットパイ"),
    "フライドポテトＳ": (290, "サイド", "ポテト（S）"),
    "フライドポテトＬ": (490, "サイド", "ポテト（L）"),
    "コールスローＳ": (290, "サイド", "コールスロー（S）"),
    "コールスローＭ": (390, "サイド", "コールスロー（M）"),
    "ビスケット": (290, "サイド", "ビスケット"),
    "チョコパイ": (290, "デザート", "チョコパイ"),
}
SET_ADD = 400      # バーガー・ツイスターのセット＝単品＋400円で ポテトS＋ドリンクM（ウーロン茶なら0kcal）
SET_PRICE = {"マッケンチーズチキンバーガー": 1060, "ガリマヨ厚切りベーコンチキンバーガー": 1030}   # 背徳バーガーズは＋410円


def build(pdf):
    rows = {}
    for pi, top, words in lines_of(pdf):
        r = split_row(words, 8)                       # 重量・エネルギー・たんぱく質・脂質・炭水化物・灰分・ナトリウム・カリウム
        if not r: continue
        left, nums, x = r
        name = norm("".join(t for _, t in left))
        if not name or re.fullmatch(r"[\x20-\x7e]+", name) or name in rows: continue
        rows[name] = {"kcal": nums[1], "p": nums[2], "f": nums[3], "c": nums[4], "salt": round(nums[6] * 2.54 / 1000, 1)}
    items, miss = [], []
    for nm, (price, role, disp) in KFC_PRICES.items():
        v = rows.get(norm(nm))
        if not v: miss.append(nm); continue
        items.append({"id": "kfc-" + norm(nm), "name": disp, "displayName": disp, "size": None, "price": price, **v, "fiber": None,
                      "role": role, "cat": role, "daypart": [], "img": ""})
    potato = next(i for i in items if i["name"] == "ポテト（S）")
    for b in [i for i in items if i["role"] == "バーガー" and "ポットパイ" not in i["name"]]:
        items.append({**b, "id": b["id"] + "-set", "name": b["name"] + "セット", "displayName": b["name"] + "セット（ポテトS・ドリンクM）",
                      "price": SET_PRICE.get(b["name"], b["price"] + SET_ADD), **{k: round(b[k] + potato[k], 1) for k in ("kcal", "p", "f", "c", "salt")},
                      "role": "バーガーセット", "cat": "set", "parts": [b["name"], "ポテト（S）"]})
    print("栄養が見つからなかったもの:", miss)
    return items


if __name__ == "__main__":
    items = build(sys.argv[1])
    json.dump({"name": "ケンタッキー", "source": "公式PDF（2026-12-02時点の価格）", "items": items},
              open(os.path.join(os.path.dirname(__file__), "..", "pdfdata", "kfc_items.json"), "w"), ensure_ascii=False, indent=0)
    for i in items: print(i["role"], i["displayName"], i["price"], i["kcal"], i["p"], i["f"], i["c"], i["salt"])
