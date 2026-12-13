# ごはん予算ナビ 開発メモ（Claude向けのルール）

## 構成
- `index.html` は **生成物**。編集するのは `dev/src.html`（画面）と `dev/engine.js`（提案エンジン）で、`python3 dev/build.py` で作り直す
- `food_data.json` は `tools/meal_data_fetch.ipynb`（Google Colab）で作る。**ノートブック本体が正**（`dev/build_notebook.py` は初版の生成スクリプトで、以降の追加はノートブックを直接編集している）
- ローソンの取得処理：`dev/lawson/lawson.py`、サイゼリヤ：`dev/saizeriya/saizeriya.py`、松屋：`dev/matsuya/matsuya.py`、モス：`dev/mos/mos.py`、ほっともっと：`dev/hottomotto/hottomotto.py`、なか卯：`dev/nakau/nakau.py`、吉野家：`dev/yoshinoya/yoshinoya.py`（PDFの読み取りだけは `yoshinoya_pdf.py` にも）、ココイチ：`dev/coco/coco.py`、やよい軒：`dev/yayoiken/yayoiken.py`、大戸屋：`dev/ootoya/ootoya.py`、松のや：`dev/matsunoya/matsunoya.py`、リンガーハット：`dev/ringerhut/ringerhut.py`、ドトール：`dev/doutor/doutor.py`、日高屋：`dev/hidakaya/hidakaya.py`、くら寿司：`dev/kura/kura.py`、丸亀製麺：`dev/marugame/marugame.py`、サブウェイ：`dev/subway/subway.py`、てんや：`dev/tenya/tenya.py`、はなまるうどん：`dev/hanamaru/hanamaru.py`、ミスタードーナツ：`dev/misterdonut/misterdonut.py`（ノートブックに同じコード）
- ノートブックは「設定」セルの `UPDATE` に書いた店舗だけ取得し、ほかの店舗は公開中の `food_data.json` を引き継ぐ
- すき家の栄養PDF読み取り：`dev/sukiya/parse_pdf.py`、Webの価格との結びつけ：`dev/sukiya/match.py`（ノートブックに同じコードが入っている）
- 動作確認：`node dev/test.js`（提案結果をコンソールに出す）
- **新UI「Bowlet」**：`bowlet/index.html` は**生成物**。編集するのは `dev/bowlet_head.html`（見た目・スプラッシュ）と `dev/bowlet_app.js`（画面と操作）で、`python3 dev/build.py` で engine.js と一緒に組み立てる（トップの index.html も同時に作られる）。データは `../food_data.json` を読む。流れは「お店を選ぶ（現行アプリと同じ検索バー＋ロゴタイル）→条件（食事の時間・予算）→提案→詳細→1品差し替え」。差し替え候補は engine.js の `swapCandidates()`。バランスのスコア（0〜100点）は engine.js の `balanceScore()`：カロリー・P・F・C・食物繊維に持ち点を配り（配点は目的で変わる `SCORE_W`）、目標からずれた分だけ減点。データがない項目は除いて100点に換算、予算は入れない。詳細画面に内訳を出し、提案の並び（`rankScore`）もこのスコアが主。`TODO(未確定)` は履歴。「今日の気分」（`MOODS`：お店ごとにメインを絞る条件 → engine の `mainFilter`）と「ほかの案を見る」（出したメインを engine の `excludeMains` で除く）あり。現行アプリの「必ず入れる」・ジュース等の設定・メニュー一覧はまだ移していない。写真のない商品は料理の種類の線画（`DISH`）を出す

## 推定PFC（公式にPFCがないお店：サイゼリヤ・日高屋・くら寿司）
- `dev/estimate/recipes.py`：1品ずつの材料と量（g）の見積もり（Claudeが名前・公式写真・一般的な作り方から作成）。`@商品名` でほかのレシピを足せる（セット・盛合せ）
- `dev/estimate/foods.py`：材料名→日本食品標準成分表（八訂）増補2023年の食品番号。成分表の値は `dev/estimate/seibun.json`（文部科学省のExcel 第2章から作成）
- `python3 dev/estimate/build_estimates.py` で `pfc_estimates.json`（公開）を作る。ノートブックの共通セルの `load_estimates()` が読み、`est_apply()` で公式カロリーに合わせる：材料からのカロリーが公式より少なければ差を調理の油として脂質に足し、多ければ全体を縮める。差が35%を超えたら使わない（提案に出さない）
- レシピを足した・直したら、公式カロリーとのずれを確かめる（2026-12-13時点で全品25%以内、中央値 サイゼ9%・日高屋12%）。新メニューはレシピを足すまで提案に出ない
- 「~材料 g」は公式カロリーに合わせて量を逆算する材料（`solve()`、倍率0.4〜2.5を外れたら使わない）。くら寿司はシャリの量を決めてネタを逆算（にぎり2貫36g・一貫18g・軍艦2貫36g＋のり）、巻物はシャリを逆算。公式カロリーは公開中の food_data.json、なければ `kura_official_snapshot.json`

## 組み合わせの自然さ（engine.js の `naturalOk()`・`dupOk()`。提案と差し替えの両方に効く）
- ごはんのお供（納豆・とろろ・明太子・のり・お新香 など `RX_RICE_FRIEND`）は白いごはん（定食・朝食・弁当・ご飯単品・みそ汁付きのおかず）があるときだけ、1つまで。丼・麺・カレー・間食には付けない
- 卵（`RX_EGG`）は白いごはんか丼・牛めしのときだけ。卵入りのメイン（とろたま・月見・目玉焼き…）には足さない
- メインと同じものを重ねない（納豆定食＋納豆 など、名前の芯 `coreName` で比べる）。キムチ・とろろ・チーズ・鮭・から揚げ・ソーセージ など同じ具が2品に入らない
- 薬味・追加料金の品・ルーだけの商品（刻みねぎ・ホイップ・エクストラショット・ルーのみ）は出さない（`RX_CONDIMENT`）
- ラーメンは主役。ほかのメイン・汁物と組み合わせない
- 新しいお店を足したら、`node` で全時間帯×予算の提案を出して目で確かめる

## 店舗（チェーン）を追加するときの決まり
- **店舗アイコンは必ず高画質の画像を使う**（SVGが最優先。なければ公式サイトの一番大きいPNG、目安256px以上）。低解像度のfaviconは使わない
- **アイコンはタイルの真ん中に置く**。`engine.js` の `prepare()` で `logo` と `logoFit {scale, x, y}` を設定し、公開ページでロゴを拡大＋中心線を重ねて、上下左右とも中心がずれていないことを確認してから完成とする
- 読み込めないときの代わりの文字マス（`short` と `color`）も必ず設定する
- 白抜きのロゴしかないときは `logoBg`（タイルの背景色）を付ける（例：ほっともっと）
- 商品には `role`（主食・主菜など）を付け、`templates()` にそのチェーンの「普段頼む組み合わせの型」を追加する（例：マックはポテトのセットが標準）
- 価格・栄養・画像URLは公式サイトから取得。個人利用のみ

## 店舗ごとのメモ
- ファミリーマート：公式サイトの栄養表示が約13%の商品にしかない（2026-12時点）ため見送り。2026-12-12に再確認：検索で出てくる栄養付きの商品ページは販売終了品（404）で、今並んでいる商品のページはほぼ栄養欄なし（おむすび3/55、弁当4/44、サンド4/50、パン0/85）。公式に全品載っているのはホットスナック・中華まん・おでん・カフェの専用ページだけ。もぐナビ・Kaloriは規約上使えない
- サイゼリヤの写真：公式サイトで1品ずつの写真があるのは人気メニュー（/menu-popular/）と朝サイゼ（/asasaize/、engine の `SZ_PHOTO` にも）だけ（「楽しみ方」のページは人物入りの場面写真で使えない）。ない商品は公式メニューブック（book.saizeriya.co.jp/library/books/<ブック名>/book/jpg_4/<ページ>/<タイル>.jpg、4倍サイズ・500px角のタイル）から切り出して表示する。範囲は engine.js の `SZ_CROPS`（ページに対する割合。目で見て決めた）で、画像は保存せずSVGで直接読む（`cropSVG`）。メニューブックが改定されてブック名（例 menu2610_j）が変わったら範囲を取り直す。今の範囲がないのは季節商品・小エビのカクテル・盛合せ・モーニングの一部
- サイゼリヤ：公式の栄養表示はカロリーと食塩のみ（PFCなし）。**PFCは材料からの推定**（下の「推定PFC」）。アプリでは「推定」と表示し、PFCの重みを0.5にしている。以前はカロミー・Nutrolaの値を使っていたが、カロミーの「AI推定」は料理の種類ごとの決まった割合（ライスまで P18・F28・C54 など）だったので2026-12-13にやめた。カロミーは使わない
- fatsecret は「無断複写・複製・転載を禁じます」と明記しているため使わない
- 松屋：商品ページ（/matsuya/menu/<カテゴリ>/xxx.html）に名前・写真・サイズ別の価格と栄養（PFC・食塩、食物繊維なし）。サイズごとに1商品。牛めし等の栄養は店内で付くみそ汁込み（`miso`）なので、みそ汁は重ねて足さない（`isMiso`）。「＜選べる…＞」（セットの選択肢）・持ち帰り弁当・お酒・おこさまは除く。トッピング欄の「〜玉子セット」は `サイドセット`。ロゴは公式サイトの logo.png（444×195）
- モスバーガー：公式メニューのJSON（/data/menu/menu_category/<id>.json）に価格・写真・栄養（食物繊維まで）。S/M/Lは group に入っている。セットは「バーガー＋セット料金」（レギュラー450円など、/common/inc/menu/detail_parts_set_menu.html から読む）で、エンジンでは `__mosset`（サイド＋0kcalドリンクMサイズ）として扱い、マックと同じくセットが基本。ポテト類・モスチキン類は1つまで。ロゴは公式SVG（/common/svg/logo.svg）
- ほっともっと：メニュー一覧（/menu_list/index/<都道府県番号>）の「お弁当・おかずのみ・サイドメニュー」タブから商品ページへ。商品ページに税込価格・ごはんの量ごとの価格差・栄養（PFC・食物繊維・食塩、ごはんの量ごと）・写真（/files/menu_img/<id>.jpg、524px）。ミニ盛・並盛・大盛を1商品ずつ（中盛は使わない）。価格は都道府県で違うので、ノートブックの `HM_PREF`（初期値13＝東京都）で決める。パーティ・シェア盛・ドラえもん・オードブルは除く。料理の系統（genre）をそろえる。ロゴは白抜きのヘッダーロゴ（532px）を赤い背景で表示
- なか卯：栄養は公式PDF（images.zensho.co.jp/materials/nakau/allergen/nutrition.pdf、すき家と同じ表なので読み取り方も同じ）、価格・写真は商品ページ（/jp/menu/detail/in/<id>.html：tbody.size にサイズ別価格、tbody.setmenu にセット、写真は spo-contents.zensho.com）。丼のセット（温小うどん＆とり天など）とうどんのセット（親子丼(小盛)など）は、部品の栄養を足して `role:"サイドセット"`・`setCat:"don"/"udon"` の商品にする。朝食の「〜納豆朝食」などPDFにない組み合わせは、元の朝食＋小鉢で計算。ロゴ：なか卯のサイトの /jp/resource/img/logo.png は**親会社ZENSHOのロゴ**なので使わない。なか卯のサイトには小さいロゴ（134px）しかないため、ゼンショーの公式サイトのブランド画像 zensho.co.jp/jp/img/brand-thumb-04.webp（312×196、真ん中に158pxの赤い四角のロゴ）を logoBg #b3020c・scale 2.0 で四角がタイルいっぱいになるように表示
- 吉野家：栄養は公式PDF（/pdf/allergy/ の日本語のページ。名前とカテゴリが縦書きなので、文字の位置（x座標）で列を分ける）、価格（1つ目の .menu__price__table が店内価格）・写真（og:image）は商品ページ（/menu/<カテゴリ>/<名前>/）。「チーズ牛丼」などは元の丼＋トッピング、「キムチセット」は キムチ＋みそ汁。定食・膳・朝食はみそ汁付き（`miso`）、汁物と「〜セット」は `isMiso`（重ねない）。沖縄だけの商品・ファミリーパック・お酒・お子様は除く。ロゴは公式SVG（/assets/images/logo.svg）
- CoCo壱番屋：栄養は公式PDF（/menu/pdf/nutrition.pdf、文字の行で読める）。カレーはライス300g（店の標準・Webの価格も300g）。ほかのライス量はソースの量も変わり公式の栄養がないので扱わない。価格・写真はメニュー一覧（/menu/list.html?cid=…、写真は _370 を _1200 にした大きい版）とトッピングのページ（/menu/topping.html）。トッピングは `role:"カレートッピング"`（engine側で付け替え）でカレーに1つまで。スモールカレー・夜定食・お子さま・テイクアウト専用は除く。ロゴは公式の ogp.png（1200×630、丸いロゴが真ん中）を `logoBg:"#f4f1e9"`・scale 2.1 で拡大して表示
- やよい軒：ほっともっとと同じ会社でサイトの作りも近い。メニュー一覧（/menu_list/index/<都道府県番号>、ノートブックの `YK_PREF`）→商品ページ（/menu_list/view/<都道府県>/<id>）に税込価格（.c-page-sub__menu-detail-price-num）・栄養（#nutrition の1つ目のタブ＝白米。項目名に「⽩」などの互換文字があるので NFKC でそろえる、食物繊維まで）・写真（/files/menu_img/<id>.jpg、500px）。定食・御膳・朝食はごはん（おかわり自由）とみそ汁付き（`miso`）。テイクアウト・おかずのみ・お子様・お酒は除く。ロゴは公式SVG（/img/logo.svg）
- 大戸屋：メニューは店舗ごと（/menu_list/index/<店舗番号>、ノートブックの `OD_STORE`、初期値27186＝池袋東口店）。一覧のカード（a.c-card-01）に定食の価格と単品の価格、商品ページに栄養（タブ「ご飯」「五穀ご飯」「単品」、炭水化物は糖質＋食物繊維で計算）、写真は /files/menu_img/<id>.jpg（1000px）。定食（ご飯・味噌汁・漬物付き、`miso`）と単品（`single:true`、displayName に「（単品）」）を別の商品にする。朝定食は栄養の掲載がないので入らない。キッズ・お酒は除く。ロゴはフッターのSVG（/img/logo-footer-ootoya.svg、上に「からだにうまい。」の文字）を紺の背景（logoBg #0b196e）で拡大し、紺の四角がタイルいっぱいになるようにしている（scale 1.6、y -6.5%）
- 松のや：松屋と同じサイト・同じ作り（/matsunoya/menu/<カテゴリ>/index.html の .item_inner → 商品ページ）。カテゴリは teishoku・moriawase・donburi・morning・souzai（単品のかつ）・side_menu・osusume（お子様 okosama は除く）。惣菜セット・弁当用の汁・ソース類は除く。定食の栄養はみそ汁込み（`miso`）。ロゴは /matsunoya/img/common/logo.png（507×129、背景透明）
- リンガーハット：栄養は公式の表（/quality/allergy-nutrition_value/、列はエネルギー・食塩・たんぱく質・脂質・炭水化物）。価格・写真は商品ページ（/menu/<カテゴリ>/<商品>/、写真は img/mainimage.jpg）。価格は東京23区などが「特別価格」で、ノートブックの `RH_ZONE`（初期値 special）で選ぶ。ふつうの量と「麺少なめ」（−80円、スモールは−100円）を1品ずつ。ページ名と表の名前が違うものは `RH_ALIAS`、ぎょうざ定食は「にんにくなし」の値。一部店舗のみ（〜店のみで販売・都心価格）と1ページ2商品（かき・しゅうまい）は除く。ロゴは /common_2017/img/logo.png（514×110）
- ドトール：価格・写真はメニューの商品ページ（/dcs/menu/list/<カテゴリ>.html → /dcs/menu/detail/<id>.html、名前は span.pnam-jp、価格は「¥ 520」、写真は og:image の /product/file/<id>.jpg 690px）。栄養は公式の栄養サイト allergy.doutor.co.jp（robots で Allow）の /allergy_check/doutor_coffee_shop/search/?menu_category=2-2-（フード）・2-3-（デザート）→ /item/detail/<id>。名前は `dt_norm`（NFKC・空白と「・」と【店舗限定】を消す）でそろえる。モーニング・セットはドリンク付きの価格（`withDrink`）で朝だけ。ロゴは /dcs/common/images/ogp.png（1200×630、真ん中に540×140のロゴ）を scale 1.9
- はま寿司：メニューページ（/menu/）に価格と写真、栄養はゼンショーのPDF（images.zensho.co.jp/materials/hama-sushi/allergen/allergen.pdf、すき家・なか卯と同じ会社）。PDFの中身はまだ見ていない（ブラウザで読めないのでアップロードしてもらう）。寿司は何皿も頼むので、組み合わせの型を新しく作る必要がある
- 見送り（2026-12-13調査）：ガスト（すかいらーく）＝公式に栄養の掲載が見当たらず、アレルギーサイトの商品詳細は robots で禁止。ミニストップ＝栄養はホットスナック・スイーツ・ドリンクのみ。てんや＝PDFあり（中身未確認、ブラウザでPDFを読めないので入れるならアップロードしてもらう）。かつや＝価格のみ（栄養なし、アレルギーPDFだけ）。スシロー＝アレルギー情報のみ。マイカリー食堂＝サイトの作りが松屋・松のやと違い、店舗数も少ないので後回し。餃子の王将＝栄養の掲載なし（アレルギーのみ）。オリジン弁当＝公式サイトのメニューが見つからず。スターバックス＝商品ページがJavaScriptで作られていて取得が難しい（robotsは許可）。ドトールの栄養サイトのパスタ・ドリアなどはメニューページにない（一部店舗のみ）ので入らない
- 日高屋：公式（hidakaya.hiday.co.jp/hits/ja/menu/1/list/<1 ラーメン・2 セット・3 定食・4 単品・5 おつまみ>.html → detail/<id>.html）に価格・写真（/hits/outimages/picture/<uuid>、alt が商品名）・カロリー・食塩。PFCは材料からの推定。取得は dev/hidakaya/hidakaya.py。一部店舗のみ・お子さまセットは除く。セット（ラーメン＋半チャーハン・餃子など）はメイン1品。枝豆・砂肝などお酒のつまみは夜だけ（engine の DRINK_SNACK）。ロゴは /img/ogp.png（448×336、白地にロゴ293×48、中心が少し左上なので x 0.56%・y 0.45% 戻す）
- くら寿司：公式 /menu/ の .menu-item（クラス area1＝東日本）に名前・価格・カロリー・写真（data-src）。価格は「一皿110円〜店舗」（都心の一部は115〜145円〜でPDFのみ）。セクション menu02 にぎり・03 一貫・04 軍艦/巻物・07 サイド・08 デザート。飲み物・関東で出ない商品（提供エリア）・お子さま向けプレートは除く。役割：寿司・丼（平日ランチ、昼だけ）・麺・汁物・サイド・デザート。型は「寿司3〜7皿＋汁物・サイド・麺・デザート」と「ランチ丼＋寿司0〜2」。巻物（鉄火を含む）は1本まで、軍艦はにぎりの皿数まで（dupOk）。寿司屋なので納豆・たまごの決まりは使わない。朝は出さない。ロゴは公式SVG /common/images/logo.svg（656×480、中心どおり）
- 丸亀製麺：一覧 /menu/<udon・tempura・gohanmono>/ と商品ページ /menu/<カテゴリ>/<id>/ の __NEXT_DATA__（Next.js）を読む。商品ページの detail.price（small/regular/large/xlarge/piece）・detail.image・nutritionItemData.items（温冷・サイズごとの公式栄養：カロリー・PFC・食塩）。並・大・得を1品ずつ、温冷が両方あるものは別の商品（表示は「（並・冷）」）。うどんセット（親子丼・カツ丼付き）は is_set_menu で rice:true。おむすびは名前が「鮭」などだけなので「おむすび（鮭）」にする。お子さま・家族うどん・薬味トッピングは除く。型は「うどん1＋天ぷら0〜2＋おむすび・いなり・白ごはん（セットには付けない）」。ちくわ天どうし・かき揚げどうしは重ねない（KEY）。朝は出さない。robots は Allow。ロゴは公式の正方形SVG /icon.svg（logoBg #ba1830）
- サブウェイ：カテゴリ一覧 /menu/category/<sandwich・wrap・salad・sidemenu・morning>/ → 商品ページ /menu/<slug>/（静的HTML）。h1が名前、「単品／レギュラー ¥」「フットロング ¥」、栄養（エネルギー・たんぱく質・脂質・炭水化物・食塩、レギュラー1本・おすすめのパン）、写真は og:image。フットロングは栄養2倍。サラダは800円台からの食事サラダでメイン扱い、表示は「ハム（サラダ）」。ポテトはS（公式）とM（カロリー比）。モーニングのセットはドリンク付き価格で朝だけ。スープセット・ドリンクセット・キッズは除く。robots は管理画面だけ禁止。ロゴは公式SVG /assets/img/common/logo_simple.svg（150×150、緑の地 #008740）
- 2026-12-13 一括調査：PDFで栄養（またはカロリー）を出していて、入れるにはアップロードが必要＝はなまるうどん（/assets/pdf/allergy.pdf、カロリー・アレルギー）、ミスタードーナツ（/m_menu/eiyou/eiyou.pdf）、フレッシュネスバーガー（/pdf/seibun.pdf）、大阪王将（osaka-ohsho.com/menu/pdf/allergen.pdf、カロリーのみ→推定）。後回し：バーガーキング（ブラウザで開けない）、かっぱ寿司（ページが表示されない）、コメダ珈琲（カロリーのみ・価格が店舗ごと）
- PDFの読み取り：`dev/pdfdata/parse_pdfs.py <chain> <pdf>` が文字の座標から表を読み、`dev/pdfdata/<chain>.json`（name・size・kcal・p・f・c・salt…）を作る。はなまる（サイズ行の間に名前）・ミスド・フレッシュネス（糖質あり7列／サイドは6列）・てんや・ケンタッキーに対応。英語の行は除く
- PDFのURL：はま寿司 images.zensho.co.jp/materials/hama-sushi/allergen/allergen.pdf、てんや（店内用）www.tenya.jp/product_infomation/upfiles/allergen-shop.pdf、ケンタッキー 栄養 www.kfc.co.jp/api/assets/food-info-nutrition・メニュー価格 www.kfc.co.jp/api/assets/menu-pdf-ja
- ケンタッキー：robots で自動取得が禁止なので、ノートブックでは取らない。公式の栄養PDFとメニュー価格PDF（画像）をアップロードしてもらい、`python3 dev/kfc/build_kfc.py <栄養PDF>` で `dev/pdfdata/kfc_items.json` を作って food_data.json の kfc に直接入れる。価格は `KFC_PRICES`（メニューPDFを目で読んだ、2026-12-02時点）。セットは単品＋400円（背徳バーガーズは＋410円）でポテトS＋ドリンクM。役割：チキン・バーガー・バーガーセット・サイド・デザート。写真なし。ロゴは公式SVG /images/footer/kfc-logo.svg（y +0.83%）。デニーズ：2026-12時点で公式サイトに栄養の掲載が見当たらない
- てんや：価格・写真は一覧 /menu/<tendon・tendon-yabusoba-set・tenpura-yabusoba・teishoku・moriawase・single・side・limited>/ の article.c-menuCard（.c-menuCard_heading・.c-price .value、ほかのカテゴリへのリンクのカードは除く）。栄養は公式PDF（店内用）を読み取った dev/pdfdata/tenya.json を公開URLから読む（`load_pdfdata`）。名前の結びつけ：天丼→「（みそ汁付き）」、Webの「…天丼と藪そばセット」の価格は**1人前の天丼**のセット→「(1人前)藪そばセット(冷/温)」、天ぷらと藪そば→「(冷/温)」、定食→「（小鉢のしょうゆ除く）」、つけそばは鴨・カレーの2品。冷・温は別の商品。天丼・定食はみそ汁付き（`miso`）。朝は出さない。ロゴは公式SVG /assets/img/common/logo_tenya.svg（300×85）
- はなまるうどん：一覧 /menu/ の /menu/<NN_N>.html（01〜03 うどん・04 ごはんもの・05 天ぷら等・06 テイクアウト専用は除く）。商品ページの「小580円（税込）/ 404kcal …」でサイズ別の価格とカロリー、写真は kv-item-<NN_N>.png。栄養は dev/pdfdata/hanamaru.json から**カロリーが同じで名前が重なる行**（なければサイズが同じ行）。にこはなセット（お子さま）は除く。生たまご・半熟たまごはうどんがあるときだけ（丸亀も同じ）。ロゴは公式の縦長SVG /assets/img/shared/f-logo.svg（412×507、白地）
- ミスタードーナツ：一覧 /m_menu/<donut・yamucha・drink>/ の li.mod_item（.txt が名前、.price がテイクアウト・イートインの順。イートインを使う）。栄養は dev/pdfdata/misterdonut.json（名前で。`MD_ALIAS`）。役割：飲茶＝メイン、おかずパイ＝パイ、ドーナツ・マフィン・スイーツパイ＝ドーナツ、コーンスープ＝汁物。ほかのドリンク・ドーナツポップは除く。型は「飲茶＋パイ・ドーナツ・スープ」と「パイ1〜2＋ドーナツ0〜2＋スープ」（朝はこちらだけ）。ロゴは /common_2022/images/logo.png（260×160）
- 塩辛・広島菜は「ごはんのお供」（白いごはんがあるときだけ）
- 大阪王将：栄養は公式PDF（カロリー・食塩のみ）→ `dev/pdfdata/parse_pdfs.py ohsho` → dev/pdfdata/ohsho.json、PFCは推定（recipes.py の OHSHO、全品25%以内）。価格・写真は公式の「店舗別メニュー」（/menu/store.html?shop_id=… → /menu/store/<id>/menu）がJavaScriptで表示され店舗ごとに価格も品ぞろえも違うので、**調布店（shop_id 54）の画面を2026-12-14に読んだ控え**を `dev/ohsho/build_ohsho.py` の MENU に書き、ケンタッキーと同じく food_data.json に直接入れる（ノートブックでは取らない）。中のAPIは使わない。「ちょうど」サイズ＝PDFの「ジャスト」。ハーフ炒飯・ガーリック炒飯・キムチ炒飯・醤油/塩ラーメン・定食・セットはPDFにないので入れていない。役割：メイン（飯・麺）・おかず（逸品・揚物）・餃子・ごはん・サイド・デザート。型は「メイン＋餃子・サイド」「おかず＋ごはん＋餃子」「餃子1〜2＋ごはん」。ロゴは /assets/images/common/logo.png（923×192）
- はま寿司：カロリーは公式PDF（店内用）→ `parse_pdfs.py hamasushi` → dev/pdfdata/hamasushi.json（分類つき）。PFC推定のレシピはこれから
