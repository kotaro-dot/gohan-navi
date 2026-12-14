/* =========================================================
   Bowlet UI（実データ版）
   データ：../food_data.json　提案：engine.js（MealEngine）
   ========================================================= */
(function () {
'use strict';
const E = window.MealEngine;

/* ---------- 保存（localStorage が使えないときはメモリだけ） ---------- */
const store = {
  get(k, d){ try{ const v = localStorage.getItem('bowlet.'+k); return v ? JSON.parse(v) : d; }catch(e){ return d; } },
  set(k, v){ try{ localStorage.setItem('bowlet.'+k, JSON.stringify(v)); }catch(e){} },
  // 現行アプリ（ごはん予算ナビ）の保存データ。同じサイトなので読める
  old(k, d){ try{ const v = localStorage.getItem('gyn_'+k); return v ? JSON.parse(v) : d; }catch(e){ return d; } },
};

/* ---------- 定数 ---------- */
const SHORT = { seven:'セブン', lawson:'ローソン', mcd:'マック', sukiya:'すき家', saizeriya:'サイゼ', matsuya:'松屋', mos:'モス', hottomotto:'ほっともっと', nakau:'なか卯', yoshinoya:'吉野家', coco:'ココイチ', yayoiken:'やよい軒', ootoya:'大戸屋', matsunoya:'松のや', ringerhut:'リンガーハット', doutor:'ドトール', hidakaya:'日高屋', kura:'くら寿司', marugame:'丸亀製麺', subway:'サブウェイ', kfc:'ケンタッキー', tenya:'てんや', hanamaru:'はなまる', misterdonut:'ミスド', ohsho:'大阪王将', wendys:'ウェンディーズ', yude:'ゆで太郎', excelsior:'エクセルシオール', mycurry:'マイカリー食堂', joyfull:'ジョイフル', veloce:'ベローチェ', hamasushi:'はま寿司', freshness:'フレッシュネス', starbucks:'スタバ', tullys:'タリーズ', kourakuen:'幸楽苑', yamaoka:'山岡家', choushi:'銚子丸', gusto:'ガスト', bamiyan:'バーミヤン', jonathan:'ジョナサン', yumean:'夢庵' };
const ALIAS = { seven:'セブン せぶん 7 イレブン コンビニ', lawson:'ローソン ろーそん lawson コンビニ', saizeriya:'サイゼリヤ サイゼリア さいぜりや サイゼ ファミレス イタリアン', mcd:'マック マクド まっく mcdonald ハンバーガー', sukiya:'すきや スキヤ 牛丼', matsuya:'まつや マツヤ 牛めし 牛丼 定食 カレー', mos:'もす モス もすばーがー モスバーガー mos ハンバーガー', hottomotto:'ほっともっと ホットモット ほっと hotto 弁当 お弁当', nakau:'なかう ナカウ なか卯 親子丼 うどん 丼', yoshinoya:'よしのや ヨシノヤ 吉野家 牛丼 定食', coco:'ここいち ココイチ coco 壱番屋 カレー', yayoiken:'やよいけん ヤヨイケン やよい軒 定食', ootoya:'おおとや オオトヤ 大戸屋 定食', matsunoya:'まつのや マツノヤ 松のや とんかつ かつ', ringerhut:'りんがーはっと リンガー ちゃんぽん 皿うどん ぎょうざ', doutor:'どとーる ドトール doutor カフェ ミラノサンド', hidakaya:'ひだかや ヒダカヤ 日高屋 中華 ラーメン 餃子 定食', kura:'くらずし クラ くら寿司 くら 寿司 すし 回転寿司', marugame:'まるがめ マルガメ 丸亀 丸亀製麺 うどん 天ぷら', subway:'さぶうぇい サブウェイ subway サンド サンドイッチ サラダ', tenya:'てんや テンヤ 天丼 天ぷら 藪そば そば', tullys:'たりーず タリーズ タリーズコーヒー tullys カフェ', kourakuen:'こうらくえん 幸楽苑 らーめん ラーメン 中華そば 餃子', jonathan:'じょなさん ジョナサン ファミレス すかいらーく ハンバーグ パスタ', yumean:'ゆめあん 夢庵 和食 そば うどん 定食 すかいらーく', bamiyan:'ばーみやん バーミヤン 中華 ラーメン チャーハン 餃子 すかいらーく', gusto:'がすと ガスト gusto ファミレス すかいらーく ハンバーグ', choushi:'ちょうしまる 銚子丸 すし銚子丸 寿司 すし 回転寿司', yamaoka:'やまおかや 山岡家 ラーメン山岡家 らーめん ラーメン とんこつ', starbucks:'すたーばっくす スターバックス スタバ starbucks カフェ', freshness:'ふれっしゅねす フレッシュネス フレッシュネスバーガー freshness ハンバーガー バーガー', hamasushi:'はまずし ハマズシ はま寿司 はま 寿司 すし 回転寿司', ohsho:'おおさかおうしょう 大阪王将 王将 中華 餃子 ぎょうざ 炒飯 チャーハン', wendys:'うぇんでぃーず ウェンディーズ ファーストキッチン ふぁーすときっちん ファッキン バーガー ハンバーガー パスタ', yude:'ゆでたろう ゆで太郎 そば 蕎麦 立ち食いそば', excelsior:'えくせるしおーる エクセルシオール カフェ ドトール パニーニ パスタ', mycurry:'まいかりーしょくどう マイカリー食堂 カレー かれー 松屋', joyfull:'じょいふる ジョイフル ファミレス ハンバーグ 定食', veloce:'べろーちぇ ベローチェ カフェ サンドイッチ パスタ', misterdonut:'みすど ミスド ミスタードーナツ misterdonut ドーナツ 飲茶 パイ', hanamaru:'はなまる ハナマル はなまるうどん うどん 天ぷら', kfc:'けんたっきー ケンタッキー ケンタ kfc フライドチキン チキン' };
const GOALS = { lose:{label:'減量', desc:'カロリー控えめ・たんぱく質しっかり'}, keep:{label:'維持', desc:'今の体重をキープ'}, gain:{label:'増量', desc:'カロリー多め・しっかり食べる'} };
const ACTS = { low:'低め', mid:'ふつう', high:'高め' };
const MEAL_KEYS = ['breakfast','lunch','dinner','snack','late'];
const ALLOW = 50; // 許容額（初期値50円）
// 気分で絞る：主役（最初に選ぶ商品）を絞る条件。お店ごとに用意
const RX_NOODLE = /そば|うどん|ラーメン|らーめん|パスタ|スパゲ|ペペロン|カルボ|ナポリタン|焼そば|焼きそば|まぜそば|油そば|麺|ちゃんぽん|ビーフン|フォー|冷し中華|冷やし中華|ボロネーゼ/;
const RX_RICE = /丼|ご飯|ごはん|御飯|ライス|チャーハン|炒飯|カレー|ドリア|おにぎり|おむすび|寿司|すし|いなり|弁当|幕の内/;
const RX_BREAD = /パン|サンド|バーガー|ロール|ドッグ|ブレッド|エピ|マフィン|ベーグル|クロワッサン|フランス|パニーニ|バンズ/;
const conbiniMoods = [
  { k:'wa', label:'和食', test:i => i.genre === 'wa' || i.genre === 'rice' },
  { k:'western', label:'洋食', test:i => i.genre === 'western' },
  { k:'asia', label:'中華・アジア', test:i => i.genre === 'asia' },
  { k:'noodle', label:'麺', test:i => RX_NOODLE.test(i.name) && !/サラダ/.test(i.name) },
  { k:'rice', label:'ごはん', test:i => RX_RICE.test(i.name + ' ' + (i.cat || '')) && !RX_NOODLE.test(i.name) },
  { k:'bread', label:'パン', test:i => RX_BREAD.test(i.name + ' ' + (i.cat || '')) },
];
const burgerOf = i => (i.parts && i.parts[0]) || i.name;
const MOODS = {
  seven: conbiniMoods, lawson: conbiniMoods,
  mcd: [
    { k:'chicken', label:'チキン', test:i => /チキン|ナゲット/.test(burgerOf(i)) },
    { k:'beef', label:'ビーフ', test:i => /ハンバーガー|チーズバーガー|ビッグマック|ビーフ|ベーコンレタス/.test(burgerOf(i)) && !/てりやき/.test(burgerOf(i)) },
    { k:'pork', label:'ポーク', test:i => /てりやきマック|マックポーク|ソーセージ|グリドル/.test(burgerOf(i)) },
    { k:'fish', label:'フィッシュ・えび', test:i => /フィレオ|えび/.test(burgerOf(i)) },
  ],
  sukiya: [
    { k:'gyudon', label:'牛丼', test:i => i.cat === 'gyudon' },
    { k:'curry', label:'カレー', test:i => i.cat === 'curry' },
    { k:'don', label:'ほかの丼', test:i => i.cat === 'don' || i.cat === 'unagi' },
    { k:'teishoku', label:'定食', test:i => ['morning','dinner','gyusuki','special'].includes(i.cat) },
  ],
  matsuya: [
    { k:'gyumeshi', label:'牛めし', test:i => /牛めし/.test(i.name) || i.cat === 'gyumeshi' },
    { k:'curry', label:'カレー', test:i => /カレー/.test(i.name) || i.cat === 'curry' || i.cat === 'currylunch' },
    { k:'don', label:'丼', test:i => i.cat === 'don' || (/丼/.test(i.name) && !/牛めし/.test(i.name)) },
    { k:'teishoku', label:'定食', test:i => /定食/.test(i.name) || i.cat === 'teishoku' || i.cat === 'morning' },
  ],
  mos: [
    { k:'beef', label:'ビーフ', test:i => /モスバーガー|モスチーズ|ハンバーガー|チーズバーガー|テリヤキバーガー|野菜バーガー|とびきり|黒毛和牛|白いモス/.test(i.name) && !/ソイ|チキン/.test(i.name) },
    { k:'chicken', label:'チキン', test:i => /チキン/.test(i.name) },
    { k:'fish', label:'フィッシュ・海老', test:i => /フィッシュ|海老/.test(i.name) },
    { k:'rice', label:'ライスバーガー・ドッグ', test:i => /ライスバーガー|ドッグ/.test(i.name) },
    { k:'natsumi', label:'菜摘（パンなし）', test:i => /菜摘/.test(i.name) },
  ],
  hottomotto: [
    { k:'nori', label:'のり弁', test:i => /のり/.test(i.name) },
    { k:'chicken', label:'から揚・チキン', test:i => /から揚|チキン|とり天|竜田/.test(i.name) },
    { k:'meat', label:'肉・ハンバーグ', test:i => /ハンバーグ|しょうが焼|焼肉|とんかつ|かつ|すき焼|ローストビーフ|牛/.test(i.name) && !/チキン/.test(i.name) },
    { k:'fish', label:'魚・フライ', test:i => /しゃけ|鮭|さば|アジ|さんま|白身|カキ|エビ|カニ/.test(i.name) },
    { k:'don', label:'丼・カレー', test:i => /丼|重|カレー/.test(i.name) },
  ],
  nakau: [
    { k:'oyako', label:'親子丼', test:i => /親子/.test(i.name) },
    { k:'don', label:'ほかの丼', test:i => i.cat === 'don' && !/親子|カレー/.test(i.name) },
    { k:'udon', label:'うどん', test:i => i.cat === 'udon' },
    { k:'curry', label:'カレー', test:i => /カレー/.test(i.name) },
    { k:'morning', label:'朝定食', test:i => i.cat === 'morning' },
  ],
  yoshinoya: [
    { k:'gyudon', label:'牛丼', test:i => /牛丼/.test(i.name) },
    { k:'don', label:'ほかの丼', test:i => /丼|重/.test(i.name) && !/牛丼/.test(i.name) },
    { k:'teishoku', label:'定食・膳', test:i => /定食|膳|セット/.test(i.name) },
    { k:'karaage', label:'から揚げ', test:i => /から揚げ/.test(i.name) },
    { k:'curry', label:'カレー', test:i => /カレー/.test(i.name) },
  ],
  coco: [
    { k:'meat', label:'肉', test:i => /ポーク|ビーフ|チキン|ハンバーグ|豚|メンチ|ソーセージ|カツ|牛すじ/.test(i.name) && !/ベジ/.test(i.name) },
    { k:'sea', label:'魚介', test:i => /エビ|えび|あさり|イカ|海の幸|フィッシュ|カキ/.test(i.name) },
    { k:'veg', label:'野菜・チーズ', test:i => /やさい|野菜|なす|ほうれん草|きのこ|チーズ|ベジ|納豆|スクランブル|かぼちゃ/.test(i.name) },
    { k:'noodle', label:'麺', test:i => i.cat === 'noodle' },
  ],
  yayoiken: [
    { k:'meat', label:'肉', test:i => /しょうが焼|肉野菜|すき焼|ポーク|ステーキ|ビーフ|味噌かつ|とじ/.test(i.name) },
    { k:'chicken', label:'から揚げ・チキン', test:i => /から揚げ|チキン|とり天|親子/.test(i.name) },
    { k:'hamburg', label:'ハンバーグ', test:i => /ハンバーグ/.test(i.name) },
    { k:'fish', label:'魚', test:i => /サバ|鮭|しゃけ|ほっけ|焼魚|かき|エビ|まぐろ|アジ/.test(i.name) },
    { k:'morning', label:'朝食', test:i => /朝食$/.test(i.name) },
  ],
  ootoya: [
    { k:'chicken', label:'鶏', test:i => /鶏|チキン|唐揚|油淋|親子/.test(i.name) },
    { k:'pork', label:'豚・牛', test:i => /豚|ポーク|かつ|牛|生姜焼/.test(i.name) && !/チキン/.test(i.name) },
    { k:'fish', label:'魚', test:i => /ほっけ|さば|鯖|鱈|メヌケ|アジ|まぐろ|海老|牡蠣/.test(i.name) },
    { k:'don', label:'丼・麺', test:i => /丼|重|麺|蕎麦|うどん/.test(i.name) },
    { k:'light', label:'軽め・単品', test:i => i.single === true },
  ],
  matsunoya: [
    { k:'rosu', label:'ロースかつ', test:i => /ロース/.test(i.name) },
    { k:'hire', label:'ヒレ・チキン', test:i => /ヒレ|チキン|ささみ/.test(i.name) },
    { k:'fry', label:'フライ・唐揚げ', test:i => /フライ|唐揚|から揚/.test(i.name) && !/かつ/.test(i.name) },
    { k:'don', label:'丼', test:i => /丼/.test(i.name) },
    { k:'morning', label:'朝定食', test:i => i.cat === 'morning' },
  ],
  ringerhut: [
    { k:'champon', label:'ちゃんぽん', test:i => /ちゃんぽん/.test(i.name) },
    { k:'sara', label:'皿うどん', test:i => /皿うどん/.test(i.name) },
    { k:'gyoza', label:'ぎょうざ定食', test:i => /定食/.test(i.name) },
    { k:'light', label:'麺少なめ・軽め', test:i => /麺少なめ|スモール/.test((i.size || '') + i.name) || i.kcal < 500 },
  ],
  kfc: [
    { k:'chicken', label:'チキン', test:i => i.role === 'チキン' },
    { k:'burger', label:'バーガー・ツイスター', test:i => i.role === 'バーガー' || i.role === 'バーガーセット' },
  ],
  subway: [
    { k:'sand', label:'サンド', test:i => i.cat === 'sandwich' || i.cat === 'wrap' },
    { k:'salad', label:'サラダ', test:i => i.cat === 'salad' },
    { k:'morning', label:'モーニング', test:i => i.cat === 'morning' },
  ],
  tenya: [
    { k:'don', label:'天丼', test:i => /天丼/.test(i.name) && !/セット/.test(i.name) },
    { k:'soba', label:'藪そば', test:i => /そば/.test(i.name) },
    { k:'teishoku', label:'定食', test:i => /定食/.test(i.name) },
  ],
  hanamaru: [
    { k:'hot', label:'温かいうどん', test:i => i.role === 'メイン' && !/ぶっかけ|ざる|サラダうどん|おろししょうゆ/.test(i.name) },
    { k:'cold', label:'ぶっかけ・ざる', test:i => /ぶっかけ|ざる|サラダうどん|おろししょうゆ/.test(i.name) },
  ],
  hamasushi: [
    { k:'nigiri', label:'にぎり', test:i => i.role === '寿司' && i.cat !== 'gunkan' },
    { k:'gunkan', label:'軍艦・巻物', test:i => i.cat === 'gunkan' || /巻|ロール/.test(i.name) },
    { k:'noodle', label:'麺つき', test:i => i.role === '麺' },
  ],
  jonathan: [
    { k:'grill', label:'ハンバーグ・グリル', test:i => i.role === 'メイン' && /ハンバーグ|グリル|ステーキ|チキン/.test(i.name) && !/ドリア|ピラフ|オムライス/.test(i.name) },
    { k:'pasta', label:'パスタ・ドリア・カレー', test:i => i.role === 'メイン' && /パスタ|ドリア|ピザ|マルゲリータ|カレー|オムライス|ガパオ|ピラフ/.test(i.name) },
    { k:'wa', label:'和食・麺', test:i => i.role === 'メイン' && /膳|丼|重|うどん|麺|らーめん|たんめん|ビンバ/.test(i.name) },
  ],
  yumean: [
    { k:'zen', label:'和膳・定食・丼', test:i => i.role === 'メイン' && /膳|定食|丼|重|ランチ/.test(i.name) },
    { k:'men', label:'そば・うどん', test:i => i.role === 'メイン' && /そば|うどん|せいろ/.test(i.name) && !/定食|膳/.test(i.name) },
    { k:'nabe', label:'鍋', test:i => i.role === 'メイン' && /鍋|チゲ|すき焼き/.test(i.name) },
  ],
  bamiyan: [
    { k:'men', label:'ラーメン・麺', test:i => i.role === 'メイン' && /麺|ラーメン|そば|タンメン|麻辣湯/.test(i.name) && !/セット|ごはん$/.test(i.name) },
    { k:'rice', label:'チャーハン・丼', test:i => i.role === 'メイン' && /チャーハン|丼|天津飯/.test(i.name) },
    { k:'okazu', label:'中華のおかず・定食', test:i => i.role === 'メイン' && !/麺|ラーメン|そば|タンメン|麻辣湯|チャーハン|丼|天津飯/.test(i.name) },
  ],
  gusto: [
    { k:'hamburg', label:'ハンバーグ・ステーキ', test:i => i.role === 'メイン' && /ハンバーグ|ステーキ|グリル|チキテキ/.test(i.name) },
    { k:'wa', label:'定食・和膳・丼', test:i => i.role === 'メイン' && /定食|膳|丼|重/.test(i.name) },
    { k:'pasta', label:'パスタ・ピザ・ドリア', test:i => i.role === 'メイン' && /パスタ|ミートソース|カルボナーラ|出汁醤油|ピザ|ドリア|オムライス/.test(i.name) },
    { k:'karaage', label:'から揚げ', test:i => i.role === 'メイン' && /から揚げ|から好し/.test(i.name) },
  ],
  choushi: [
    { k:'nigiri', label:'にぎり', test:i => i.role === '寿司' && i.cat === 'nigiri' },
    { k:'gunkan', label:'軍艦・巻物', test:i => i.cat === 'gunkan' || i.cat === 'maki' },
    { k:'noodle', label:'麺つき', test:i => i.role === '麺' },
  ],
  wendys: [
    { k:'burger', label:'バーガー', test:i => i.role === 'メイン' && i.cat === 'burger' },
    { k:'pasta', label:'パスタ', test:i => i.role === 'メイン' && i.cat === 'pasta' },
  ],
  joyfull: [
    { k:'hamburg', label:'ハンバーグ・グリル', test:i => i.role === 'メイン' && /ハンバーグ|バーグ|グリル|ステーキ/.test(i.name) },
    { k:'teishoku', label:'定食', test:i => i.cat === '定食' },
    { k:'don', label:'丼・麺・パスタ', test:i => i.role === 'メイン' && /丼|重|うどん|そば|ラーメン|ちゃんぽん|スパゲティ|カルボナーラ|ペンネ|ドリア|カレー|オムライス|ピザ/.test(i.name) },
  ],
  mycurry: [
    { k:'katsu', label:'かつ・フライ', test:i => i.role === 'メイン' && /かつ|フライ/.test(i.name) },
    { k:'other', label:'キーマ・バターチキン・スープ', test:i => i.role === 'メイン' && /キーマ|バターチキン|スープ|合い盛り/.test(i.name) },
  ],
  yamaoka: [
    { k:'shoyu', label:'醤油', test:i => i.role === 'メイン' && /醤油/.test(i.name) },
    { k:'miso', label:'味噌・辛味噌', test:i => i.role === 'メイン' && /味噌|激辛/.test(i.name) },
    { k:'shio', label:'塩', test:i => i.role === 'メイン' && /塩/.test(i.name) },
    { k:'tsuke', label:'つけ麺', test:i => i.role === 'メイン' && /つけ麺/.test(i.name) },
  ],
  yude: [
    { k:'soba', label:'そば', test:i => i.role === 'メイン' && !/セット/.test(i.name) && !/丼|カレー/.test(i.name) },
    { k:'set', label:'丼・カレーのセット', test:i => i.role === 'メイン' && /セット|丼|カレー/.test(i.name) },
  ],
  ohsho: [
    { k:'rice', label:'炒飯・飯もの', test:i => i.role === 'メイン' && /飯|丼|オムライス/.test(i.name) },
    { k:'noodle', label:'麺', test:i => i.role === 'メイン' && /麺|ラーメン|そば/.test(i.name) },
    { k:'okazu', label:'おかず＋ごはん', test:i => i.role === 'おかず' },
  ],
  misterdonut: [
    { k:'yamucha', label:'飲茶', test:i => i.role === 'メイン' },
    { k:'pie', label:'パイ', test:i => i.role === 'パイ' },
  ],
  marugame: [
    { k:'hot', label:'温かいうどん', test:i => i.temp !== '冷' && !/ざる|ぶっかけ|釜玉|おろし|とろ玉/.test(i.name) && i.cat === 'udon' },
    { k:'cold', label:'冷たい・ぶっかけ', test:i => i.temp === '冷' || /ざる|ぶっかけ|釜玉|おろし|とろ玉/.test(i.name) },
    { k:'set', label:'丼セット', test:i => i.cat === 'set' },
  ],
  kura: [
    { k:'nigiri', label:'にぎり', test:i => i.cat === 'nigiri' || i.cat === 'ikkan' },
    { k:'gunkan', label:'軍艦・巻物', test:i => i.cat === 'gunkan' },
    { k:'lunch', label:'ランチ丼', test:i => i.role === '丼' },
  ],
  hidakaya: [
    { k:'ramen', label:'ラーメン', test:i => i.cat === 'ramen' },
    { k:'set', label:'セット', test:i => i.cat === 'set' },
    { k:'teishoku', label:'定食', test:i => i.cat === 'teishoku' },
    { k:'rice', label:'炒飯・天津飯', test:i => /チャーハン|天津飯|中華丼/.test(i.name) && i.cat === 'single' },
  ],
  doutor: [
    { k:'milano', label:'ミラノサンド', test:i => /ミラノサンド/.test(i.name) },
    { k:'dog', label:'ドック', test:i => /ドック/.test(i.name) },
    { k:'hot', label:'ホットサンド', test:i => /ホットサンド|カルツォーネ|ホットモーニング/.test(i.name) },
    { k:'morning', label:'モーニング', test:i => i.cat === 'morning' },
  ],
  saizeriya: [
    { k:'pasta', label:'パスタ', test:i => /スパゲ|ペペロン|カルボ|ボロニア|シシリー|アラビアータ|セピア|タラコソース/.test(i.name) },
    { k:'doria', label:'ドリア・グラタン', test:i => /ドリア|グラタン/.test(i.name) },
    { k:'pizza', label:'ピザ', test:i => /ピザ/.test(i.name) },
    { k:'meat', label:'肉料理', test:i => /ハンバーグ|ステーキ|チキン|若鶏|グリル/.test(i.name) },
  ],
};
const moodsOf = ck => MOODS[ck] || [];
const moodOf = ck => moodsOf(ck).find(m => m.k === (state.mood[ck] || 'any')) || null;
const defaultBudget = m => ({ breakfast:500, lunch:800, dinner:1000, snack:300, late:600 }[m] || 800);
const presetsFor = m => m === 'snack' ? [200,300,500,700] : [500,700,1000,1500];
function guessMeal(){
  const h = new Date().getHours();
  if (h >= 4 && h < 10) return 'breakfast'; if (h >= 10 && h < 15) return 'lunch';
  if (h >= 15 && h < 17) return 'snack'; if (h >= 17 && h < 22) return 'dinner'; return 'late';
}

/* ---------- 状態 ---------- */
const state = {
  chains: {}, updated: '', loaded: false, error: false,
  profile: store.get('profile', null) || store.old('profile', null),
  ratio: store.old('ratio', null) || { ...E.DEFAULT_RATIO },
  budgets: store.get('budgets', {}),      // {chain:{meal:円}}
  allowOver: store.get('allowOver', true),
  recent: store.get('recent', []),
  saved: store.get('saved', []),          // [{id, chain, meal, budget, items:[商品], savedAt}]
  lastBudget: store.get('lastBudget', 700),
  meal: guessMeal(),
  res: null,                              // {chain, meal, budget, limit, list:[組み合わせ]}
  sort: 'balance', showAll: false, savedFilter: 'all', savedFit: false, q: '',
  mood: {},                               // {chain: 気分のキー}（その日だけ。保存しない）
};
const persist = () => { store.set('budgets', state.budgets); store.set('allowOver', state.allowOver); store.set('recent', state.recent); store.set('saved', state.saved); store.set('lastBudget', state.lastBudget); };
const allowance = () => state.allowOver ? ALLOW : 0;
const budgetOf = (ck, m) => (state.budgets[ck] && state.budgets[ck][m]) || defaultBudget(m);
const setBudget = (ck, m, v) => { (state.budgets[ck] = state.budgets[ck] || {})[m] = v; persist(); };
const profile = () => state.profile || { sex:'male', age:21, height:170, weight:65, activity:'mid', goal:'lose' };

/* ---------- 目標・評価 ---------- */
const mealTarget = (m) => E.mealTarget(profile(), m, state.ratio);
const pct = t => { const e = t.P*4 + t.F*9 + t.C*4 || 1; const P = Math.round(t.P*4/e*100), F = Math.round(t.F*9/e*100); return [P, F, 100-P-F]; };
const ratio = c => { const e = c.p*4 + c.f*9 + c.c*4 || 1; const P = Math.round(c.p*4/e*100), F = Math.round(c.f*9/e*100); return [P, F, 100-P-F]; };
// バランスのスコア（0〜100点）：engine の balanceScore（項目別の持ち点式・目的で配点が変わる・予算は入れない）
const balanceOf = (t, meal) => E.balanceScore(t, mealTarget(meal), profile().goal);
function makeCombo(ck, items, meal, budget){
  const t = E.totals(items), tg = { ...mealTarget(meal), pfcWeight: state.chains[ck] && state.chains[ck].pfcEstimated ? 0.5 : 1 };
  const s = E.evaluate(items, tg, profile().goal, budget);   // 並べ替えの同点処理などに使うエンジンの評価（小さいほど良い）
  const b = balanceOf(t, meal);
  return { key: ck + ':' + items.map(i => i.id).join('+'), chain: ck, items, ...t, s, bal: b.score, parts: b.parts };
}
// 保存用に商品を小さく写す
const snap = i => { const o = {}; for (const k of ['id','role','name','displayName','parts','price','kcal','p','f','c','fiber','salt','img','crop','genre','setCat','cat','chain','pfc_est']) if (i[k] !== undefined) o[k] = i[k]; return o; };

/* ---------- 表示の部品 ---------- */
const esc = s => String(s ?? '').replace(/[&<>"']/g, m => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[m]));
const r0 = n => Math.round(n || 0);
const yen = n => `${r0(n)}<span class="jp" style="font-size:.45em;font-weight:700;margin-left:2px">円</span>`;
const nameOf = i => i.displayName || i.name;
const ICON = {
  back:'<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M15 18l-6-6 6-6"/></svg>',
  chev:'<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M9 6l6 6-6 6"/></svg>',
  bookmark:f => `<svg width="20" height="20" viewBox="0 0 24 24" fill="${f?'currentColor':'none'}" stroke="currentColor" stroke-width="1.8" stroke-linejoin="round" aria-hidden="true"><path d="M6 3h12v18l-6-4-6 4z"/></svg>`,
  swap:'<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M7 4L3 8l4 4"/><path d="M3 8h13a4 4 0 0 1 4 4"/><path d="M17 20l4-4-4-4"/><path d="M21 16H8a4 4 0 0 1-4-4"/></svg>',
  close:'<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" aria-hidden="true"><path d="M6 6l12 12M18 6L6 18"/></svg>',
  user:'<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" aria-hidden="true"><circle cx="12" cy="8" r="4"/><path d="M4 21c0-4 3.6-7 8-7s8 3 8 7"/></svg>',
  search:'<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="11" cy="11" r="7"/><path d="M20 20l-3.5-3.5"/></svg>',
  ok:'<svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M5 12l5 5 9-10"/></svg>',
  edit:'<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M4 20h4L19 9l-4-4L4 16z"/></svg>',
  check:'<svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M5 12l5 5 9-10"/></svg>',
};
const LOGO = s => `<svg aria-hidden="true" width="${s}" height="${s}" viewBox="0 0 100 100"><circle cx="50" cy="50" r="33" fill="none" stroke="#178A4F" stroke-width="5"/><circle cx="41" cy="47" r="7" fill="#E8664D"/><circle cx="59" cy="47" r="7" fill="#3D6FD8"/><circle cx="50" cy="35" r="7" fill="#F2B33D"/><path d="M27 54 H73 A23 20 0 0 1 27 54 Z" fill="#178A4F" stroke="#F5F8F5" stroke-width="3"/></svg>`;
const DECO = `<svg aria-hidden="true" width="300" height="300" viewBox="0 0 300 300" class="deco" style="right:-150px;top:-110px"><circle cx="150" cy="150" r="140"/><circle cx="150" cy="150" r="95"/></svg>`;
// チェーンのロゴ（現行アプリと同じ：logoFit で大きさと位置を補正。読み込めないときは文字のマス）
// タイルの中心に置いてから補正分ずらす（拡大してタイルからはみ出すロゴでも上下左右の中心がずれないよう、絶対位置で置く）
function logoStyle(c){ const f = c.logoFit || { scale:0.8, x:0, y:0 }; return `position:absolute;left:50%;top:50%;width:${f.scale*100}%;height:${f.scale*100}%;transform:translate(-50%,-50%) translate(${f.x}%,${f.y}%)`; }
function logoTile(c, cls){
  const fb = `<div class="logo ${cls||''}" style="background:${c.color}">${esc(c.short)}</div>`;
  if (!c.logo) return fb;
  return `<div class="logo img ${cls||''}"${c.logoBg ? ` style="background:${c.logoBg};border-color:${c.logoBg}"` : ''}><img src="${esc(c.logo)}" alt="" style="${logoStyle(c)}" onerror="this.parentNode.outerHTML='${fb.replace(/"/g,'&quot;')}'"></div>`;
}
// 写真がない商品の代わりに出す料理の種類のイラスト（線画）
const DISH = [
  [/ピザ/, '<path d="M12 3L3 19h18L12 3z"/><circle cx="11" cy="12" r="1.2"/><circle cx="14" cy="15.5" r="1.2"/><circle cx="9" cy="16" r="1.2"/>'],
  [/パスタ|スパゲ|ペペロン|カルボ|ボロニ|ミートソース|ナポリ|麺|そば|うどん|ラーメン|焼そば|焼きそば/, '<path d="M4 12h16a8 8 0 0 1-16 0z"/><path d="M8 12c0-4 2-6 4-6s4 2 4 6M10 12c0-3 1-4 2-4s2 1 2 4"/>'],
  [/サラダ|おひたし|野菜|キャベツ|青豆|ほうれん草/, '<path d="M4 12h16a8 8 0 0 1-16 0z"/><path d="M8 11c0-3 2-5 4-5 0 3-2 5-4 5zM13 11c1-3 3-4 5-4-1 3-3 4-5 4z"/>'],
  [/スープ|ズッパ|ミネストローネ|みそ汁|味噌汁|とん汁|豚汁|汁/, '<path d="M3 11h18a9 9 0 0 1-18 0z"/><path d="M9 4c-1 1 1 2 0 3M13 4c-1 1 1 2 0 3"/>'],
  [/プリン|ジェラート|ティラミス|ケーキ|パフェ|アイス|デザート|ブリュレ/, '<path d="M6 10h12l-2 10H8L6 10z"/><path d="M8 10a4 4 0 0 1 8 0"/>'],
  [/ハンバーグ|ステーキ|チキン|グリル|串|ソーセージ|肉|から揚げ|唐揚|ハム|サラミ|エスカルゴ|シュリンプ|エビ|イカ|ムール/, '<ellipse cx="12" cy="14" rx="8" ry="5"/><path d="M8 13c2-2 6-2 8 0"/>'],
  [/ドリア|グラタン|丼|ごはん|ライス|カレー/, '<path d="M3 11h18a9 9 0 0 1-18 0z"/><path d="M6 11c1-3 4-4 6-4s5 1 6 4"/>'],
  [/パン|フォッカチオ|サンド|バーガー|トースト/, '<path d="M5 10a4 4 0 0 1 4-4h6a4 4 0 0 1 4 4v8H5v-8z"/><path d="M9 10v8M15 10v8"/>'],
  [/コーヒー|ティー|茶|ジュース|ドリンク|ウーロン|烏龍/, '<path d="M6 7h10v8a5 5 0 0 1-10 0V7z"/><path d="M16 9h2a2 2 0 0 1 0 4h-2"/>'],
];
function dishIcon(it){
  const n = nameOf(it) + ' ' + (it.cat || '') + ' ' + (it.role || '');
  const hit = DISH.find(([rx]) => rx.test(n));
  const path = hit ? hit[1] : '<path d="M3 11h18a9 9 0 0 1-18 0z"/><circle cx="12" cy="8" r="1.5"/>';
  return `<svg class="dish" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${path}</svg>`;
}
// 商品写真（ないとき・読み込めないときは料理のイラスト＋商品名）
function pic(it, style, ck, small, solo, one){
  if (!it.img && it.crop) {
    const cls = 'ph has' + (small ? ' sm' : '');
    let svg = E.cropSVG(it.crop, "this.closest('.ph').classList.remove('has')");
    let bg = '';
    if (solo) {
      svg = svg.replace('xMidYMid slice', 'xMidYMid meet');   // 横長の枠では切らずに全体を見せる
      // まわりは、ふつうの写真と同じく同じ絵をぼかして埋める（白い余白が出ないように）
      const m = svg.match(/<rect x="([\d.-]+)" y="([\d.-]+)" width="([\d.]+)" height="([\d.]+)"/);
      const b2 = E.cropSVG(it.crop, '');
      bg = m ? b2.replace('class="crop"', 'class="crop blur"').replace(/viewBox="[^"]*"/, `viewBox="${m[1]} ${m[2]} ${m[3]} ${m[4]}"`) : '';
    }
    return `<div class="${cls + (solo ? ' solo' : '')}" style="${style}">${bg}${svg}<b class="noimg">${dishIcon(it)}<span>${esc(nameOf(it))}</span></b></div>`;
  }
  const cls = 'ph' + (it.img ? ' has' : '') + ((ck || it.chain) === 'mcd' && !/セット/.test(it.name || '') ? ' zoom' : '') + (small ? ' sm' : '') + (solo ? ' solo' : '') + (one ? ' one' : '');
  return `<div class="${cls}" style="${style}">${it.img && solo ? `<img class="blur" src="${esc(it.img)}" alt="" aria-hidden="true" loading="lazy" decoding="async">` : ''}${it.img ? `<img src="${esc(it.img)}" alt="" loading="lazy" decoding="async" onerror="const p=this.parentNode;p.classList.remove('has');p.querySelectorAll('img').forEach(x=>x.remove())">` : ''}<b class="noimg">${dishIcon(it)}<span>${esc(nameOf(it))}</span></b></div>`;
}
function ring(kind, val, size){
  const big = kind === 84, r = big ? 34 : 15, vb = big ? 84 : 38, C = big ? 213.6 : 94.25, cx = vb/2, w = big ? 84 : size;
  return `<svg aria-hidden="true" width="${w}" height="${w}" viewBox="0 0 ${vb} ${vb}"><circle cx="${cx}" cy="${cx}" r="${r}" fill="none" stroke="#E3EEE6" stroke-width="${big?8:5}"/><circle class="${big?'ring84':'ring38'}" cx="${cx}" cy="${cx}" r="${r}" fill="none" stroke="#178A4F" stroke-width="${big?8:5}" stroke-linecap="round" stroke-dasharray="${C}" stroke-dashoffset="${(C*(1-Math.max(0,Math.min(1,val)))).toFixed(1)}" transform="rotate(-90 ${cx} ${cx})"/></svg>`;
}
function pfcBar(r, h, grow){
  return `<div class="pfc ${grow?'grow':''}" style="height:${h}px" role="img" aria-label="P ${r[0]}% F ${r[1]}% C ${r[2]}%"><span style="width:${r[0]}%;background:var(--p)"></span><span style="width:${r[1]}%;background:var(--f)"></span><span style="width:${r[2]}%;background:var(--c)"></span></div>`;
}
function tabs(cur){
  const a = (k, href, label, svg) => `<a href="${href}" ${cur===k?'aria-current="page"':''}><span>${svg(cur===k)}</span>${label}</a>`;
  return `<nav class="tabs" aria-label="メイン">
    ${a('home','#stores','ホーム', () => '<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M3 11l9-7 9 7v9a1 1 0 0 1-1 1h-5v-6h-6v6H4a1 1 0 0 1-1-1z"/></svg>')}
    ${a('saved','#saved','保存', f => `<svg width="22" height="22" viewBox="0 0 24 24" fill="${f?'currentColor':'none'}" stroke="currentColor" stroke-width="2" stroke-linejoin="round" aria-hidden="true"><path d="M6 3h12v18l-6-4-6 4z"/></svg>`)}
    ${a('history','#history','履歴', () => '<svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/></svg>')}
  </nav>`;
}
function budgetLabel(price, b){
  if (price <= b) return `<span class="chip g">予算内 あと${r0(b - price)}円</span>`;
  return `<span class="chip o">＋${r0(price - b)}円（許容内）</span>`;
}
function budgetBar(price, b, allow){
  const max = b + Math.max(allow, price - b, 0) || 1;
  const inW = Math.min(price, b) / max * 100, overW = Math.max(0, price - b) / max * 100, mark = b / max * 100;
  return `<div style="position:relative;height:10px;border-radius:5px;background:var(--sep)" role="img" aria-label="予算${b}円のうち${r0(price)}円">
    <div class="grow" style="position:absolute;left:0;top:0;width:${inW}%;height:10px;border-radius:${overW?'5px 0 0 5px':'5px'};background:var(--green)"></div>
    ${overW ? `<div class="grow" style="position:absolute;left:${mark}%;top:0;width:${overW}%;height:10px;border-radius:0 5px 5px 0;background:var(--over-bar)"></div>` : ''}
    ${mark < 100 ? `<div style="position:absolute;left:calc(${mark}% - 1px);top:-3px;width:2px;height:16px;border-radius:1px;background:var(--ink)"></div>` : ''}
  </div>`;
}
const GENRE = { wa:'和食', western:'洋食', asia:'中華・アジア', rice:'和食' };
function tagsOf(c){
  const ch = state.chains[c.chain], out = [ch ? ch.name : c.chain];
  if (c.chain === 'seven' || c.chain === 'lawson') { const g = c.items.map(i => i.genre).find(Boolean); if (g) out.push(GENRE[g]); }
  if ((c.chain === 'mcd' && c.items.some(i => i.role === '__set')) || c.items.some(i => i.role === '__mosset')) out.push('セット');
  if (c.chain === 'saizeriya') out.push('PFCは推定');
  return out;
}
// マックのセットは parts[0] がバーガー。モスのセットは parts がサイドとドリンク
const comboName = c => c.items.map(i => i.parts ? `${i.name}（${(i.role === '__mosset' ? i.parts : i.parts.slice(1)).join('・')}）` : nameOf(i)).join(' ＋ ');
const isSaved = key => state.saved.some(s => s.id === key);
function toggleSave(c, meal, budget){
  if (isSaved(c.key)) { state.saved = state.saved.filter(s => s.id !== c.key); toast('保存を外しました'); }
  else { state.saved.unshift({ id:c.key, chain:c.chain, meal, budget, items:c.items.map(snap), savedAt:Date.now() }); toast('保存しました'); }
  persist();
}
function toast(msg){ const t = document.getElementById('toast'); if (!t) return; t.textContent = msg; t.classList.add('show'); clearTimeout(toast._t); toast._t = setTimeout(() => t.classList.remove('show'), 1600); }

/* =========================================================
   画面
   ========================================================= */
// お店を選ぶ：検索バー＋よく使うお店＋ジャンルのカード（→ #cat/<ジャンル> でそのジャンルのお店）
// ジャンルに入っていないお店（新しく足したお店）は「その他」に出る。ジャンルを足すときは CATS に書く
const CI = p => `<svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${p}</svg>`;
const CATS = [
  { k:'conv', label:'コンビニ', icon:CI('<path d="M4 9l1.5-5h13L20 9"/><path d="M4 9h16v2a3 3 0 0 1-5.3 1.9A3 3 0 0 1 12 14a3 3 0 0 1-2.7-1.1A3 3 0 0 1 4 11z"/><path d="M5 13.5V20h14v-6.5"/><path d="M10 20v-4h4v4"/>'),
    keys:['seven','lawson','famima'] },
  { k:'burger', label:'バーガー・チキン', icon:CI('<path d="M4 10a8 6 0 0 1 16 0z"/><path d="M3 13.5h18"/><path d="M4 17h16a2 2 0 0 1-2 3H6a2 2 0 0 1-2-3z"/>'),
    keys:['mcd','mos','freshness','wendys','kfc','subway'] },
  { k:'don', label:'丼・定食・カレー', icon:CI('<path d="M3 12h18a9 8 0 0 1-18 0z"/><path d="M6 12c1-3 3.5-4 6-4s5 1 6 4"/><path d="M15 3l-4 8M19 4l-5 7"/>'),
    keys:['sukiya','matsuya','yoshinoya','nakau','tenya','matsunoya','yayoiken','ootoya','hottomotto','coco','mycurry'],
    subs:[['don','丼',['sukiya','matsuya','yoshinoya','nakau','tenya','matsunoya']], ['teishoku','定食・弁当',['yayoiken','ootoya','hottomotto']], ['curry','カレー',['coco','mycurry']]] },
  { k:'men', label:'麺・中華', icon:CI('<path d="M3 11h18a9 8 0 0 1-18 0z"/><path d="M8 11V6M11 11V5M14 11V6"/><path d="M17 3l3 3"/>'),
    keys:['marugame','hanamaru','yude','ringerhut','hidakaya','kourakuen','yamaoka','ohsho'] },
  { k:'sushi', label:'寿司', icon:CI('<path d="M4 15c0-2 3.5-3 8-3s8 1 8 3v1a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2z"/><path d="M5 12c1-3 4-5 7-5 4 0 6 2 7 5"/><path d="M10 7.5c1 1.5 1 3 0 4.5"/>'),
    keys:['kura','hamasushi','choushi'] },
  { k:'family', label:'ファミレス', icon:CI('<path d="M7 3v8M5 3v5a2 2 0 0 0 4 0V3"/><path d="M7 11v10"/><path d="M17 21V3c-2 1-3 4-3 7h3"/>'),
    keys:['saizeriya','gusto','bamiyan','jonathan','yumean','joyfull'] },
  { k:'cafe', label:'カフェ・軽食', icon:CI('<path d="M5 9h12v6a5 5 0 0 1-10 0z"/><path d="M17 11h1.5a2.5 2.5 0 0 1 0 5H16"/><path d="M9 3c-.8 1 .8 2 0 3M13 3c-.8 1 .8 2 0 3"/>'),
    keys:['starbucks','doutor','tullys','excelsior','veloce','misterdonut'] },
];
const CAT_OTHER = { k:'other', label:'その他', icon:CI('<circle cx="6" cy="12" r="1.5"/><circle cx="12" cy="12" r="1.5"/><circle cx="18" cy="12" r="1.5"/>'), keys:[] };
const byRecent = (a, b) => (state.recent.indexOf(a.key) + 1 || 99) - (state.recent.indexOf(b.key) + 1 || 99);
// データにあるお店だけのジャンル一覧（空のジャンルは出さない）
function catsNow(){
  const known = new Set(CATS.flatMap(c => c.keys));
  const other = Object.keys(state.chains).filter(k => !known.has(k));
  return [...CATS, { ...CAT_OTHER, keys:other }]
    .map(c => ({ ...c, list: c.keys.filter(k => state.chains[k]).map(k => state.chains[k]) }))
    .filter(c => c.list.length);
}
const catOf = key => catsNow().find(c => c.keys.includes(key));
function chainTile(c, label){
  const often = state.recent.indexOf(c.key);
  return `<a class="chainbtn" href="#home/${c.key}">${often >= 0 && often < 4 ? '<span class="often">よく使う</span>' : ''}${logoTile(c)}<span class="nm">${esc(c.name)}</span>${label ? `<span class="ct">${esc(label)}</span>` : ''}</a>`;
}
function viewStores(){
  state.backTo = '#stores';
  return `<div class="screen">
    <svg aria-hidden="true" width="340" height="340" viewBox="0 0 340 340" class="deco" style="right:-150px;top:20px"><circle cx="170" cy="170" r="160"/><circle cx="170" cy="170" r="110"/><g class="orbit"><circle cx="170" cy="10" r="5" fill="#178A4F" stroke="none"/></g></svg>
    <header class="rise" style="position:relative;display:flex;align-items:center;justify-content:space-between;padding:14px 12px 0 20px">
      <div style="display:flex;align-items:center;gap:8px">${LOGO(30)}<span style="font-size:20px;font-weight:800;letter-spacing:-0.02em">Bowlet</span></div>
      <a href="#profile" class="iconbtn" aria-label="プロフィール設定" style="background:#fff;border:1px solid var(--line)">${ICON.user}</a>
    </header>
    <div class="rise jp" style="--d:.08s;position:relative;padding:22px 20px 14px">
      <h1 style="margin:0 0 4px;font-size:22px;font-weight:700">どのお店で食べる？</h1>
      <p style="margin:0;font-size:13px;color:var(--sub)">ジャンルから選ぶか、名前で探せます</p>
    </div>
    <div class="rise" style="--d:.16s;position:relative;padding:0 20px 18px">
      <label style="position:relative;display:block">
        <span class="sr">お店を名前やジャンルで探す</span>
        <span style="position:absolute;left:13px;top:14px;color:var(--sub)">${ICON.search}</span>
        <input class="search" id="q" type="search" placeholder="全${Object.keys(state.chains).length}店から探す（例：マック、牛丼）" autocomplete="off" value="${esc(state.q)}">
      </label>
    </div>
    <div class="rise" style="--d:.24s;position:relative;padding:0 20px 20px">
      <div id="storeBody">${storeBody()}</div>
      <p class="jp" style="margin:18px 0 0;font-size:12px;color:var(--sub);line-height:1.6">データ更新：${esc(state.updated)}<br>価格・栄養は各社公式サイトの掲載値です（一部のお店のPFCは推定）。</p>
    </div>
    ${tabs('home')}
  </div>`;
}
// 検索中は全店から探した結果、空のときは「よく使うお店」とジャンルのカード
function storeBody(){
  const qq = state.q.trim().toLowerCase();
  const cats = catsNow();
  if (qq) {
    const hits = cats.flatMap(c => c.list.map(ch => ({ ch, c })))
      .filter(({ ch, c }) => (ch.name + ' ' + (ALIAS[ch.key] || '') + ' ' + (SHORT[ch.key] || '') + ' ' + c.label).toLowerCase().includes(qq))
      .sort((x, y) => byRecent(x.ch, y.ch));
    return `<p class="jp" style="margin:0 0 10px;font-size:13px;color:var(--sub)">${hits.length}店が見つかりました</p>`
      + (hits.length ? `<div class="cgrid">${hits.map(({ ch, c }) => chainTile(ch, c.label)).join('')}</div>`
        : `<div class="card jp" style="padding:20px;text-align:center;color:var(--sub);font-size:14px">見つかりませんでした</div>`);
  }
  const rec = state.recent.filter(k => state.chains[k]).slice(0, 4).map(k => state.chains[k]);
  const recent = rec.length ? `<div style="display:flex;flex-direction:column;gap:10px;margin-bottom:20px">
      <div class="jp" style="display:flex;align-items:baseline;justify-content:space-between"><span class="lbl">よく使うお店</span><span style="font-size:12px;color:var(--sub)">最近使った順</span></div>
      <div class="recent">${rec.map(c => `<a href="#home/${c.key}">${logoTile(c, 'md')}<span class="nm">${esc(SHORT[c.key] || c.name)}</span></a>`).join('')}</div>
    </div>` : '';
  const cards = cats.map(c => {
    const ex = [...c.list].sort(byRecent).slice(0, 3).map(ch => SHORT[ch.key] || ch.name).join('・') + (c.list.length > 3 ? ' ほか' : '');
    return `<a class="catcard" href="#cat/${c.k}"><span style="display:flex;align-items:center;justify-content:space-between"><span class="catic">${c.icon}</span><span class="cnt">${c.list.length}<span class="jp" style="font-size:11px">店</span></span></span><span class="cn">${esc(c.label)}</span><span class="ex">${esc(ex)}</span></a>`;
  }).join('');
  return `${recent}<div style="display:flex;flex-direction:column;gap:10px"><span class="lbl jp">ジャンルから選ぶ</span><div class="catgrid">${cards}</div></div>`;
}
// ジャンルを開いたところ（細かい分け方 subs があれば上で絞れる）
function viewCat(k){
  const c = catsNow().find(x => x.k === k); if (!c) return viewStores();
  state.backTo = '#cat/' + k;
  const sub = (state.csub || {})[k] || 'all';
  const subs = c.subs ? [['all', 'すべて', c.keys], ...c.subs].map(([sk, lb, keys]) => [sk, lb, keys.filter(x => state.chains[x])]).filter(x => x[2].length) : null;
  const keys = subs && sub !== 'all' ? (subs.find(x => x[0] === sub) || subs[0])[2] : c.list.map(x => x.key);
  const list = keys.map(x => state.chains[x]).sort(byRecent);
  return `<div class="screen">${DECO}
    <header class="rise" style="position:relative;display:flex;align-items:center;gap:10px;padding:12px 20px 14px 8px">
      <a href="#stores" class="iconbtn" aria-label="ジャンル一覧に戻る">${ICON.back}</a>
      <span class="catic">${c.icon}</span>
      <div class="jp" style="display:flex;flex-direction:column;gap:1px"><h1 style="margin:0;font-size:20px;font-weight:700">${esc(c.label)}</h1><span style="font-size:12px;color:var(--sub)">${c.list.length}店</span></div>
    </header>
    ${subs ? `<div class="subchips rise" style="--d:.06s" role="group" aria-label="さらに絞り込む">${subs.map(([sk, lb, ks]) => `<button data-act="csub" data-c="${k}" data-k="${sk}" aria-pressed="${sub===sk}">${esc(lb)}<span class="n">${ks.length}</span></button>`).join('')}</div>` : ''}
    <div class="rise" style="--d:.12s;position:relative;padding:0 20px 24px"><div class="cgrid">${list.map(ch => chainTile(ch)).join('')}</div></div>
    ${tabs('home')}
  </div>`;
}

// 条件を決める（Bowletのホーム）
function viewHome(ck){
  const ch = state.chains[ck]; if (!ch) return viewMissing();
  const m = state.meal, b = budgetOf(ck, m), t = mealTarget(m), tp = pct(t), g = GOALS[profile().goal];
  const presets = presetsFor(m).map(v => `<button class="preset num" data-act="preset" data-v="${v}" aria-pressed="${b===v}">${v}<span class="jp" style="font-size:11px">円</span></button>`).join('');
  const meals = MEAL_KEYS.map(k => `<button data-act="meal" data-k="${k}" aria-pressed="${m===k}">${E.MEALS[k].label}</button>`).join('');
  return `<div class="screen">${DECO}
    <header class="rise" style="position:relative;display:flex;align-items:center;gap:8px;padding:12px 12px 0 8px">
      <a href="${state.backTo || '#stores'}" class="iconbtn" aria-label="お店を選び直す">${ICON.back}</a>
      ${logoTile(ch, 'sm')}
      <span class="jp" style="flex-grow:1;font-size:17px;font-weight:700">${esc(ch.name)}</span>
      <a href="#profile" class="iconbtn" aria-label="プロフィール設定" style="background:#fff;border:1px solid var(--line)">${ICON.user}</a>
    </header>

    <section class="rise" style="--d:.04s;position:relative;margin:14px 20px 0">
      <h2 class="sr">食べるタイミング</h2>
      <div class="meal" role="group" aria-label="食べるタイミング">${meals}</div>
    </section>

    ${moodsOf(ck).length ? `<section class="rise" style="--d:.06s;position:relative;margin:14px 0 0">
      <div class="jp" style="display:flex;align-items:baseline;justify-content:space-between;padding:0 20px 8px">
        <h2 style="margin:0;font-size:13px;font-weight:700;color:var(--green)">今日の気分</h2>
        <span style="font-size:12px;color:var(--sub)">メインを絞れます</span>
      </div>
      <div role="group" aria-label="今日の気分" style="display:flex;gap:8px;overflow-x:auto;padding:0 20px 2px;scrollbar-width:none">
        ${[{ k:'any', label:'おまかせ' }, ...moodsOf(ck)].map(md => `<button class="filter" data-act="mood" data-k="${md.k}" aria-pressed="${(state.mood[ck] || 'any') === md.k}">${md.label}</button>`).join('')}
      </div>
    </section>` : ''}

    <section class="rise card" style="--d:.08s;position:relative;margin:12px 20px 0;padding:16px;border-radius:24px;display:flex;flex-direction:column;gap:12px;box-shadow:var(--shadow)">
      <div class="jp" style="display:flex;align-items:center;justify-content:space-between">
        <h2 style="margin:0;font-size:13px;font-weight:700;color:var(--green)">今回の予算</h2>
        <span style="font-size:12px;color:var(--sub)">±ボタンで50円ずつ</span>
      </div>
      <div style="display:flex;align-items:center;justify-content:space-between">
        <button class="budgetbtn" data-act="budget" data-d="-50" aria-label="予算を50円下げる" style="background:var(--sep);color:var(--ink)"><svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" aria-hidden="true"><path d="M5 12h14"/></svg></button>
        <div style="display:flex;align-items:baseline;gap:4px" aria-live="polite">
          <span style="font-size:${b >= 1000 ? 72 : 84}px;font-weight:800;line-height:1;letter-spacing:-0.05em">${b}</span>
          <span class="jp" style="font-size:22px;font-weight:700">円</span>
        </div>
        <button class="budgetbtn" data-act="budget" data-d="50" aria-label="予算を50円上げる" style="background:var(--green);color:#fff"><svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" aria-hidden="true"><path d="M12 5v14M5 12h14"/></svg></button>
      </div>
      <div role="group" aria-label="よく使う予算" style="display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:6px">${presets}</div>
      <div style="height:1px;background:var(--sep)"></div>
      <label class="switchrow">
        <span style="flex-grow:1;display:flex;flex-direction:column;gap:1px">
          <span style="font-size:14px;font-weight:700">少しのオーバーはOK</span>
          <span style="font-size:12px;color:var(--sub)">＋${ALLOW}円までの組み合わせも出す</span>
        </span>
        <input type="checkbox" role="switch" data-act="allow" ${state.allowOver?'checked':''}>
        <span class="sw" aria-hidden="true"><i>${ICON.check}</i></span>
      </label>
    </section>

    <a href="#profile" class="rise card" style="--d:.16s;position:relative;margin:12px 20px 16px;padding:14px 12px 14px 16px;display:flex;align-items:center;gap:12px;color:var(--ink);text-decoration:none">
      <span style="flex-grow:1;display:flex;flex-direction:column;gap:8px">
        <span class="jp" style="display:flex;align-items:baseline;justify-content:space-between">
          <span style="font-size:14px;font-weight:700">バランスの目標 ・ ${g.label}</span>
          <span style="font-size:12px;color:var(--sub)">${E.MEALS[m].label} ${r0(t.kcal)}kcal</span>
        </span>
        ${pfcBar(tp, 8, true)}
        <span class="legend"><span>P ${tp[0]}%</span><span>F ${tp[1]}%</span><span>C ${tp[2]}%</span></span>
      </span>
      <svg aria-hidden="true" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#56635A" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M9 6l6 6-6 6"/></svg>
    </a>

    <div class="bottombar" style="bottom:calc(68px + env(safe-area-inset-bottom));display:flex;flex-direction:column;gap:10px;padding-bottom:12px">
      <div class="jp" style="display:flex;align-items:center;justify-content:space-between;font-size:12px;color:var(--sub2)">
        <span><b class="num" style="font-size:14px;color:var(--ink)">${b}</b>円 ・ ${E.MEALS[m].label}${moodOf(ck) ? ' ・ ' + moodOf(ck).label : ''} ・ ${g.label}バランス</span>
        <span>${state.allowOver ? `＋${ALLOW}円OK` : 'オーバーなし'}</span>
      </div>
      <button class="primary" data-act="search" data-k="${ck}">${ICON.search}バランスのいい1食を探す</button>
    </div>
    ${tabs('home')}
  </div>`;
}

function runSearch(ck, more){
  const ch = state.chains[ck], m = more ? state.res.meal : state.meal, b = more ? state.res.budget : budgetOf(ck, m), limit = b + allowance();
  const mood = more ? state.res.mood : moodOf(ck);
  const seen = more ? state.res.seen : [];
  const r = E.suggest(ch, { meal:m, budget:b, profile:profile(), ratio:state.ratio, limit, topN:5, mainFilter: mood ? mood.test : null, excludeMains: seen });
  if (more && !r.results.length) { toast('ほかの案はもうありません'); return false; }
  const list = r.results.map(x => Object.assign(makeCombo(ck, x.items, m, b), { mainKey: x.mainKey }));
  state.res = { chain:ck, meal:m, budget:b, limit, mood, list, page: more ? state.res.page + 1 : 1, seen: seen.concat(list.map(x => x.mainKey)) };
  state.sort = 'balance'; state.showAll = false; state.lastBudget = b;
  state.recent = [ck, ...state.recent.filter(x => x !== ck)].slice(0, 10);
  persist();
  return true;
}
function sortedResults(){
  const r = [...(state.res ? state.res.list : [])];
  if (state.sort === 'cheap') r.sort((a,b) => a.price - b.price);
  else if (state.sort === 'protein') r.sort((a,b) => b.p - a.p);
  else r.sort((a,b) => b.bal - a.bal || a.s - b.s);
  return r;
}

function viewResults(){
  const R = state.res; if (!R) return viewMissing('まだ探していません。');
  const ch = state.chains[R.chain], list = sortedResults(), shown = state.showAll ? list : list.slice(0, 3), g = GOALS[profile().goal];
  const cards = shown.map((c, i) => {
    const r = ratio(c), saved = isSaved(c.key), idx = R.list.indexOf(c);
    return `<article class="rcard rise" style="--d:${(.05 + i*.1).toFixed(2)}s">
      <div class="photos" style="grid-template-columns:repeat(${Math.min(c.items.length, 4)},minmax(0,1fr))">
        ${c.items.slice(0, 4).map(it => pic(it, 'height:120px;align-items:flex-end;padding-bottom:0', c.chain, false, true, c.items.length === 1)).join('')}
        <span class="chip rank" style="position:absolute;top:12px;left:12px;font-size:13px;padding:5px 10px;border-radius:10px">#${i+1}</span>
        <button class="savebtn" data-act="save" data-i="${idx}" aria-pressed="${saved}" aria-label="${saved?'保存済み':'保存'}">${ICON.bookmark(saved)}</button>
      </div>
      <div style="padding:14px 16px;display:flex;flex-direction:column;gap:10px">
        <div style="display:flex;gap:6px;flex-wrap:wrap">${tagsOf(c).map(x => `<span class="chip">${esc(x)}</span>`).join('')}</div>
        <h2 class="jp" style="margin:0;font-size:16px;font-weight:700;line-height:1.4">${esc(comboName(c))}</h2>
        <div style="display:flex;align-items:center;justify-content:space-between">
          <span style="font-size:30px;font-weight:800;letter-spacing:-0.03em;line-height:1">${yen(c.price)}</span>
          <div style="display:flex;align-items:center;gap:8px">
            <div style="display:flex;flex-direction:column;align-items:flex-end">
              <span class="jp" style="font-size:12px;color:var(--sub)">バランス</span>
              <span style="font-size:18px;font-weight:800;line-height:1.1">${c.bal}</span>
            </div>
            ${ring(38, c.bal/100, 40)}
          </div>
        </div>
        <div style="display:flex;flex-direction:column;gap:6px">
          <div style="display:flex;align-items:center;justify-content:space-between;font-size:12px;color:var(--sub2)">
            <span class="jp">予算 <b class="num" style="color:var(--ink)">${r0(c.price)}</b> / ${R.budget}円</span>${budgetLabel(c.price, R.budget)}
          </div>
          ${budgetBar(c.price, R.budget, R.limit - R.budget)}
        </div>
        <div style="display:flex;flex-direction:column;gap:6px">
          ${pfcBar(r, 10, true)}
          <div class="legend"><span>${r0(c.kcal)}kcal</span><span>P ${r[0]}%</span><span>F ${r[1]}%</span><span>C ${r[2]}%</span></div>
        </div>
      </div>
      <a class="more" href="#detail/r/${idx}">詳しく見る${ICON.chev}</a>
    </article>`;
  }).join('');
  const rest = list.length - shown.length;
  const empty = `<div class="card jp" style="padding:24px;text-align:center;color:var(--sub);font-size:14px;line-height:1.7">この条件に合う組み合わせが見つかりませんでした。<br>${R.mood ? `気分を「おまかせ」にするか、` : ''}予算を上げるか、「少しのオーバーはOK」をオンにしてみてください。</div>`;
  return `<div class="screen">${DECO}
    <header style="position:relative;display:flex;align-items:center;gap:4px;padding:12px 20px 8px 8px">
      <a href="#home/${R.chain}" class="iconbtn" aria-label="条件に戻る">${ICON.back}</a>
      <div class="jp" style="display:flex;flex-direction:column;gap:2px">
        <h1 style="margin:0;font-size:18px;font-weight:700">${R.budget}円で、バランスよく</h1>
        <span style="font-size:12px;color:var(--sub)">${esc(ch.name)} ・ ${list.length}件の組み合わせが見つかりました${R.page > 1 ? `（${R.page}回目の案）` : ''}</span>
      </div>
    </header>
    <div style="position:relative;padding:0 20px 12px">
      <a href="#home/${R.chain}" class="jp" style="min-height:48px;padding:6px 6px 6px 14px;border-radius:16px;background:#fff;border:1px solid var(--line);display:flex;align-items:center;gap:8px;color:var(--ink);text-decoration:none">
        <span style="flex-grow:1;display:flex;gap:6px;flex-wrap:wrap">
          <span class="chip g">${R.budget}円${R.limit > R.budget ? ` ＋${R.limit - R.budget}円OK` : ''}</span><span class="chip">${E.MEALS[R.meal].label}</span>${R.mood ? `<span class="chip">${R.mood.label}</span>` : ''}<span class="chip">${g.label}</span>
        </span>
        <span style="height:36px;padding:0 12px;border-radius:10px;background:var(--sep);display:flex;align-items:center;gap:4px;font-size:13px;font-weight:700;white-space:nowrap">${ICON.edit}条件を変更</span>
      </a>
    </div>
    ${list.length ? `<div style="position:relative;padding:0 20px 14px">
      <div class="seg" role="tablist" aria-label="並び順">
        ${[['balance','バランス順'],['cheap','安い順'],['protein','たんぱく質']].map(([k,l]) => `<button role="tab" data-act="sort" data-k="${k}" aria-selected="${state.sort===k}">${l}</button>`).join('')}
      </div>
    </div>` : ''}
    <div style="position:relative;display:flex;flex-direction:column;gap:14px;padding:0 20px">${list.length ? cards : empty}</div>
    <div style="position:relative;padding:16px 20px calc(24px + env(safe-area-inset-bottom));display:flex;flex-direction:column;gap:10px">
      ${rest > 0 ? `<button class="outline" data-act="showall">#4以降を見る（${rest}件）</button>` : ''}
      ${list.length ? `<button class="outline" data-act="more" style="display:flex;align-items:center;justify-content:center;gap:8px"><svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M20 11a8 8 0 1 0-2.3 5.7"/><path d="M20 4v7h-7"/></svg>ほかの案を見る</button>
      <span class="jp" style="font-size:12px;color:var(--sub);text-align:center">今出ているメインを除いて、次の候補を出します</span>` : ''}
      ${R.page > 1 ? `<button data-act="restart" class="jp" style="height:44px;border:none;background:none;color:var(--green-ink);font-size:14px;font-weight:700;cursor:pointer">最初の案に戻す</button>` : ''}
    </div>
  </div>`;
}

// 詳細で使う組み合わせ（r=結果、s=保存）
function getEntry(src, id){
  if (src === 'r') { const c = state.res && state.res.list[+id]; return c ? { c, meal: state.res.meal, budget: state.res.budget, limit: state.res.limit } : null; }
  const s = state.saved.find(x => x.id === id); if (!s || !state.chains[s.chain]) return null;
  return { c: makeCombo(s.chain, s.items, s.meal, s.budget), meal: s.meal, budget: s.budget, limit: s.budget + allowance(), saved: s };
}
function rankOf(c){ const i = sortedResults().indexOf(c); return i >= 0 ? i + 1 : null; }

function viewDetail(src, id){
  const en = getEntry(src, id); if (!en) return viewMissing();
  const { c, meal, budget } = en, ch = state.chains[c.chain], t = mealTarget(meal), saved = isSaved(c.key), rank = src === 'r' ? rankOf(c) : null;
  const rest = budget - c.price;
  const nut = (label, v, target, color) => {
    const done = (label === 'たんぱく質' || label === '食物繊維') && v >= target;
    return `<div style="display:flex;flex-direction:column;gap:6px">
      <div style="display:flex;justify-content:space-between;font-size:13px"><span style="font-weight:700">${label}</span><span style="color:var(--sub)"><b class="num" style="color:var(--ink)">${r0(v)}</b> / ${r0(target)}g${done ? ' <b style="color:var(--green-ink);margin-left:4px">達成</b>' : ''}</span></div>
      <div class="bar8"><i class="grow" style="width:${Math.min(100, v/(target||1)*100)}%;background:${color}"></i></div>
    </div>`;
  };
  const rows = c.items.map((it, k) => `
    <div style="display:flex;align-items:center;gap:14px;padding:8px 0;${k < c.items.length-1 ? 'border-bottom:1px solid var(--sep)' : ''}">
      ${pic(it, 'width:72px;height:72px;flex-shrink:0;border-radius:14px;align-items:center;padding:4px;font-size:10px', c.chain, true)}
      <div style="flex-grow:1;min-width:0;display:flex;flex-direction:column;gap:3px">
        <span class="jp" style="font-size:15px;font-weight:700;line-height:1.35">${esc(nameOf(it))}</span>
        ${it.parts ? `<span class="jp" style="font-size:12px;color:var(--sub2)">${esc(it.parts.join(' ＋ '))}</span>` : ''}
        <span style="font-size:12px;color:var(--sub)">${r0(it.kcal)}kcal ・ P ${r0(it.p)}g${it.pfc_est ? '（推定）' : ''}</span>
      </div>
      <span style="font-size:17px;font-weight:700;white-space:nowrap">${r0(it.price)}<span class="jp" style="font-size:12px">円</span></span>
      <a class="swapbtn" href="#swap/${src}/${encodeURIComponent(id)}/${k}" aria-label="${esc(nameOf(it))}を差し替え">${ICON.swap}</a>
    </div>`).join('');
  return `<div class="screen">${DECO}
    <header style="position:relative;display:flex;align-items:center;gap:4px;padding:12px 20px 12px 8px">
      <a href="${src === 'r' ? '#results' : '#saved'}" class="iconbtn" aria-label="${src === 'r' ? '提案結果' : '保存した1食'}に戻る">${ICON.back}</a>
      <span class="jp" style="font-size:15px;font-weight:600;color:var(--sub2)">組み合わせ詳細</span>
    </header>
    <div class="rise" style="position:relative;padding:4px 20px 16px;display:flex;flex-direction:column;gap:8px">
      <div style="display:flex;gap:6px;flex-wrap:wrap">${rank ? `<span class="chip rank" style="padding:3px 9px;border-radius:8px">#${rank}</span>` : ''}${tagsOf(c).map(x => `<span class="chip" style="background:#E6EDE7">${esc(x)}</span>`).join('')}<span class="chip" style="background:#E6EDE7">${E.MEALS[meal].label}</span></div>
      <h1 class="jp" style="margin:0;font-size:21px;font-weight:700;line-height:1.4">${esc(comboName(c))}</h1>
    </div>
    <div class="rise" style="--d:.1s;position:relative;display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px;padding:0 20px">
      <div class="card" style="padding:16px;display:flex;flex-direction:column;align-items:center;gap:8px">
        <span class="jp" style="align-self:flex-start;font-size:13px;font-weight:700;color:var(--green)">予算</span>
        <div style="position:relative;width:84px;height:84px">${ring(84, c.price/budget)}<span style="position:absolute;inset:0;display:flex;align-items:center;justify-content:center;font-size:20px;font-weight:800;letter-spacing:-0.03em">${r0(c.price)}</span></div>
        <span class="jp" style="font-size:12px;color:var(--sub)">${budget}円中 ・ ${rest >= 0 ? `<b style="color:var(--green-ink)">あと${r0(rest)}円</b>` : `<b style="color:var(--over-ink)">＋${r0(-rest)}円</b>`}</span>
      </div>
      <div class="card" style="padding:16px;display:flex;flex-direction:column;align-items:center;gap:8px">
        <span class="jp" style="align-self:flex-start;font-size:13px;font-weight:700;color:var(--green)">バランス</span>
        <div style="position:relative;width:84px;height:84px">${ring(84, c.bal/100)}<span style="position:absolute;inset:0;display:flex;align-items:center;justify-content:center;font-size:20px;font-weight:800;letter-spacing:-0.03em">${c.bal}</span></div>
        <span class="jp" style="font-size:12px;color:var(--sub)">${c.bal >= 80 ? '目標に近いPFC' : c.bal >= 60 ? 'まずまずのPFC' : '目標から少し遠い'}</span>
      </div>
    </div>
    ${scoreBreakdown(c)}
    <section class="rise card" style="--d:.2s;position:relative;margin:14px 20px 0;padding:12px 12px 4px 16px">
      <div class="jp" style="display:flex;align-items:center;justify-content:space-between;padding-right:4px"><h2 style="margin:0;font-size:15px;font-weight:700">中身</h2><span style="font-size:12px;color:var(--sub)">⇄ で1品だけ差し替え</span></div>
      ${rows}
    </section>
    <section class="rise card" style="--d:.3s;position:relative;margin:14px 20px 16px;padding:18px 16px;display:flex;flex-direction:column;gap:16px">
      <div class="jp" style="display:flex;align-items:baseline;justify-content:space-between"><h2 style="margin:0;font-size:15px;font-weight:700">栄養</h2><span style="font-size:12px;color:var(--sub)">${E.MEALS[meal].label}の目標に対して</span></div>
      ${ch && ch.pfcEstimated ? '<span class="jp" style="font-size:12px;color:var(--over-ink);background:var(--over-bg);padding:6px 10px;border-radius:8px">PFCは外部サイトの推定値です（カロリーは公式）</span>' : ''}
      <div style="display:flex;flex-direction:column;gap:8px">
        <div style="display:flex;justify-content:space-between;align-items:baseline"><span class="jp" style="font-size:14px;font-weight:700">エネルギー</span><span style="font-size:13px;color:var(--sub)"><b style="font-size:20px;color:var(--ink)">${r0(c.kcal)}</b> / ${r0(t.kcal)}kcal</span></div>
        <div class="bar8" style="height:10px;border-radius:5px"><i class="grow" style="width:${Math.min(100, c.kcal/t.kcal*100)}%;height:10px;border-radius:5px;background:var(--green)"></i></div>
      </div>
      <div class="jp" style="display:flex;flex-direction:column;gap:14px">
        ${nut('たんぱく質', c.p, t.P, 'var(--p)')}
        ${nut('脂質', c.f, t.F, 'var(--f)')}
        ${nut('炭水化物', c.c, t.C, 'var(--c)')}
        ${c.fiber != null ? nut('食物繊維', c.fiber, t.fiber, 'var(--fib)') : '<span style="font-size:12px;color:var(--sub)">食物繊維：このお店は公式の表示がないため計算していません</span>'}
      </div>
    </section>
    <div class="bottombar" style="display:flex;gap:10px;padding-bottom:calc(20px + env(safe-area-inset-bottom))">
      <button data-act="save-detail" data-src="${src}" data-id="${esc(id)}" aria-pressed="${saved}" style="width:112px;height:58px;flex-shrink:0;border-radius:18px;border:1.5px solid ${saved?'var(--green)':'var(--line2)'};background:${saved?'var(--green-bg)':'#fff'};color:${saved?'var(--green-ink)':'var(--ink)'};display:flex;align-items:center;justify-content:center;gap:6px;font-family:'Noto Sans JP',sans-serif;font-size:15px;font-weight:700;cursor:pointer">${ICON.bookmark(saved)}${saved?'保存済み':'保存'}</button>
      <a class="primary" href="${src === 'r' ? '#results' : '#saved'}" style="height:58px;font-size:16px">${src === 'r' ? 'ほかの候補を見る' : '保存した1食に戻る'}${ICON.chev}</a>
    </div>
  </div>`;
}

// スコアの内訳（項目ごとの得点と、目標からのずれの一言）
function scoreNote(x){
  const pc = v => (v > 0 ? '+' : '') + Math.round(v * 100) + '%';
  if (x.key === 'P') return x.diff >= 0 ? (x.keep < 1 ? `多め ${pc(x.diff)}` : '目標達成') : `少なめ ${pc(x.diff)}`;
  if (x.key === 'fiber') return x.short > 0.05 ? `あと${(Math.round(x.short * 10) / 10).toFixed(1)}g` : '目標達成';
  if (x.got >= x.max || Math.abs(x.diff) < 0.015) return 'ほぼ目標';
  return (x.diff > 0 ? '多め ' : '少なめ ') + pc(x.diff);
}
function scoreBreakdown(c){
  if (!c.parts) return '';
  const rows = c.parts.map(x => `<div style="display:grid;grid-template-columns:5.5em 1fr 3.6em;align-items:center;gap:10px;font-size:13px">
      <span class="jp" style="font-weight:700">${x.label}</span>
      <span style="display:flex;flex-direction:column;gap:4px"><span class="bar8" style="height:6px"><i class="grow" style="width:${x.max ? x.got / x.max * 100 : 0}%;height:6px;background:${x.got >= x.max ? 'var(--green)' : x.got / (x.max || 1) >= 0.6 ? '#7FB08F' : 'var(--over-ink)'}"></i></span>
        <span class="jp" style="font-size:11px;color:var(--sub)">${scoreNote(x)}</span></span>
      <span style="text-align:right;color:var(--sub)"><b style="color:var(--ink);font-size:15px">${x.got}</b>/${x.max}</span>
    </div>`).join('');
  const noFiber = !c.parts.some(x => x.key === 'fiber');
  return `<section class="rise card" style="--d:.15s;position:relative;margin:14px 20px 0;padding:16px;display:flex;flex-direction:column;gap:12px">
      <div class="jp" style="display:flex;align-items:baseline;justify-content:space-between"><h2 style="margin:0;font-size:15px;font-weight:700">スコアの内訳</h2><span style="font-size:12px;color:var(--sub)">目標からずれた分だけ減点</span></div>
      ${rows}
      ${noFiber ? '<span class="jp" style="font-size:11px;color:var(--sub)">食物繊維はデータがないため、ほかの項目で100点に換算しています</span>' : ''}
    </section>`;
}

// 1品だけ差し替え（詳細の上にシートを重ねる）
let swapPick = null, swapData = null;
function viewSwap(src, id, k){
  const en = getEntry(src, id); if (!en || !en.c.items[k]) return viewMissing();
  const { c, meal, budget, limit } = en, ch = state.chains[c.chain], cur = c.items[k];
  const key = `${src}|${id}|${k}`;
  if (!swapData || swapData.key !== key) {
    const r = E.swapCandidates(ch, c.items, +k, { meal, budget, limit, profile:profile(), ratio:state.ratio });
    swapData = { key, rows: [r.current, ...r.candidates] };
    swapPick = cur.id;
  }
  const rows = swapData.rows, pick = rows.find(x => x.item.id === swapPick) || rows[0];
  const after = makeCombo(c.chain, pick.items, meal, budget), changed = pick.item.id !== cur.id, rest = budget - after.price;
  // 理由の一言：良くなるときは良くなった点、悪くなるときは目標から離れた点
  const t0 = mealTarget(meal), up = after.bal >= c.bal;
  const why = !changed ? '今の組み合わせ' : up
    ? (after.p > c.p + 2 ? 'たんぱく質が増えて ↑' : (after.fiber || 0) > (c.fiber || 0) + 0.5 ? '食物繊維が増えて ↑' : Math.abs(after.kcal - t0.kcal) < Math.abs(c.kcal - t0.kcal) ? 'カロリーが目標に近づいて ↑' : 'PFCが目標に近づいて ↑')
    : (after.p < c.p - 2 ? 'たんぱく質が減って ↓' : Math.abs(after.kcal - t0.kcal) > Math.abs(c.kcal - t0.kcal) ? 'カロリーが目標から離れて ↓' : 'PFCが目標から離れて ↓');
  const conbini = c.chain === 'seven' || c.chain === 'lawson';
  const g = conbini && cur.genre ? GENRE[cur.genre] : '';
  const label = `同じお店${g ? '・' + g : ''}から、予算${limit > budget ? '＋' + (limit - budget) + '円' : ''}までで選べます`;
  const list = rows.map(row => {
    const it = row.item, isCur = it.id === cur.id;
    const dp = it.price - cur.price, nb = balanceOf(row, meal).score, db = nb - c.bal;
    const meta = [isCur ? 'いまの商品' : null, it.parts ? (it.role === '__mosset' ? it.parts : it.parts.slice(1)).join('・') : null, `${r0(it.kcal)}kcal`, `P ${r0(it.p)}g`, it.fiber >= 2 ? `食物繊維 ${r0(it.fiber)}g` : null].filter(Boolean).join(' ・ ');
    return `<label class="cand">
      <input type="radio" name="swap" data-act="pick" data-id="${esc(it.id)}" ${pick.item.id===it.id?'checked':''} aria-label="${esc(nameOf(it))} ${r0(it.price)}円">
      ${pic(it, 'width:52px;height:52px;flex-shrink:0;border-radius:12px;align-items:center;padding:3px;font-size:10px', c.chain, true)}
      <span style="flex-grow:1;min-width:0;display:flex;flex-direction:column;gap:3px">
        <span class="jp" style="font-size:15px;font-weight:700;line-height:1.35">${esc(nameOf(it))}</span>
        <span class="jp" style="font-size:12px;color:var(--sub)">${esc(meta)}</span>
      </span>
      <span style="display:flex;flex-direction:column;align-items:flex-end;gap:4px;flex-shrink:0">
        <span style="font-size:16px;font-weight:800">${r0(it.price)}<span class="jp" style="font-size:11px;font-weight:700">円</span></span>
        ${isCur ? '<span class="chip n">現在</span>' : `<span class="jp" style="display:flex;flex-direction:column;align-items:flex-end;gap:2px"><span style="font-size:13px;font-weight:700;color:${dp<=0?'var(--green-ink)':'var(--over-ink)'}">${r0(dp)===0?'±0':(dp<0?'−':'＋')+Math.abs(r0(dp))}円</span><span style="font-size:11px;font-weight:700;color:${db>=0?'var(--green-ink)':'var(--over-ink)'}">バランス ${db>=0?'+':'−'}${Math.abs(db)} ${db>=0?'↑':'↓'}</span></span>`}
      </span>
      <span class="radio" aria-hidden="true"></span>
    </label>`;
  }).join('');
  return viewDetail(src, id) + `
  <div class="overlay" data-act="swap-close" aria-hidden="true"></div>
  <div class="sheet" role="dialog" aria-modal="true" aria-labelledby="swapTitle"><div>
    <div aria-hidden="true" style="align-self:center;width:40px;height:5px;border-radius:3px;background:#C5CFC7;margin:10px 0 4px;flex-shrink:0"></div>
    <div style="display:flex;align-items:center;justify-content:space-between;gap:8px;padding:4px 12px 8px 20px">
      <div class="jp" style="display:flex;flex-direction:column;gap:2px;min-width:0">
        <h1 id="swapTitle" tabindex="-1" style="margin:0;font-size:19px;font-weight:700;line-height:1.35">${esc(nameOf(cur))}を差し替え</h1>
        <span style="font-size:12px;color:var(--sub)">${esc(label)}</span>
      </div>
      <button class="iconbtn" data-act="swap-close" aria-label="閉じる" style="background:#E6EDE7">${ICON.close}</button>
    </div>
    <div style="margin:4px 20px 14px;display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:10px" aria-live="polite">
      <div class="card" style="border-radius:16px;padding:12px 14px;display:flex;flex-direction:column;gap:4px">
        <span class="jp" style="font-size:12px;font-weight:700;color:var(--green)">予算</span>
        <span style="display:flex;align-items:baseline;gap:6px">${changed ? `<span style="font-size:14px;color:var(--sub);text-decoration:line-through">${r0(c.price)}</span><span style="font-size:12px;color:var(--sub)">→</span>` : ''}<span style="font-size:24px;font-weight:800;letter-spacing:-0.02em">${r0(after.price)}</span><span class="jp" style="font-size:12px;font-weight:700">円</span></span>
        <span class="jp" style="font-size:12px;font-weight:700;color:${rest>=0?'var(--green-ink)':'var(--over-ink)'}">${rest>=0?`あと${r0(rest)}円`:`＋${r0(-rest)}円（許容内）`}</span>
      </div>
      <div class="card" style="border-radius:16px;padding:12px 14px;display:flex;flex-direction:column;gap:4px">
        <span class="jp" style="font-size:12px;font-weight:700;color:var(--green)">バランス</span>
        <span style="display:flex;align-items:baseline;gap:6px">${changed ? `<span style="font-size:14px;color:var(--sub);text-decoration:line-through">${c.bal}</span><span style="font-size:12px;color:var(--sub)">→</span>` : ''}<span class="${changed?'pulse':''}" style="font-size:24px;font-weight:800;letter-spacing:-0.02em">${after.bal}</span></span>
        <span class="jp" style="font-size:12px;font-weight:700;color:${after.bal>=c.bal?'var(--green-ink)':'var(--over-ink)'}">${why}</span>
      </div>
    </div>
    <div role="radiogroup" aria-label="差し替え候補" style="flex-grow:1;overflow-y:auto;display:flex;flex-direction:column;gap:8px;padding:0 20px 16px">${list}
      ${rows.length < 2 ? '<p class="jp" style="margin:4px 0;font-size:13px;color:var(--sub);text-align:center">予算内で差し替えられる商品がありません</p>' : ''}
    </div>
    <div style="padding:12px 20px calc(20px + env(safe-area-inset-bottom));background:#fff;border-top:1px solid var(--line);display:flex;gap:10px">
      <button data-act="swap-close" style="width:112px;height:58px;flex-shrink:0;border-radius:18px;border:1px solid var(--line2);background:#fff;font-family:'Noto Sans JP',sans-serif;font-size:15px;font-weight:700;cursor:pointer">やめる</button>
      <button class="primary" data-act="swap-ok" data-src="${src}" data-id="${esc(id)}" data-k="${k}" style="height:58px;font-size:16px">${ICON.ok}この内容で決定</button>
    </div>
  </div></div>`;
}

function agoText(ts){
  const d = Math.floor((Date.now() - ts) / 86400000);
  if (d < 1) return '今日'; if (d < 7) return `${d}日前`; if (d < 30) return `${Math.floor(d/7)}週間前`; return `${Math.floor(d/30)}か月前`;
}
function viewSaved(){
  const b = state.lastBudget;
  const all = state.saved.filter(s => state.chains[s.chain]).map(s => ({ s, c: makeCombo(s.chain, s.items, s.meal, s.budget) }));
  const list = all.filter(({c}) => (state.savedFilter === 'all' || c.chain === state.savedFilter) && (!state.savedFit || c.price <= b + allowance()));
  const used = [...new Set(state.saved.map(s => s.chain))].filter(k => state.chains[k]);
  const filters = [['all','すべて'], ...used.map(k => [k, SHORT[k] || state.chains[k].name])]
    .map(([k,l]) => `<button class="filter" data-act="sfilter" data-k="${k}" aria-pressed="${state.savedFilter===k}">${esc(l)}</button>`).join('');
  const rows = list.map(({s, c}, i) => {
    const over = c.price - b;
    const tag = over <= 0 ? '<span class="chip g" style="font-size:11px">予算内</span>'
      : over <= ALLOW ? `<span class="chip o" style="font-size:11px">許容 ＋${r0(over)}円</span>`
      : `<span class="chip n" style="font-size:11px">今日は＋${r0(over)}円</span>`;
    return `<a class="srow rise" style="--d:${(Math.min(i, 6)*.07).toFixed(2)}s" href="#detail/s/${encodeURIComponent(s.id)}">
      ${pic(c.items[0], `width:96px;height:96px;flex-shrink:0;border-radius:14px;align-items:center;padding:4px;opacity:${over > ALLOW ? .62 : 1}`, c.chain, true)}
      <div style="flex-grow:1;min-width:0;display:flex;flex-direction:column;gap:6px">
        <div class="jp" style="display:flex;align-items:center;justify-content:space-between;gap:6px"><span style="font-size:12px;font-weight:600;color:#3B4A40">${esc(state.chains[c.chain].name)} ・ ${E.MEALS[s.meal].label}</span><span style="font-size:11px;color:var(--sub)">${agoText(s.savedAt)}</span></div>
        <span class="jp" style="font-size:15px;font-weight:700;line-height:1.35;display:-webkit-box;-webkit-line-clamp:2;-webkit-box-orient:vertical;overflow:hidden">${esc(comboName(c))}</span>
        <div style="display:flex;align-items:center;justify-content:space-between;margin-top:auto">
          <div style="display:flex;align-items:baseline;gap:8px"><span style="font-size:20px;font-weight:800;letter-spacing:-0.02em">${r0(c.price)}<span class="jp" style="font-size:12px;font-weight:700">円</span></span>${tag}</div>
          <span style="display:flex;align-items:center;gap:4px;font-size:13px;font-weight:800">${ring(38, c.bal/100, 22)}${c.bal}</span>
        </div>
      </div>
    </a>`;
  }).join('');
  const empty = `<div class="card jp" style="padding:24px;text-align:center;color:var(--sub);font-size:14px;line-height:1.7">${state.saved.length ? '条件に合う保存はありません。' : 'まだ保存した1食はありません。<br>提案結果の右上のしおりで保存できます。'}</div>`;
  return `<div class="screen">${DECO}
    <header style="position:relative;padding:20px 20px 12px" class="jp">
      <h1 style="margin:0;font-size:24px;font-weight:700">保存した1食</h1>
      <span style="font-size:12px;color:var(--sub)">${state.saved.length}件 ・ タップで詳細</span>
    </header>
    <div role="group" aria-label="お店で絞り込む" style="position:relative;display:flex;gap:8px;padding:0 20px 12px;overflow-x:auto">${filters}</div>
    <label class="switchrow card" style="position:relative;margin:0 20px 14px;padding:8px 12px 8px 14px;min-height:52px;border-radius:16px">
      <svg aria-hidden="true" width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#178A4F" stroke-width="2" stroke-linecap="round"><circle cx="12" cy="12" r="9"/><path d="M9 12h6"/></svg>
      <span style="flex-grow:1;font-size:14px;font-weight:700">今日の予算（<span class="num">${b}</span>円）に合うものだけ</span>
      <input type="checkbox" role="switch" data-act="sfit" ${state.savedFit?'checked':''}>
      <span class="sw" aria-hidden="true"><i>${ICON.check}</i></span>
    </label>
    <div style="position:relative;display:flex;flex-direction:column;gap:10px;padding:0 20px 20px">${list.length ? rows : empty}</div>
    ${tabs('saved')}
  </div>`;
}

// TODO(未確定): 「履歴」タブの画面は未確定。中身は作らずに置いておく
function viewHistory(){
  return `<div class="screen">${DECO}
    <header class="jp" style="position:relative;padding:20px 20px 12px"><h1 style="margin:0;font-size:24px;font-weight:700">履歴</h1></header>
    <div class="card jp" style="position:relative;margin:0 20px;padding:24px;text-align:center;color:var(--sub);font-size:14px;line-height:1.7">履歴の画面は準備中です。</div>
    ${tabs('history')}
  </div>`;
}

let draft = null; // プロフィール編集中の値
const dayPct = p => { const d = E.dailyTarget(p); return pct(d); };
function viewProfile(){
  const pr = draft, first = !state.profile, d = E.dailyTarget(pr);
  const goal = Object.entries(GOALS).map(([k,g]) => `<label class="goal">
      <input type="radio" name="goal" data-act="pf" data-k="goal" value="${k}" ${pr.goal===k?'checked':''}>
      <span style="flex-grow:1;display:flex;flex-direction:column;gap:6px">
        <span style="display:flex;align-items:baseline;gap:8px;flex-wrap:wrap"><span style="font-size:15px;font-weight:700">${g.label}</span><span style="font-size:12px;color:var(--sub)">${g.desc}</span></span>
        ${pfcBar(dayPct({ ...pr, goal:k }), 6)}
      </span></label>`).join('');
  const num = (k, label, unit, mode) => `<label style="display:flex;flex-direction:column;gap:6px;font-size:13px;font-weight:700;color:var(--sub2)">${label}
      <span class="field"><input type="text" inputmode="${mode}" data-act="pf" data-k="${k}" value="${pr[k]}" autocomplete="off"><span style="font-size:13px;color:var(--sub);font-weight:400">${unit}</span></span></label>`;
  const seg2 = (k, opts, lbl) => `<div style="display:flex;flex-direction:column;gap:6px">
      <span id="lbl-${k}" style="font-size:13px;font-weight:700;color:var(--sub2)">${lbl}</span>
      <div class="seg" role="group" aria-labelledby="lbl-${k}" style="grid-template-columns:repeat(${opts.length},minmax(0,1fr));height:48px;border-radius:12px">
        ${opts.map(([v,l]) => `<button data-act="pfseg" data-k="${k}" data-v="${v}" aria-pressed="${pr[k]===v}" style="font-size:14px">${l}</button>`).join('')}
      </div></div>`;
  return `<div class="screen jp">${DECO}
    <header style="position:relative;display:flex;align-items:center;gap:4px;padding:12px 20px 12px ${first?'20px':'8px'}">
      ${first ? '' : `<a href="#stores" class="iconbtn" aria-label="ホームに戻る" data-act="pf-back">${ICON.back}</a>`}
      <h1 style="margin:0;font-size:18px;font-weight:700">あなたのバランス設定</h1>
    </header>
    <p style="position:relative;margin:0;padding:0 20px 16px;font-size:13px;color:var(--sub)">最初に一度だけ。あとから変更できます。</p>
    <div style="position:relative;display:flex;flex-direction:column;gap:14px;padding:0 20px 16px">
      <section class="card rise" style="padding:16px;display:flex;flex-direction:column;gap:12px">
        <h2 style="margin:0;font-size:15px;font-weight:700">体格</h2>
        <div style="display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px">
          ${num('height','身長','cm','numeric')}${num('weight','体重','kg','decimal')}${num('age','年齢','歳','numeric')}
          ${seg2('sex', [['male','男性'],['female','女性']], '性別')}
        </div>
        ${seg2('activity', Object.entries(ACTS), '活動量（ふだんの運動・仕事）')}
      </section>
      <section class="card rise" style="--d:.1s;padding:16px;display:flex;flex-direction:column;gap:10px">
        <div style="display:flex;align-items:baseline;justify-content:space-between"><h2 style="margin:0;font-size:15px;font-weight:700">目的</h2><span style="font-size:11px;color:var(--sub)"><span class="num">P F C</span> のバランス</span></div>
        ${goal}
      </section>
      <div class="rise" style="--d:.2s;background:var(--green-bg2);border-radius:20px;padding:14px 16px;display:flex;flex-direction:column;gap:4px" aria-live="polite">
        <span style="font-size:12px;font-weight:700;color:var(--green-ink)">この設定での1食の目標（1日3食で計算）</span>
        <span id="pfTarget" style="font-family:'Sora','Noto Sans JP',sans-serif;font-size:16px;font-weight:700">${targetText(d)}</span>
      </div>
    </div>
    <div class="bottombar" style="display:flex;flex-direction:column;gap:8px;padding-bottom:calc(20px + env(safe-area-inset-bottom))">
      <button class="primary" data-act="pf-save" style="height:58px;font-size:16px">${ICON.ok}この設定で保存</button>
      <span style="text-align:center;font-size:12px;color:var(--sub)">お店の画面の「バランスの目標」からいつでも変更できます</span>
    </div>
  </div>`;
}
const targetText = d => `約${r0(d.kcal/3/10)*10}kcal ・ P ${r0(d.P/3)}g以上 ・ 食物繊維 ${r0(d.fiber/3)}g`;
function viewMissing(msg){
  return `<div class="screen">${DECO}<div class="card jp" style="position:relative;margin:40px 20px;padding:24px;text-align:center;color:var(--sub);font-size:14px;line-height:1.7">${msg || 'この組み合わせは見つかりませんでした。'}<br><a href="#stores">ホームへ戻る</a></div></div>`;
}
function viewLoading(){
  return `<div class="screen"><div class="jp" style="margin:auto;text-align:center;color:var(--sub);font-size:14px;line-height:1.7;padding:24px">${state.error ? 'データを読み込めませんでした。<br>通信を確認して、もう一度開いてください。' : '読み込み中…'}</div></div>`;
}

/* =========================================================
   ルーター・操作
   ========================================================= */
const app = document.getElementById('app');
let pendingHash = null, lastName = '';
function route(){
  if (pendingHash && !location.hash.startsWith('#swap')) { const p = pendingHash; pendingHash = null; if (location.hash !== p) { location.replace(p); return; } }
  const h = location.hash.slice(1) || 'stores';
  const [name, ...a] = h.split('/').map(decodeURIComponent);
  const fromSwap = lastName === 'swap' && name === 'detail';
  lastName = name;
  if (name !== 'profile') draft = null;
  if (name !== 'swap') { swapPick = null; swapData = null; }
  let html;
  if (!state.loaded) html = viewLoading();
  else if (!state.profile && name !== 'profile') { location.replace('#profile'); return; }
  else if (name === 'home') html = viewHome(a[0]);
  else if (name === 'results') html = viewResults();
  else if (name === 'detail') html = viewDetail(a[0], a[1]);
  else if (name === 'swap') html = viewSwap(a[0], a[1], a[2]);
  else if (name === 'saved') html = viewSaved();
  else if (name === 'history') html = viewHistory();
  else if (name === 'photos') html = viewPhotos(a[0], +(a[1] || 0));
  else if (name === 'cat') html = viewCat(a[0]);
  else if (name === 'profile') { if (!draft) draft = { ...profile() }; html = viewProfile(); }
  else html = viewStores();
  const keepScroll = name === 'swap' || fromSwap || app.dataset.keep === '1';
  const y = window.scrollY;
  app.innerHTML = html; app.dataset.keep = '';
  window.scrollTo(0, keepScroll ? y : 0);
  document.body.style.overflow = name === 'swap' ? 'hidden' : '';
  if (name === 'swap') { const f = document.getElementById('swapTitle'); if (f) f.focus({ preventScroll:true }); }
  // 気分のボタンが横にはみ出しているときは、選んでいるものが見える位置へ
  const md = app.querySelector('[data-act=mood][aria-pressed=true]');
  if (md) { const row = md.parentNode; row.scrollLeft = md.offsetLeft - (row.clientWidth - md.offsetWidth) / 2; }
  const q = document.getElementById('q');
  if (q) q.addEventListener('input', () => { state.q = q.value; document.getElementById('storeBody').innerHTML = storeBody(); });
}
// 写真の見直し用（#photos/<お店>/<ページ>）。カードと同じ大きさ（4列・高さ150px）で全商品の写真を並べる
function viewPhotos(ck, pg){
  const ch = state.chains[ck];
  if (!ch) return `<div class="screen" style="padding:16px">${Object.keys(state.chains).map(k => `<a href="#photos/${k}" style="display:inline-block;margin:4px">${esc(state.chains[k].name)}</a>`).join('')}</div>`;
  const seen = new Set(), all = ch.items.filter(i => { const k = i.img || JSON.stringify(i.crop || null) + nameOf(i); if (seen.has(k)) return false; seen.add(k); return true; });
  const per = 60, list = all.slice(pg * per, pg * per + per);
  return `<div class="screen" style="padding:12px"><h1 style="font-size:16px">${esc(ch.name)} ${pg*per+1}〜${pg*per+list.length} / ${all.length}　<a href="#photos/${ck}/${pg+1}">次へ</a></h1>
    <div style="display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:2px">${list.map(it => `<div>${pic(it, 'height:120px;align-items:flex-end;padding-bottom:0', ck, false, true)}<div style="font-size:9px;line-height:1.2;height:22px;overflow:hidden">${esc(nameOf(it))}</div></div>`).join('')}</div></div>`;
}
// 同じ画面のまま描き直す（スクロール位置を保つ）
function rerender(){ app.dataset.keep = '1'; route(); }
const curChain = () => { const m = location.hash.match(/^#home\/([^/]+)/); return m ? m[1] : null; };
const valid = d => d.height >= 100 && d.height <= 250 && d.weight >= 25 && d.weight <= 250 && d.age >= 15 && d.age <= 100;

app.addEventListener('click', e => {
  const el = e.target.closest('[data-act]'); if (!el) return;
  const act = el.dataset.act, ck = curChain();
  if (act === 'budget') { const v = Math.max(100, Math.min(5000, budgetOf(ck, state.meal) + +el.dataset.d)); setBudget(ck, state.meal, v); rerender(); }
  else if (act === 'preset') { setBudget(ck, state.meal, +el.dataset.v); rerender(); }
  else if (act === 'meal') { state.meal = el.dataset.k; rerender(); }
  else if (act === 'mood') { state.mood[ck] = el.dataset.k; rerender(); }
  else if (act === 'more') { if (runSearch(state.res.chain, true)) { route(); window.scrollTo(0, 0); } }
  else if (act === 'restart') { runSearch(state.res.chain); route(); }
  else if (act === 'search') {
    el.disabled = true; el.lastChild.textContent = '考え中…';
    setTimeout(() => { runSearch(el.dataset.k); location.hash = '#results'; }, 30);
  }
  else if (act === 'sort') { state.sort = el.dataset.k; rerender(); }
  else if (act === 'showall') { state.showAll = true; rerender(); }
  else if (act === 'save') { const c = state.res.list[+el.dataset.i]; toggleSave(c, state.res.meal, state.res.budget); rerender(); }
  else if (act === 'save-detail') {
    const en = getEntry(el.dataset.src, el.dataset.id); if (!en) return;
    toggleSave(en.c, en.meal, en.budget);
    if (el.dataset.src === 's' && !isSaved(en.c.key)) { location.hash = '#saved'; return; }
    rerender();
  }
  else if (act === 'swap-close') { history.back(); }
  else if (act === 'swap-ok') {
    const { src, id } = el.dataset, en = getEntry(src, id); if (!en || !swapData) return;
    const row = swapData.rows.find(x => x.item.id === swapPick);
    if (row && row.item.id !== en.c.items[+el.dataset.k].id) {
      const nc = makeCombo(en.c.chain, row.items, en.meal, en.budget);
      if (src === 'r') { state.res.list[+id] = nc; pendingHash = `#detail/r/${id}`; }
      else { const s = en.saved; s.items = row.items.map(snap); s.id = nc.key; persist(); pendingHash = `#detail/s/${encodeURIComponent(s.id)}`; }
      toast('差し替えました');
    }
    history.back();
  }
  else if (act === 'csub') { (state.csub = state.csub || {})[el.dataset.c] = el.dataset.k; rerender(); }
  else if (act === 'sfilter') { state.savedFilter = el.dataset.k; rerender(); }
  else if (act === 'pfseg') { draft[el.dataset.k] = el.dataset.v; rerender(); }
  else if (act === 'pf-save') {
    if (!valid(draft)) { alert('身長・体重・年齢を確認してください（身長100〜250cm、体重25〜250kg、年齢15〜100歳）'); return; }
    state.profile = { ...draft }; store.set('profile', state.profile); state.res = null;
    toast('保存しました'); location.hash = '#stores';
  }
});
app.addEventListener('change', e => {
  const el = e.target, act = el.dataset.act; if (!act) return;
  if (act === 'allow') { state.allowOver = el.checked; persist(); rerender(); }
  else if (act === 'pick') { swapPick = el.dataset.id; rerender(); }
  else if (act === 'sfit') { state.savedFit = el.checked; rerender(); }
  else if (act === 'pf' && el.dataset.k === 'goal') { draft.goal = el.value; rerender(); }
});
app.addEventListener('input', e => {
  const el = e.target; if (el.dataset.act !== 'pf' || el.dataset.k === 'goal') return;
  const v = parseFloat(el.value.replace(/[^\d.]/g, ''));
  if (!isNaN(v)) draft[el.dataset.k] = v;
  if (valid(draft)) document.getElementById('pfTarget').textContent = targetText(E.dailyTarget(draft));
});
document.addEventListener('keydown', e => { if (e.key === 'Escape' && location.hash.startsWith('#swap')) history.back(); });
window.addEventListener('hashchange', route);

/* ---------- 起動：スプラッシュ（約2.5秒、一度だけ）とデータの読み込み ---------- */
(async function(){
  const sp = document.getElementById('splash');
  const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
  route();
  setTimeout(() => { sp.classList.add('out'); setTimeout(() => sp.remove(), 400); }, reduce ? 600 : 2500);
  try {
    const res = await fetch('../food_data.json', { cache: 'no-cache' });
    const data = await res.json();
    state.chains = E.prepare(data); state.updated = data.updated || ''; state.loaded = true;
  } catch (err) { state.error = true; }
  route();
})();

if ('serviceWorker' in navigator && location.protocol === 'https:') {
  window.addEventListener('load', () => navigator.serviceWorker.register('sw.js').catch(() => {}));
}
})();
