# 新しい food_data.json の確認：店舗ごとの件数・写真あり・食物繊維あり・役割
import json, sys
from collections import Counter
d = json.load(open(sys.argv[1] if len(sys.argv) > 1 else "food_data.json"))
print("更新:", d.get("updated"))
for k, c in d["chains"].items():
    it = c["items"]
    img = sum(1 for i in it if i.get("img"))
    fib = sum(1 for i in it if i.get("fiber") is not None)
    print(f"{k:11s} {len(it):4d}品  写真 {img}/{len(it)}  食物繊維 {fib}/{len(it)}  {dict(Counter(i.get('role') for i in it))}  {c.get('updated','')}")
    noimg = [i.get("name") for i in it if not i.get("img")]
    if noimg and k in ("hottomotto", "nakau", "yoshinoya", "coco"): print("   写真なし:", sorted(set(noimg))[:30])
