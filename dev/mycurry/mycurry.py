# --- マイカリー食堂（松屋フーズ。松屋と同じサイトの作り：一覧の .item_inner → 商品ページ） ---
# ノートブックの共通セルの get() / num() / re / BeautifulSoup を使う
# 商品ページ：h1.ttl に名前、ul.ul-text li に少なめ・並盛・大盛・特盛の価格、.nourishment li に栄養（並盛だけ。ほかのサイズはPDFの増減分なので使わない）
# 専門店メニュー（/mycurry/menu/top_senmon.html）のカテゴリ。ドリンク・お子さまは除く。期間限定（lunch など）は今は入れていない
from urllib.parse import urljoin

MC = "https://www.matsuyafoods.co.jp"
MC_CATS = ["senmon_mycurry", "cat2988", "cat2588", "cat1762", "cat1585", "cat3821", "senmon_topping", "senmon_side"]
MC_NUT_RE = re.compile(r"カロリー／([\d.]+)\s*kcal.*?たんぱく質／([\d.]+)\s*g.*?脂質／([\d.]+)\s*g"
                       r".*?炭水化物／([\d.]+)\s*g.*?食塩相当量／([\d.]+)\s*g", re.S)


def mc_list(cat):
    url = f"{MC}/mycurry/menu/{cat}/index.html"
    soup = BeautifulSoup(get(url) or "", "html.parser")
    links = [re.sub(r"/[^/]+/\.\./", "/", urljoin(url, a["href"])) for a in soup.select(".item_inner a[href]")]
    return list(dict.fromkeys(links))


def mc_parse(html, url, cat):
    soup = BeautifulSoup(html, "html.parser")
    h1 = soup.select_one("h1.ttl")
    if not h1: return []
    name = h1.get_text(strip=True)
    if re.search(r"タルタルソース$|お子様|キッズ", name): return []          # ソースだけのトッピングは出さない
    img = soup.select_one(".article-thumb img")
    img = urljoin(url, img["src"]) if img and img.get("src") else ""
    prices, nuts = {}, {}
    for li in soup.select("ul.ul-text li"):
        th, pr = li.select_one(".th"), li.select_one(".td .clr")
        if pr and num(pr.get_text(strip=True)) is not None:
            prices[th.get_text(strip=True) if th else ""] = int(num(pr.get_text(strip=True)))
    for li in soup.select(".nourishment li"):
        p = li.find("p")
        m = MC_NUT_RE.search(p.get_text(" ", strip=True)) if p else None
        if not m: continue
        h = li.select_one(".txt")
        nuts[h.get_text(strip=True) if h else ""] = [float(x) for x in m.groups()]
    if len(nuts) == 1 and "" in nuts and len(prices) == 1:
        nuts = {next(iter(prices)): nuts[""]}
    slug = re.sub(r"\.html$", "", url.rsplit("/", 1)[-1])
    out = []
    for size, price in prices.items():
        v = nuts.get(size)
        if not v: continue                  # 栄養がないサイズ（少なめ・大盛・特盛）は使わない
        disp = re.sub(r"^【(オリジナル|マイカレー)ソース】(.+)$", r"\2（\1）", name)
        disp = re.sub(r"^トッピング(.+)$", r"\1（トッピング）", disp)
        role = "トッピング" if cat == "senmon_topping" else ("汁物" if "スープ" in name and cat == "senmon_side" else ("サイド" if cat == "senmon_side" else "メイン"))
        out.append({"id": f"mc-{slug}", "name": name, "displayName": disp, "size": size or None, "price": price,
                    "kcal": v[0], "p": v[1], "f": v[2], "c": v[3], "salt": v[4], "fiber": None,
                    "cat": cat, "role": role, "rice": role == "メイン", "daypart": [], "img": img, "url": url})
    return out


def mc_fetch():
    items, seen = [], set()
    for cat in MC_CATS:
        links = mc_list(cat)
        print(f"  {cat}: {len(links)}件")
        for u in links:
            if u in seen: continue
            seen.add(u)
            h = get(u)
            if h: items += mc_parse(h, u, cat)
    return items
