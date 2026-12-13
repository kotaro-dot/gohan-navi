# --- くら寿司（価格・カロリー・写真は公式のメニューページ、PFCは材料からの推定） ---
# ノートブックの共通セルの get() / num() / re / BeautifulSoup / load_estimates() / est_get() / est_apply() を使う
# /menu/ の .menu-item（クラス area1＝東日本、area2＝西日本、area3＝九州・沖縄）に名前・価格・カロリー・写真（data-src）
# 価格は「一皿110円〜店舗」のもの（都心の一部店舗は115〜145円〜で、PDFのメニューにしかない）
# セクション：menu02 にぎり / menu03 にぎり一貫 / menu04 ぐんかん・細巻 / menu07 サイドメニュー / menu08 デザート
from urllib.parse import urljoin
KR = "https://www.kurasushi.co.jp"
KR_AREA = "area1"   # 東日本
KR_SECS = {"menu02": "nigiri", "menu03": "ikkan", "menu04": "gunkan", "menu07": "side", "menu08": "dessert"}
KR_DRINK = re.compile(r"なかよしプレート|お子さま|ビール|ドライ|マルエフ|冷酒|無添蔵|ハイボール|ノンアル|コーラ|サイダー|^オレンジ$|^りんご$|緑茶|ウォーター|珈琲|ラテ|シーズニング")


def kr_role(sec, name):
    if sec in ("nigiri", "ikkan", "gunkan"): return "寿司"
    if sec == "dessert": return "デザート"
    if re.search(r"^ランチ", name): return "丼"
    if re.search(r"らーめん|担々麺|うどん", name): return "麺"
    if re.search(r"味噌汁|^くら出汁$", name): return "汁物"
    if re.search(r"ぷりん|プリン", name): return "デザート"
    return "サイド"


def kr_fetch():
    est = load_estimates("kura")
    soup = BeautifulSoup(get(f"{KR}/menu/") or "", "html.parser")
    items, seen, nopfc = [], set(), []
    for sid, sec in KR_SECS.items():
        for it in soup.select(f"#{sid} .menu-item"):
            if KR_AREA not in (it.get("class") or []): continue
            nm = it.select_one(".menu-name")
            name = re.sub(r"\s+", " ", nm.get_text(" ", strip=True)) if nm else ""
            ps = [p.get_text(" ", strip=True) for p in it.select(".menu-summary p")]
            if not name or len(ps) < 2 or KR_DRINK.search(name): continue
            mp, mk = re.search(r"([\d,]+)\s*円", ps[0]), re.search(r"([\d.]+)\s*kcal", ps[1])
            if not mp or not mk: continue
            area = ps[3] if len(ps) > 3 else ""
            if area and not re.search(r"全店舗|東日本|関東", area): continue      # 関西など、関東では出ない商品
            if (name, sec) in seen: continue
            seen.add((name, sec))
            img = it.select_one(".menu-thumbnail img")
            src = (img.get("data-src") or img.get("src") or "") if img else ""
            disp = re.sub(r"【(平日|.*限定).*?】", "", name).strip()
            row = {"id": "kr-" + (it.get("id") or "").replace("menu-", ""), "name": name, "displayName": disp, "size": None,
                   "price": int(mp.group(1).replace(",", "")), "kcal": num(mk.group(1)), "salt": None,
                   "cat": sec, "role": kr_role(sec, name),
                   "daypart": ["昼"] if name.startswith("ランチ") else [],
                   "img": urljoin(KR + "/menu/", src) if src and "noimage" not in src else ""}
            est_apply(row, est_get(est, name))
            if row["p"] is None: nopfc.append(f'{name}（{row["pfc_source"]}）')
            items.append(row)
    print("  推定PFCを付けられなかったもの（提案には使わない）:", nopfc)
    return items
