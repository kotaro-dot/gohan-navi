# 大阪王将：価格は店舗ごと（公式サイトの「店舗別メニュー」はJavaScriptで表示され、ノートブックでは読めない）ので、
#   調布店のイートインメニュー（2026-12-14時点、公式サイトの表示を読んだもの）を控えとして使う。
#   栄養：公式「アレルギー物質一覧」PDF（カロリー・食塩のみ）→ dev/pdfdata/ohsho.json。PFCは材料からの推定（dev/estimate の OHSHO）
# 使い方：python3 dev/ohsho/build_ohsho.py → dev/pdfdata/ohsho_items.json（food_data.json の ohsho に入れる）
import sys, os, json
D = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(D, "..", "estimate"))
from foods import load_table
from estimate import parse, nutrition
from est_apply import est_apply
import recipes

IMG = "https://admin.shop-cashless.com/api/images/"
# 店のメニューの名前: (価格, PDFの名前, 役割, 写真)
MENU = {
    "元祖焼餃子": (330, "元祖焼餃子6個", "餃子", "/525141809_66fb3df209990.jpg"),
    "３ヶ餃子": (230, "元祖焼餃子3個", "餃子", "/865151948_66fb3dfe80c3e.jpg"),
    "ニンニク肉肉肉餃子": (430, "にんにく肉肉肉餃子", "餃子", "/1363437048_66fb3e37a2d3b.jpg"),
    "うまっ塩餃子": (310, "うまっ塩餃子", "餃子", "product/1521027456_67ac7849af981.jpg"),
    "揚げ餃子": (450, "揚げ餃子5個", "餃子", "/940459120_66fb3e1024147.jpg"),
    "大粒水餃子３個": (300, "ぷるもち大粒水餃子3個", "餃子", "/937538970_66fb3e424d20d.jpg"),
    "大粒水餃子５個": (450, "ぷるもち大粒水餃子5個", "餃子", "/2049109945_66fb3e4cac3e0.jpg"),
    "五目炒飯": (760, "五目炒飯", "メイン", "/3401081_66fb3d4966638.jpg"),
    "天津炒飯": (940, "ふわとろ天津炒飯", "メイン", "/1666428731_66fb3d78cd208.jpg"),
    "焼豚炒飯": (940, "（東）焼豚炒飯", "メイン", "https://osaka-ohsho.eat-and-app.jp/image/product/MBRcMQ8ZBk3rd40WkxHPL7uY.jpg"),
    "オムライス": (890, "オムライス", "メイン", "/193476787_66fb3d854bb0a.jpg"),
    "ふわとろ天津飯": (740, "ふわとろ天津飯", "メイン", "/1203938427_66fb3d9828ef3.jpg"),
    "中華丼": (890, "中華丼", "メイン", "https://osaka-ohsho.eat-and-app.jp/image/product/7INBldzM2nRhi6g32QsgwRCv.jpg"),
    "麻婆飯": (940, "麻婆飯", "メイン", "product/423149889_680991bcd33df.jpg"),
    "マーボー天津飯": (1150, "ふわとろ麻婆天津飯", "メイン", "product/222978421_6997ec7109f87.jpg"),
    "ごはん": (250, "白ご飯", "ごはん", "/1331382549_66fb3dc505227.jpg"),
    "ごはん（小）": (200, "白ご飯（ジャスト）", "ごはん", "/959036069_66fb3dd0d4466.jpg"),
    "ごはんセット": (350, "ご飯セット", "ごはん", "product/670634902_67d14fa46b620.jpg"),
    "担々麺": (890, "担担麺", "メイン", "https://osaka-ohsho.eat-and-app.jp/image/product/GuCmG3tepJ9JjMaY71dZJeh2.jpg"),
    "鶏白湯ラーメン": (890, "鶏白湯ラーメン", "メイン", "https://osaka-ohsho.eat-and-app.jp/image/product/iC548mG6ql9oJBOFSk4dGaN2.jpg"),
    "あんかけラーメン": (990, "五目あんかけラーメン", "メイン", "https://osaka-ohsho.eat-and-app.jp/image/product/0tMkpIZbEXtqghb4W96xi8kg.jpg"),
    "もやしそば": (890, "もやしそば", "メイン", "product/652451741_6a4d74660d5ed.jpg"),
    "あんかけ焼きそば": (990, "広東あんかけ焼きそば", "メイン", "https://osaka-ohsho.eat-and-app.jp/image/product/6f5NcP924sibICqSuvyL2qhi.jpg"),
    "炒め焼きそば": (890, "もちもち太麺の炒め焼きそば", "メイン", "https://osaka-ohsho.eat-and-app.jp/image/product/Si9Ma8ZI9cwEOCvFQdHc70EO.jpg"),
    "禁断のWポークまぜそば": (1230, "禁断のWポークまぜそば", "メイン", "/1454173278_6ad09034dd0d4.jpg"),
    "レバニラ炒め": (890, "レバニラ炒め", "おかず", "https://osaka-ohsho.eat-and-app.jp/image/product/JJfT4c8qfwSCZx0RiJNxoO8c.jpg"),
    "ホイコーロー": (890, "ごちそうキャベツの回鍋肉", "おかず", "https://osaka-ohsho.eat-and-app.jp/image/product/Mbc2YGvRGv7lDjadKrIM13Cs.jpg"),
    "海老のチリソース": (990, "海老のチリソース", "おかず", "https://osaka-ohsho.eat-and-app.jp/image/product/uYS5ibmRc5vjO1ERj9f8HMmz.jpg"),
    "肉と野菜炒め": (890, "肉と野菜炒め", "おかず", "https://osaka-ohsho.eat-and-app.jp/image/product/jLPedAcupPLOBJjIOBgheFHQ.jpg"),
    "ムーシーロー": (890, "ムーシーロ", "おかず", "https://osaka-ohsho.eat-and-app.jp/image/product/yvnn3Npw2yajL8HOLKvODdxZ.jpg"),
    "海老のマヨネーズ": (990, "海老マヨネーズ", "おかず", "https://osaka-ohsho.eat-and-app.jp/image/product/IU1Z0MSuHgp3MJDrrfSSUwtX.jpg"),
    "酢豚": (890, "酢豚", "おかず", "https://osaka-ohsho.eat-and-app.jp/image/product/U63jSN0g9obwMpo0NgFSURgb.jpg"),
    "麻婆豆腐": (890, "紅油麻婆豆腐", "おかず", "product/850639164_680991ca780e8.jpg"),
    "青菜ガーリック炒め": (890, "青菜ガーリック炒め", "おかず", "https://osaka-ohsho.eat-and-app.jp/image/product/hPWTapdqxyU3Gc3T8ULrLvFO.jpg"),
    "【ちょうど】レバニラ炒め": (640, "レバニラ炒め（ジャスト）", "おかず", "/1335236335_66fb9f049ca46.jpg"),
    "【ちょうど】ホイコーロー": (640, "ごちそうキャベツの回鍋肉（ジャスト）", "おかず", "/13023906_66fb9f10c868f.jpg"),
    "【ちょうど】エビチリ": (690, "海老のチリソース（ジャスト）", "おかず", "/1779197675_66fb9f1ab91cd.jpg"),
    "【ちょうど】肉野菜炒め": (640, "肉と野菜炒め（ジャスト）", "おかず", "/376960544_66fb9f343ed9b.jpg"),
    "【ちょうど】ムーシーロー": (640, "ムーシーロ（ジャスト）", "おかず", "/1772573396_66fb9f411cca2.jpg"),
    "【ちょうど】エビマヨ": (690, "海老マヨネーズ（ジャスト）", "おかず", "/252285236_66fb9f4c0102b.jpg"),
    "鶏の唐揚げ": (790, "桜島とりの唐揚げ5個", "おかず", "product/1785510069_6a4d77c5d9935.jpg"),
    "ユーリンチー": (890, "油淋鶏4個", "おかず", "https://osaka-ohsho.eat-and-app.jp/image/product/Xk7vHr9KrFyJHWto1g9Za2kF.jpg"),
    "チキン南蛮": (890, "チキン南蛮4個", "おかず", "https://osaka-ohsho.eat-and-app.jp/image/product/nr3IIW74OAECX3g5bjUIZzzq.jpg"),
    "小エビの天ぷら": (890, "小海老の天ぷら", "おかず", "https://osaka-ohsho.eat-and-app.jp/image/product/Tv6rXLmE7P5TxVz7GSoROAjf.jpg"),
    "フライドポテト": (590, "フライドポテト", "サイド", "https://osaka-ohsho.eat-and-app.jp/image/product/4dH47WssZXRGnTCmUP5zznxq.jpg"),
    "春巻き": (500, "春巻き（2本）", "サイド", "https://osaka-ohsho.eat-and-app.jp/image/product/pTnHPtRzz8xdNijH2OPqsg6j.jpg"),
    "バンバンジー": (690, "バンバンジー", "サイド", "https://osaka-ohsho.eat-and-app.jp/image/product/Cl6roHGjXEOAQEzlQpUTmSKs.jpg"),
    "ごま団子": (400, "ゴマ団子2個", "デザート", "https://osaka-ohsho.eat-and-app.jp/image/product/KEY6of0DhneAFEc2dKlROnfL.jpg"),
    "杏仁豆腐": (400, "杏仁豆腐", "デザート", "https://osaka-ohsho.eat-and-app.jp/image/product/tGaulXomeducj3CsGfQ3AZhy.jpg"),
}


def build():
    T = load_table(os.path.join(D, "..", "estimate", "seibun.json"))
    pdf = {}
    for r in json.load(open(os.path.join(D, "..", "pdfdata", "ohsho.json"), encoding="utf-8"))["rows"]: pdf.setdefault(r["name"], r)
    items, miss = [], []
    for name, (price, pname, role, img) in MENU.items():
        r = pdf.get(pname)
        if not r: miss.append(name); continue
        t, m = nutrition(parse(recipes.OHSHO, pname), T)
        if m: raise SystemExit(f"{pname}: 成分表にない材料 {m}")
        it = {"id": "oh-" + str(len(items)), "name": name.replace("【ちょうど】", "") + ("（ちょうど）" if "ちょうど" in name else ""),
              "price": price, "kcal": r["kcal"], "salt": r["salt"], "role": role, "cat": role, "daypart": [],
              "rice": role == "ごはん" or any(k in pname for k in ("飯", "丼", "オムライス")),
              "img": img if img.startswith("http") else IMG + img}
        it["displayName"] = it["name"]
        est_apply(it, {k: v for k, v in t.items()})
        items.append(it)
    print("PDFにないもの:", miss)
    return items


if __name__ == "__main__":
    items = build()
    json.dump(items, open(os.path.join(D, "..", "pdfdata", "ohsho_items.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0)
    print(len(items), "件", [(i["name"], i["kcal"], i["p"], i["f"], i["c"]) for i in items[:3]])
