# ラーメン山岡家：カロリーは公式PDF「基本商品アレルゲン一覧」（アップロードしてもらったもの、普通盛・スープまで全部の値）
#   → dev/pdfdata/yamaoka_pdf.txt（pypdf で読んだ文字）。PFCは推定（recipes.py の YAMAOKA、スープの脂の量を逆算）
#   価格・写真は公式メニュー（www.yamaokaya.com/menus/yamaokaya/<regular・set・std・limited>/、robots は許可）を
#   2026-12-14に読んだ控え（下の MENU）。地域限定・お子様・お酒・持ち帰り商品は入れていない
# 使い方：python3 dev/yamaoka/build_yamaoka.py → dev/pdfdata/yamaoka_items.json（food_data.json の yamaoka に直接入れる）
import sys, os, json, re
D = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(D, "..", "estimate"))
from foods import load_table
from estimate import solve
import recipes

U = "https://www.yamaokaya.com/ykwp/wp-content/uploads/"
# 表示名: (PDFの名前, 価格, 役割, 写真, 個数)
R = "2020/04/"
MENU = {
    "醤油ラーメン": ("醤油ラーメン", 690, "メイン", R + "01-700x468.jpg"),
    "醤油つけ麺": ("醤油つけ麺", 840, "メイン", R + "06-700x518.jpg"),
    "醤油ネギラーメン": ("醤油ネギラーメン", 840, "メイン", R + "02-700x457.jpg"),
    "醤油ピリ辛ネギラーメン": ("醤油ピリ辛ネギラーメン", 840, "メイン", R + "05-700x462.jpg"),
    "醤油チャーシュー麺": ("醤油チャーシュー麺", 980, "メイン", R + "03-700x467.jpg"),
    "醤油ネギチャーシュー麺": ("醤油ネギチャーシュー麺", 1130, "メイン", R + "04-700x456.jpg"),
    "味噌ラーメン": ("味噌ラーメン", 690, "メイン", R + "07-700x435.jpg"),
    "味噌つけ麺": ("味噌つけ麺", 840, "メイン", R + "12-700x518.jpg"),
    "味噌ネギラーメン": ("味噌ネギラーメン", 840, "メイン", R + "08-700x452.jpg"),
    "味噌ピリ辛ネギラーメン": ("味噌ピリ辛ネギラーメン", 840, "メイン", R + "11-700x443.jpg"),
    "味噌チャーシュー麺": ("味噌チャーシュー麺", 980, "メイン", R + "09-700x439.jpg"),
    "味噌ネギチャーシュー麺": ("味噌ネギチャーシュー麺", 1130, "メイン", R + "10-700x457.jpg"),
    "塩ラーメン": ("塩ラーメン", 690, "メイン", R + "13-700x451.jpg"),
    "塩ピリ辛ネギラーメン": ("塩ピリ辛ネギラーメン", 840, "メイン", R + "17-700x473.jpg"),
    "塩チャーシュー麺": ("塩チャーシュー麺", 980, "メイン", R + "15-700x455.jpg"),
    "塩ネギチャーシュー麺": ("塩ネギチャーシュー麺", 1130, "メイン", R + "16-700x451.jpg"),
    "特製味噌ラーメン": ("特製味噌ラーメン", 840, "メイン", R + "18-700x425.jpg"),
    "特製味噌ネギラーメン": ("特製味噌ネギラーメン", 990, "メイン", R + "19-700x439.jpg"),
    "特製味噌チャーシュー麺": ("特製味噌チャーシュー麺", 1130, "メイン", R + "20-700x459.jpg"),
    "特製味噌ネギチャーシュー麺": ("特製味噌ネギチャーシュー麺", 1280, "メイン", R + "21-700x448.jpg"),
    "辛味噌ラーメン": ("辛味噌ラーメン", 840, "メイン", R + "22-700x435.jpg"),
    "辛味噌つけ麺": ("辛味噌つけ麺", 990, "メイン", R + "26-700x518.jpg"),
    "辛味噌ネギラーメン": ("辛味噌ネギラーメン", 990, "メイン", R + "23-700x468.jpg"),
    "辛味噌チャーシュー麺": ("辛味噌チャーシュー麺", 1130, "メイン", R + "24-700x465.jpg"),
    "辛味噌ネギチャーシュー麺": ("辛味噌ネギチャーシュー麺", 1280, "メイン", R + "25-700x451.jpg"),
    "プレミアム醤油とんこつラーメン": ("プレミアム醤油とんこつ", 960, "メイン", "2026/11/8ac692e9ba665087efce3163523f7dd3-700x556.png"),
    "プレミアム塩とんこつ": ("プレミアム塩とんこつ", 960, "メイン", R + "2aec13e6fe8876305d6cdf3fc80ce8d0-700x568.jpg"),
    "ウルトラ激辛ラーメン": ("ウルトラ激辛ラーメン", 990, "メイン", R + "3a7c4320d7026cb47fa677693982ace4-700x536.jpg"),
    "朝ラーメン": ("朝ラーメン", 570, "メイン", R + "30-700x494.jpg"),
    "コロチャーシュー丼": ("コロチャーシュー丼", 370, "ごはん", "2020/09/72527ca059775dd0906cfe9ad2f82b55-700x575.jpg"),
    "チャーシュー丼": ("ミニチャーシュー丼", 370, "ごはん", "2020/09/a218b6642486c4d1c184d13a7a5306bf-700x587.jpg"),
    "ネギマヨチャーシュー丼": ("ネギマヨチャーシュー丼", 370, "ごはん", "2020/09/a71b71cb637b04babff98a1bd4830b26-700x579.jpg"),
    "特製ギョーザ（6個）": ("特製ギョーザ", 370, "餃子", R + "s-07-700x456.jpg"),
    "チャーハン": ("チャーハン", 370, "ごはん", R + "s-06-700x490.jpg"),
    "玉子かけご飯": ("玉子かけご飯", 350, "ごはん", R + "s-03-700x546.jpg"),
    "ライス": ("ライス", 220, "白ごはん", R + "s-02-700x531.jpg"),
    "半ライス": ("半ライス", 170, "白ごはん", R + "s-01-700x535.jpg"),
    "チャーシュー増し（5枚）": ("チャーシュー1枚", 370, "トッピング", R + "t-17-700x599.jpg", 5),
    "コロチャーシュー増し（6個）": ("コロチャーシュー1個", 150, "トッピング", "2020/09/0dae72612a26c14ba7c567ae7ba4145f-700x648.jpg", 6),
    "味付玉子": ("味付玉子", 150, "トッピング", "2024/04/f830119ba17aaf6e1cb4177499a03fb4-700x627.jpg"),
    "白髪ネギ増し（味付）": ("味付け白髪ネギ", 160, "トッピング", R + "t-13-700x613.jpg"),
    "黒ばら海苔": ("黒ばら海苔", 150, "トッピング", R + "t-12-700x621.jpg"),
    "コーン": ("コーン", 80, "トッピング", R + "t-02-700x619.jpg"),
    "バター": ("バター", 80, "トッピング", R + "t-03-700x627.jpg"),
}


def pdf_kcal():
    K = {}
    for l in open(os.path.join(D, "..", "pdfdata", "yamaoka_pdf.txt"), encoding="utf-8").read().splitlines():
        m = re.match(r"^(\S+)\s+([\d,]+)(?:\s|$)", l.strip())
        if m: K.setdefault(m.group(1), float(m.group(2).replace(",", "")))
    return K


def build():
    T = load_table(os.path.join(D, "..", "estimate", "seibun.json"))
    K = pdf_kcal()
    items = []
    for name, v in MENU.items():
        pn, price, role, img = v[:4]
        n = v[4] if len(v) > 4 else 1
        k = K[pn]
        t, sc, miss = solve(recipes.YAMAOKA, pn, k, T)
        if miss: raise SystemExit(f"{pn}: {miss}")
        it = {"id": f"ym-{len(items)}", "name": name, "displayName": name, "price": price, "kcal": round(k * n), "salt": None,
              "role": role, "cat": role, "daypart": ["朝"] if name == "朝ラーメン" else [], "img": U + img,
              "rice": role in ("ごはん", "白ごはん")}
        if t is None: it.update(p=None, f=None, c=None, pfc_source="推定と公式カロリーが合わない")
        else: it.update(p=round(t["p"] * n, 1), f=round(t["f"] * n, 1), c=round(t["c"] * n, 1), fiber=round(t["fiber"] * n, 1), pfc_source="材料から推定", pfc_est=True)
        items.append(it)
    return items


if __name__ == "__main__":
    items = build()
    json.dump(items, open(os.path.join(D, "..", "pdfdata", "yamaoka_items.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    print(len(items), "件", [i["name"] for i in items if i["p"] is None], "は推定なし")
