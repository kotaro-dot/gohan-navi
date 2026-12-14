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
# 写真：公式メニュー www.kfc.co.jp/menu（robots は /api/ などだけ禁止で /menu は可）の画像URL（img.olo.kfc.co.jp、800px）を2026-12-14に読んで控えた
KFC_IMG = {
"オリジナルチキン": "https://img.olo.kfc.co.jp/menu/032115/032115-af978d4b-2a65-418e-87c8-e73e7f2aebd8-800.webp",
"骨なしオリジナルチキン": "https://img.olo.kfc.co.jp/menu/031788/031788-d246c38e-d861-4b85-9fc6-cc39c17e29bd-800.webp",
"生姜香る温辛チキン": "https://img.olo.kfc.co.jp/menu/032815/032815-f86b09bc-83d9-4eb1-990d-0b10b61789ba-800.webp",
"ナゲット 5ピース": "https://img.olo.kfc.co.jp/menu/029155/029155-1c7b0577-254b-4649-b47b-aed693087517-800.webp",
"カーネルクリスピー": "https://img.olo.kfc.co.jp/menu/031249/031249-63ee11bd-4178-4444-af18-41cdc0c7fcab-800.webp",
"オリジナルチキンバーガー": "https://img.olo.kfc.co.jp/menu/031782/031782-27cac908-3552-4fed-b2bb-8b181d54523c-800.webp",
"オリジナルチキンチーズバーガー": "https://img.olo.kfc.co.jp/menu/031784/031784-46ba37e6-63bb-48ea-8077-daf5f439751d-800.webp",
"オリジナルチキンてりやきバーガー": "https://img.olo.kfc.co.jp/menu/031785/031785-59266289-e2ca-4874-b97a-f0c3dba683b7-800.webp",
"オリジナルチキンレッドホットバーガー": "https://img.olo.kfc.co.jp/menu/031783/031783-092d8bdd-facd-4094-9627-c0e5ff2124a3-800.webp",
"プレミアバーガー": "https://img.olo.kfc.co.jp/menu/031786/031786-1fb96d30-1143-49db-8c41-1fce71a1bbf6-800.webp",
"プレミアチーズバーガー": "https://img.olo.kfc.co.jp/menu/031787/031787-10d47e1b-741b-422e-9ee9-ad0a3fc6df36-800.webp",
"マッケンチーズチキンバーガー": "https://img.olo.kfc.co.jp/menu/032781/032781-c77286f5-fe3c-4411-bab6-af8fe8f7b714-800.webp",
"ガリマヨ厚切りベーコンチキンバーガー": "https://img.olo.kfc.co.jp/menu/032776/032776-2629cf9a-4437-4b6f-866e-28822d987800-800.webp",
"和風チキンカツバーガー": "https://img.olo.kfc.co.jp/menu/032592/032592-79b7717f-afe7-48a2-92ed-41dc14256a50-800.webp",
"ペッパーマヨツイスター": "https://img.olo.kfc.co.jp/menu/032594/032594-942e8d99-be47-457f-8d29-b0f0be9ac63a-800.webp",
"てりやきツイスター": "https://img.olo.kfc.co.jp/menu/032593/032593-a0f2eca8-46a1-4a97-a6e4-80c7a073bc2a-800.webp",
"チキンクリームポットパイ": "https://img.olo.kfc.co.jp/menu/032743/032743-d0ecccd7-1719-428b-8382-e0307ccb4614-800.webp",
"ポテト（S）": "https://img.olo.kfc.co.jp/menu/029147/029147-1bf359ca-f307-4d68-81a5-6dc3914520ce-800.webp",
"ポテト（L）": "https://img.olo.kfc.co.jp/menu/032118/032118-4fd1b746-a2de-493e-ad7a-6afac59caea9-800.webp",
"コールスロー（S）": "https://img.olo.kfc.co.jp/menu/029153/029153-09a182e7-a1aa-49e8-b7f5-95510ef3c161-800.webp",
"コールスロー（M）": "https://img.olo.kfc.co.jp/menu/029154/029154-d5102e9d-9563-4b2d-84c1-beef1d88687c-800.webp",
"ビスケット": "https://img.olo.kfc.co.jp/menu/029151/029151-35fd25a9-df6b-4665-881c-b57a30bca1f9-800.webp",
"チョコパイ": "https://img.olo.kfc.co.jp/menu/029152/029152-b90dbeb1-708d-4d68-b69e-99de412b599d-800.webp",
"オリジナルチキンバーガーセット": "https://img.olo.kfc.co.jp/menu/032613/032613-9c9cfe37-08ef-4f73-9657-d40173692cbb-800.webp",
"オリジナルチキンチーズバーガーセット": "https://img.olo.kfc.co.jp/menu/032616/032616-b7fc5208-267d-4552-a758-0315dac200cb-800.webp",
"オリジナルチキンてりやきバーガーセット": "https://img.olo.kfc.co.jp/menu/032617/032617-8377607f-503a-4fbd-9289-68b602d9a203-800.webp",
"オリジナルチキンレッドホットバーガーセット": "https://img.olo.kfc.co.jp/menu/032615/032615-6d8557d8-8071-49c6-82b8-4a15ac0cb2c0-800.webp",
"プレミアバーガーセット": "https://img.olo.kfc.co.jp/menu/032800/032800-4142fbfa-6222-4b18-b04d-28e51d82a74c-800.webp",
"プレミアチーズバーガーセット": "https://img.olo.kfc.co.jp/menu/032801/032801-0c81a7da-2d85-44f1-b21d-5ee442b170b4-800.webp",
"マッケンチーズチキンバーガーセット": "https://img.olo.kfc.co.jp/menu/032783/032783-7e9923c1-9959-4e25-a088-2d8952bd292d-800.webp",
"ガリマヨ厚切りベーコンチキンバーガーセット": "https://img.olo.kfc.co.jp/menu/032782/032782-795dd76a-8b5b-4baa-bc04-d436dbd51a9f-800.webp",
"和風チキンカツバーガーセット": "https://img.olo.kfc.co.jp/menu/032614/032614-c5d27c1e-fef8-4b1f-ab45-855678e36bbc-800.webp",
"ペッパーマヨツイスターセット": "https://img.olo.kfc.co.jp/menu/029007/029007-c1dfaab6-1bdf-40d9-bd7e-c6a03889f351-800.webp",
"てりやきツイスターセット": "https://img.olo.kfc.co.jp/menu/031994/031994-c551b9c3-6c4c-4916-8572-56475552ef5d-800.webp"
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
                      "role": role, "cat": role, "daypart": [], "img": KFC_IMG.get(disp, "")})
    potato = next(i for i in items if i["name"] == "ポテト（S）")
    for b in [i for i in items if i["role"] == "バーガー" and "ポットパイ" not in i["name"]]:
        items.append({**b, "id": b["id"] + "-set", "name": b["name"] + "セット", "displayName": b["name"] + "セット（ポテトS・ドリンクM）",
                      "price": SET_PRICE.get(b["name"], b["price"] + SET_ADD), **{k: round(b[k] + potato[k], 1) for k in ("kcal", "p", "f", "c", "salt")},
                      "role": "バーガーセット", "cat": "set", "parts": [b["name"], "ポテト（S）"], "img": KFC_IMG.get(b["name"] + "セット", b["img"])})
    print("栄養が見つからなかったもの:", miss)
    return items


if __name__ == "__main__":
    items = build(sys.argv[1])
    json.dump({"name": "ケンタッキー", "source": "公式PDF（2026-12-02時点の価格）", "items": items},
              open(os.path.join(os.path.dirname(__file__), "..", "pdfdata", "kfc_items.json"), "w"), ensure_ascii=False, indent=0)
    for i in items: print(i["role"], i["displayName"], i["price"], i["kcal"], i["p"], i["f"], i["c"], i["salt"])
