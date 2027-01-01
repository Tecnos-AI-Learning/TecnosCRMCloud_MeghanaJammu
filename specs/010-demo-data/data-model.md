# Data Model: the Demo Data

No table, column or migration is new. This file fixes the **content**. The numbers A01, O01 … are only names for this document, the code
and the messages; they are never stored. Every number below was checked by a small calculation outside the project (research.md, R9).

**Numbers**: 8 users, **20** Accounts, **30** Contacts, **40** Opportunities, **20** Leads, **118** Activities.

| Owner | Accounts | Contacts | Opportunities | Leads | Activities on own records | User sees Activities |
|---|---|---|---|---|---|---|
| Ken | 7 | 13 | 16 | 6 | 73 | 73 |
| Rin | 4 | 5 | 8 | 4 | 14 | 14 |
| Mari | 1 | 1 | 2 | 1 | 5 | 92 |
| Taro | 4 | 6 | 7 | 5 | 13 | 13 |
| Nao | 3 | 4 | 5 | 4 | 9 | 9 |
| Jun | 1 | 1 | 2 | 0 | 4 | 26 |
| Sato, Aiko | 0 | 0 | 0 | 0 | 0 | 118 |

## 1. Dates

"Today" is the day of the run in Japan. All times come from one value `now`.

| Written here | Means |
|---|---|
| `today − 12` | 12 days ago |
| `today + 10 (E)` | in 10 days, but at the latest the **last day of this month**. On the last day it is today, so not overdue |
| `today − 3 (S)` | 3 days ago, but at the earliest the **first day of this month**. On the first day it is today |
| `month + 2, day 15` | day 15 of the second month after this one. Days go only up to 25, so the day exists in every month |
| `85 / 4` | created 85 days ago, last change 4 days ago |

Times of a day (Japan): created 10:00, changed and closed 15:00, Activity 17:00, marked as Done 18:00. A time later than `now` becomes `now`. This keeps
the order, so nothing is in the future, also at 00:05. Users were created 400 days ago. Accounts and Contacts: last change = created;
the same for every record with two equal numbers, such as `18 / 18`. A converted
Lead: converted = last change = created time of its Account, Contact and Opportunity.

## 2. Users

| Name | Full name | Reading | Role | Manager | Email |
|---|---|---|---|---|---|
| Aiko | 青木 愛子 | Aoki Aiko | Administrator | – | aiko@example.com |
| Sato | 佐藤 正隆 | Sato Masataka | CEO | – | sato@example.com |
| Mari | 中村 真理 | Nakamura Mari | Sales Manager | – | mari@example.com |
| Jun | 小林 淳 | Kobayashi Jun | Sales Manager | – | jun@example.com |
| Ken | 高橋 健 | Takahashi Ken | Sales Rep | Mari | ken@example.com |
| Rin | 山本 凛 | Yamamoto Rin | Sales Rep | Mari | rin@example.com |
| Taro | 伊藤 太郎 | Ito Taro | Sales Rep | Jun | taro@example.com |
| Nao | 渡辺 奈央 | Watanabe Nao | Sales Rep | Jun | nao@example.com |

## 3. Accounts

Also stored: country 日本, phone `03-0000-0001` to `0020` (by number), website `https://example.com/<first word of the reading>`, one short Japanese
sentence as description. No street and no postal code.

| No. | Name | Reading | Owner | Industry | City | Created (days ago) |
|---|---|---|---|---|---|---|
| A01 | 霧坂精工株式会社 | Kirisaka Seiko | Ken | Manufacturing | 神奈川県川崎市 | 300 |
| A02 | 株式会社ひばり野フーズ | Hibarino Foods | Ken | Retail and Wholesale | 埼玉県さいたま市 | 280 |
| A03 | 月見橋ロジスティクス株式会社 | Tsukimibashi Logistics | Ken | Transport and Logistics | 千葉県船橋市 | 200 |
| A04 | 株式会社あかね雲メディカル | Akanegumo Medical | Ken | Healthcare | 神奈川県横浜市 | 240 |
| A05 | 藤波原建工株式会社 | Fujinamihara Kenko | Ken | Construction and Real Estate | 東京都八王子市 | 190 |
| A06 | 株式会社若葉坂書房 | Wakabazaka Shobo | Ken | Retail and Wholesale | 東京都千代田区 | 210 |
| A07 | 白樺台電子株式会社 | Shirakabadai Denshi | Ken | Manufacturing | 長野県松本市 | 18 |
| A08 | 株式会社すずかけ野薬品 | Suzukakeno Yakuhin | Rin | Healthcare | 東京都文京区 | 260 |
| A09 | 汐音坂運輸株式会社 | Shionezaka Unyu | Rin | Transport and Logistics | 千葉県市川市 | 170 |
| A10 | 株式会社こもれび坂学習社 | Komorebizaka Gakushusha | Rin | Education | 東京都立川市 | 150 |
| A11 | 花籠橋リテール株式会社 | Hanakagobashi Retail | Rin | Retail and Wholesale | 神奈川県藤沢市 | 11 |
| A12 | 株式会社暁橋ホールディングス | Akatsukibashi Holdings | Mari | Finance and Insurance | 東京都港区 | 320 |
| A13 | 雪代原機械株式会社 | Yukishirohara Kikai | Taro | Manufacturing | 新潟県長岡市 | 290 |
| A14 | 株式会社星降る丘ソフト | Hoshifuruoka Soft | Taro | IT and Software | 宮城県仙台市 | 180 |
| A15 | 琥珀川信用サービス株式会社 | Kohakugawa Shinyo Service | Taro | Finance and Insurance | 岩手県盛岡市 | 140 |
| A16 | 株式会社つむぎ丘不動産 | Tsumugioka Fudosan | Taro | Construction and Real Estate | 福島県福島市 | 9 |
| A17 | 風見原農産株式会社 | Kazamihara Nosan | Nao | Other | 青森県弘前市 | 220 |
| A18 | 株式会社ことのね坂印刷 | Kotonezaka Insatsu | Nao | Other | 山形県山形市 | 130 |
| A19 | 緑ヶ淵クリニックサービス株式会社 | Midorigafuchi Clinic Service | Nao | Healthcare | 秋田県秋田市 | 110 |
| A20 | 株式会社天音原エナジー | Amanehara Energy | Jun | Other | 福島県いわき市 | 160 |

## 4. All company names for the web search (D18)

Search each name once, only the name, before the code is written. At most 10 minutes. A name that a real company uses is replaced by one of the
reserve names, here and everywhere in this file. Without the legal form (株式会社) it counts as the same name.

- **Accounts (20)**: 霧坂精工株式会社、株式会社ひばり野フーズ、月見橋ロジスティクス株式会社、株式会社あかね雲メディカル、藤波原建工株式会社、株式会社若葉坂書房、白樺台電子株式会社、株式会社すずかけ野薬品、汐音坂運輸株式会社、株式会社こもれび坂学習社、花籠橋リテール株式会社、株式会社暁橋ホールディングス、雪代原機械株式会社、株式会社星降る丘ソフト、琥珀川信用サービス株式会社、株式会社つむぎ丘不動産、風見原農産株式会社、株式会社ことのね坂印刷、緑ヶ淵クリニックサービス株式会社、株式会社天音原エナジー
- **Only in Leads (16)**: 株式会社朝凪坂製パン、夕霧谷工業株式会社、株式会社ほたる沢観光、銀杏原テクノ株式会社、株式会社はるかぜ台保育サービス、千鳥ヶ淵野設備株式会社、株式会社桜霞橋デザイン、雲雀沢倉庫株式会社、株式会社うぐいす原化粧品、青嵐橋自動車株式会社、株式会社つきのわ谷システム、楓ヶ淵金属株式会社、株式会社ひなた坂食堂、北斗原水産株式会社、株式会社しおさい台ホテル、紅葉淵警備株式会社
- **Reserve (6)**: 株式会社灯籠坂製作所、銀糸橋物産株式会社、株式会社ふくろう淵サービス、茜根原工機株式会社、株式会社こはる沢商事、空蝉橋テック株式会社

## 5. Opportunities

Amounts in yen. Currency JPY. The expected date of a closed deal is its closed date.

| No. | Name | Account | Owner | Stage | Amount | Forecast | Expected | Closed | Created / changed | Special record |
|---|---|---|---|---|---|---|---|---|---|---|
| O01 | 生産管理システムの刷新 (new production system) | A01 | Ken | Negotiation | 12,000,000 | Commit | month + 1, day 20 | – | 85 / 4 | story; Forecast Commit; Negotiation |
| O02 | 店舗在庫クラウドの導入 (stock system for shops) | A02 | Ken | Proposal | 8,000,000 | By stage | month + 2, day 15 | – | 75 / 17 | story with the old open next action (TC-07) |
| O03 | 配送管理システムの導入 (delivery system) | A03 | Ken | Negotiation | 6,400,000 | By stage | today + 10 (E) | – | 60 / 10 | story; Negotiation |
| O04 | 電子カルテ連携基盤の構築 (link for patient records) | A04 | Ken | Proposal | 15,000,000 | By stage | month + 3, day 10 | – | 160 / 7 | 32 Activities (TC-05) |
| O05 | 現場写真管理アプリ (photos of building sites) | A05 | Ken | Discovery | 3,200,000 | By stage | month + 2, day 25 | – | 95 / 95 | quiet 30 |
| O06 | 書店向けPOSの更新 (new tills for bookshops) | A06 | Ken | Proposal | 4,500,000 | By stage | today − 12 | – | 100 / 40 | overdue; quiet 22 |
| O07 | 検査データ管理システム (inspection data) | A07 | Ken | New | 2,800,000 | By stage | month + 4, day 15 | – | 18 / 18 | from Lead L14; quiet 18 |
| O08 | 倉庫の入退室管理 (access to warehouses) | A03 | Ken | New | – | By stage | month + 3, day 20 | – | 50 / 15 | no amount; quiet 15 |
| O09 | 年間保守契約の更新 (yearly maintenance) | A01 | Ken | Negotiation | 3,600,000 | Commit | today − 5 | – | 70 / 26 | overdue, counts in the chart; same amount as O18 |
| O10 | 受発注システムの導入 (order system) | A02 | Ken | Won | 9,800,000 | By stage | = closed | today − 3 (S) | 95 / closed | Won this month |
| O11 | 勤怠管理クラウドの導入 (working hours) | A05 | Ken | Won | 2,400,000 | By stage | = closed | today − 52 | 130 / closed | Won earlier |
| O12 | 会計システムの入れ替え (new accounting) | A06 | Ken | Lost (Price) | 5,000,000 | By stage | = closed | today − 9 | 80 / closed | Lost in the last 30 days |
| O13 | 全社基幹システムの構想 (idea: one system for all) | A01 | Ken | New | 50,000,000 | Not counted | month + 5, day 20 | – | 60 / 9 | Not counted |
| O14 | 分院展開のネットワーク整備 (network for new clinics) | A04 | Ken | New | 7,000,000 | By stage | month + 7, day 15 | – | 70 / 11 | after the last month |
| O15 | 情報セキュリティ診断 (security check) | A04 | Ken | Discovery | 6,000,000 | By stage | month + 5, day 10 | – | 55 / 24 |  |
| O16 | 棚卸し用ハンディ端末 (devices for stocktaking) | A02 | Ken | Proposal | 6,000,000 | By stage | month + 4, day 22 | – | 65 / 20 |  |
| O17 | 調剤在庫システムの導入 (medicine stock) | A08 | Rin | Negotiation | 7,500,000 | Commit | today + 8 (E) | – | 62 / 5 | Negotiation; Commit |
| O18 | 運行管理アプリの導入 (app for drivers) | A09 | Rin | Negotiation | 3,600,000 | By stage | month + 1, day 12 | – | 58 / 11 | Negotiation; same amount as O09 (TC-04) |
| O19 | 学習動画の配信基盤 (learning videos) | A10 | Rin | Proposal | 5,200,000 | By stage | today − 8 | – | 72 / 13 | overdue, second owner |
| O20 | 会員アプリの開発 (app for members) | A11 | Rin | New | 4,000,000 | By stage | month + 2, day 10 | – | 11 / 11 | from Lead L15 |
| O21 | 工場向け安全教育プログラム (safety training) | A01 | Rin | Discovery | 2,000,000 | By stage | month + 3, day 5 | – | 45 / 10 | **Account hidden** from its owner |
| O22 | 服薬指導タブレットの導入 (tablets for pharmacists) | A08 | Rin | Won | 6,200,000 | By stage | = closed | today − 40 | 110 / closed | Won earlier |
| O23 | 車両点検の電子化 (digital vehicle checks) | A09 | Rin | Lost (Competitor) | 1,800,000 | By stage | = closed | today − 60 | 120 / closed | Lost earlier |
| O24 | 教室予約システム (booking of classrooms) | A10 | Rin | Discovery | – | By stage | month + 1, day 25 | – | 30 / 9 | no amount |
| O25 | グループ会計の統合 (one accounting for the group) | A12 | Mari | Proposal | 18,000,000 | By stage | month + 4, day 20 | – | 90 / 6 |  |
| O26 | 経費精算クラウドの導入 (travel costs) | A12 | Mari | Lost (No decision) | 3,000,000 | By stage | = closed | today − 20 | 90 / closed | Lost in the last 30 days |
| O27 | 設備保全システムの導入 (care of machines) | A13 | Taro | Negotiation | 9,000,000 | By stage | month + 1, day 15 | – | 66 / 4 |  |
| O28 | 開発環境のクラウド移行 (move to the cloud) | A14 | Taro | Proposal | 5,500,000 | By stage | today + 12 (E) | – | 47 / 7 |  |
| O29 | 審査業務の電子化 (digital credit checks) | A15 | Taro | Discovery | 11,000,000 | By stage | month + 2, day 24 | – | 52 / 12 |  |
| O30 | 物件情報ポータルの構築 (website for flats) | A16 | Taro | New | 3,000,000 | By stage | month + 2, day 5 | – | 9 / 9 | from Lead L16 |
| O31 | 部品表管理ツールの導入 (lists of parts) | A13 | Taro | Won | 4,200,000 | By stage | = closed | today − 6 (S) | 70 / closed | Won this month |
| O32 | 社内チャットの導入 (chat for the company) | A14 | Taro | Lost (Other) | 1,200,000 | By stage | = closed | today − 75 | 140 / closed | Lost earlier, reason Other with a note |
| O33 | 帳票の電子保管サービス (digital storage of forms) | A15 | Taro | Proposal | 2,600,000 | By stage | today − 15 | – | 88 / 32 | overdue; quiet 20 |
| O34 | 選果ラインの管理システム (sorting of fruit) | A17 | Nao | Proposal | 7,200,000 | Commit | month + 2, day 18 | – | 54 / 8 | Commit |
| O35 | Web入稿システムの導入 (sending print files) | A18 | Nao | Negotiation | 3,900,000 | By stage | today + 5 (E) | – | 42 / 2 |  |
| O36 | 予約受付システムの導入 (booking for clinics) | A19 | Nao | Discovery | 2,200,000 | By stage | month + 4, day 8 | – | 25 / 10 |  |
| O37 | 出荷ラベル発行の自動化 (shipping labels) | A17 | Nao | Won | 1,500,000 | By stage | = closed | today − 65 | 130 / closed |  |
| O38 | 工場見学の予約サイト (booking of factory visits) | A18 | Nao | New | 900,000 | Not counted | month + 3, day 12 | – | 50 / 24 | Not counted; quiet 24 |
| O39 | 電力監視システムの構築 (power monitoring) | A20 | Jun | Proposal | 30,000,000 | By stage | month + 5, day 15 | – | 76 / 13 |  |
| O40 | 蓄電池の遠隔監視 (remote check of batteries) | A20 | Jun | New | 6,000,000 | By stage | month + 6, day 10 | – | 28 / 12 | after the last month |

Each has one short Japanese sentence as description. O07, O20 and O30 have the description of their Lead, as Convert does it.

## 6. Contacts

The owner is the owner of the Account. Email `<mail name>@example.com`, phone `03-0000-0101` to `0130`; C13, C18 and C25 have the phone of their Lead.

| No. | Name | Mail name | Job title | Account | Created (days ago) |
|---|---|---|---|---|---|
| C01 | 黒田 誠一 | kuroda.seiichi | 生産管理部 部長 | A01 | 298 |
| C02 | 三浦 由香 | miura.yuka | 情報システム課 課長 | A01 | 250 |
| C03 | 野村 拓也 | nomura.takuya | 総務部 主任 | A01 | 120 |
| C04 | 石田 美咲 | ishida.misaki | 店舗運営部 課長 | A02 | 200 |
| C05 | 原田 浩二 | harada.koji | 取締役 営業本部長 | A02 | 275 |
| C06 | 上野 彩 | ueno.aya | 商品部 主任 | A02 | 90 |
| C07 | 森本 大輔 | morimoto.daisuke | 配送管理部 部長 | A03 | 195 |
| C08 | 竹内 恵 | takeuchi.megumi | 倉庫課 課長 | A03 | 100 |
| C09 | 松井 隆 | matsui.takashi | 事務長 | A04 | 235 |
| C10 | 平田 千尋 | hirata.chihiro | 医療情報室 室長 | A04 | 165 |
| C11 | 増田 勝 | masuda.masaru | 工事部 部長 | A05 | 185 |
| C12 | 小野寺 薫 | onodera.kaoru | 店舗企画室 室長 | A06 | 205 |
| C13 | 西村 和也 | nishimura.kazuya | 品質保証部 課長 | A07 | 18 |
| C14 | 岡崎 真由 | okazaki.mayu | 薬剤管理課 課長 | A08 | 255 |
| C15 | 大西 亮 | onishi.ryo | 経営企画部 部長 | A08 | 140 |
| C16 | 長谷川 剛 | hasegawa.tsuyoshi | 運行管理課 課長 | A09 | 165 |
| C17 | 菊地 麻衣 | kikuchi.mai | 教材開発部 部長 | A10 | 148 |
| C18 | 杉山 翔 | sugiyama.sho | 販売促進部 主任 | A11 | 11 |
| C19 | 藤原 雅人 | fujiwara.masato | 経理部 部長 | A12 | 310 |
| C20 | 今井 修 | imai.osamu | 設備課 課長 | A13 | 285 |
| C21 | 河野 里奈 | kono.rina | 購買部 主任 | A13 | 100 |
| C22 | 水野 圭 | mizuno.kei | 開発部 部長 | A14 | 175 |
| C23 | 内田 聡子 | uchida.satoko | 審査部 課長 | A15 | 138 |
| C24 | 服部 俊介 | hattori.shunsuke | 事務企画課 主任 | A15 | 90 |
| C25 | 福田 直美 | fukuda.naomi | 営業企画課 課長 | A16 | 9 |
| C26 | 工藤 茂 | kudo.shigeru | 代表取締役 | A17 | 218 |
| C27 | 千葉 亜希 | chiba.aki | 出荷管理課 主任 | A17 | 135 |
| C28 | 本間 勇気 | honma.yuki | 制作部 部長 | A18 | 128 |
| C29 | 須藤 裕子 | sudo.yuko | 受付課 課長 | A19 | 108 |
| C30 | 遠藤 光 | endo.hikaru | 電力事業部 部長 | A20 | 158 |

## 7. Leads

Email `<mail name>@example.com`, phone `03-0000-0201` to `0220`, a Japanese job title and one sentence as description. Converted by the owner.

| No. | Name | Mail name | Company | Owner | Stage | Source | Created / changed | Special |
|---|---|---|---|---|---|---|---|---|
| L01 | 坂口 健太 | sakaguchi.kenta | 株式会社朝凪坂製パン | Ken | New | Website | 2 / 2 |  |
| L02 | 久保 明日香 | kubo.asuka | 夕霧谷工業株式会社 | Ken | New | Exhibition | 6 / 6 |  |
| L03 | 浜田 優 | hamada.yu | 株式会社ほたる沢観光 | Rin | New | Website | 3 / 3 |  |
| L04 | 安藤 啓介 | ando.keisuke | 銀杏原テクノ株式会社 | Taro | New | Email | 1 / 1 |  |
| L05 | 武田 詩織 | takeda.shiori | 株式会社はるかぜ台保育サービス | Nao | New | Phone call | 4 / 4 |  |
| L06 | 吉川 慎吾 | yoshikawa.shingo | 千鳥ヶ淵野設備株式会社 | Ken | Contacted | Referral | 21 / 8 |  |
| L07 | 川村 葵 | kawamura.aoi | 株式会社桜霞橋デザイン | Rin | Contacted | Website | 19 / 10 |  |
| L08 | 大塚 英樹 | otsuka.hideki | 雲雀沢倉庫株式会社 | Mari | Contacted | Referral | 24 / 12 |  |
| L09 | 永井 沙織 | nagai.saori | 株式会社うぐいす原化粧品 | Taro | Contacted | Exhibition | 16 / 7 |  |
| L10 | 菅原 学 | sugawara.manabu | 青嵐橋自動車株式会社 | Nao | Contacted | Phone call | 27 / 9 |  |
| L11 | 石田 美咲 | ishida.misaki | 株式会社ひばり野フーズ | Ken | Qualified | Exhibition | 14 / 5 | matches A02 and C04 |
| L12 | 桑原 徹 | kuwahara.toru | 株式会社つきのわ谷システム | Taro | Qualified | Website | 33 / 11 |  |
| L13 | 飯田 紗希 | iida.saki | 楓ヶ淵金属株式会社 | Nao | Qualified | Referral | 29 / 6 |  |
| L14 | 西村 和也 | nishimura.kazuya | 白樺台電子株式会社 | Ken | Converted | Exhibition | 32 / 18 | → A07, C13, O07 |
| L15 | 杉山 翔 | sugiyama.sho | 花籠橋リテール株式会社 | Rin | Converted | Website | 25 / 11 | → A11, C18, O20 |
| L16 | 福田 直美 | fukuda.naomi | 株式会社つむぎ丘不動産 | Taro | Converted | Referral | 22 / 9 | → A16, C25, O30 |
| L17 | 島田 弘 | shimada.hiroshi | 株式会社ひなた坂食堂 | Ken | Not a fit | Phone call | 48 / 30 | No budget |
| L18 | 北川 奈々 | kitagawa.nana | 北斗原水産株式会社 | Rin | Not a fit | Email | 55 / 26 | No reply |
| L19 | 松尾 豊 | matsuo.yutaka | 株式会社しおさい台ホテル | Taro | Not a fit | Exhibition | 44 / 23 | Other, with a note |
| L20 | 中島 遥 | nakajima.haruka | 紅葉淵警備株式会社 | Nao | Not a fit | Website | 38 / 19 | Wrong contact |

**The match (FR-017)**: L11 has the same company name as A02 and the same email and name as Contact C04. Ken owns all three, so he sees the match with
the Account and with the Contact. No other open Lead matches anything (checked with `app/matching.py`).

## 8. Activities

Letter = type (C Call, V Visit, E Email, N Note), number = days before today. `*` = logged by the manager. All others are logged by the owner.
Types together: 47 Call, 36 Visit, 24 Email, 11 Note. Logged by: Ken 68, Rin 13, Taro 12, Mari 11, Nao 9, Jun 5. Records that are
not in the table (for example O07 and O38) have none.

| Record | Owner | Number | Type and day | Next action |
|---|---|---|---|---|
| O01 | Ken | 7 | C84 V70 E56 V42 V28* E12 C4 | day 4: due today, open |
| O02 | Ken | 7 | V74 C61 E52 V45 C31 V17 E6 | day 45: due today − 38, open |
| O03 | Ken | 6 | C58 V45 E33 V21 C10 E3 | day 3: due today + 3, open |
| O04 | Ken | 32 | 157, 152, 147 … 2 (every 5 days) | day 2: due today + 6, open |
| O05 | Ken | 1 | V30 |  |
| O06 | Ken | 2 | C36 E22 |  |
| O08 | Ken | 1 | C34 |  |
| O09 | Ken | 2 | E26 C12 | day 12: due today − 3, open |
| O10 | Ken | 3 | V50 E33 C20 |  |
| O11 | Ken | 1 | C60 |  |
| O12 | Ken | 2 | V40 C15 |  |
| O13 | Ken | 1 | N27 |  |
| O14 | Ken | 1 | N45 |  |
| O15 | Ken | 2 | C24 V8 |  |
| O16 | Ken | 2 | V20 C10 | day 20: due today − 10, **Done** |
| O17 | Rin | 3 | V40 C19* E5 | day 5: due today, open |
| O18 | Rin | 2 | V29 C11 |  |
| O19 | Rin | 2 | E33 C13 | day 13: due today − 5, open |
| O20 | Rin | 1 | V5 |  |
| O21 | Rin | 1 | C16 |  |
| O22 | Rin | 1 | V48 |  |
| O23 | Rin | 1 | C70 |  |
| O24 | Rin | 1 | C9 |  |
| O25 | Mari | 3 | V50 C25 E6 | day 6: due today + 7, open |
| O26 | Mari | 1 | C30 |  |
| O27 | Taro | 3 | C38 V17* C4 | day 4: due today + 4, open |
| O28 | Taro | 2 | V21 E7 | day 7: due today, open |
| O29 | Taro | 2 | C35 V12 |  |
| O30 | Taro | 1 | C3 |  |
| O31 | Taro | 2 | V40 C22 | day 22: due today − 14, **Done** |
| O32 | Taro | 1 | N82 |  |
| O33 | Taro | 1 | E20 |  |
| O34 | Nao | 2 | V30 C8 |  |
| O35 | Nao | 3 | C28 E14 V2 | day 14: due today − 7, **Done** |
| O36 | Nao | 1 | C10 |  |
| O37 | Nao | 1 | E72 |  |
| O39 | Jun | 2 | V41 C13 |  |
| O40 | Jun | 1 | N12 |  |
| A01 | Ken | 1 | V30 | day 30: due today − 20, **Done** |
| A02 | Ken | 1 | C6 | day 6: due today, open |
| A05 | Ken | 1 | C16 | day 16: due today − 6, open |
| A08 | Rin | 1 | N35 |  |
| A09 | Rin | 1 | C18 |  |
| A12 | Mari | 1 | V8 | day 8: due today + 10, open |
| A13 | Taro | 1 | N26 |  |
| A17 | Nao | 1 | C25 | day 25: due today − 15, **Done** |
| A19 | Nao | 1 | V15 |  |
| A20 | Jun | 1 | N31 |  |

O04: the types repeat in the order C E V E C N C V; the days 132, 97, 62 and 27 are logged by Mari.

**The stories** (short, polite business notes; nothing sensitive about a person; the full texts are only in the code):

- **O01** (A01, Ken): the production system is old and the factory plans by hand. After two visits, a demo and a visit together with Mari, the
  customer agrees with the offer and only waits for the final approval. **Next step**: call 黒田部長 today about the result.
- **O02** (A02, Ken): the shops often run out of goods. 45 days ago 石田課長 asked to see a shop that already uses the system. Ken noted this as
  a next action, **due 38 days ago, and never did it**. The talks went on about the price; 6 days ago the customer asked for the visit again. **Next step**: offer dates for it.
- **O03** (A03, Ken): the delivery plan is made on paper. A test with five trucks went well, and the customer asked for a lower price for the start.
  **Next step**: send the new offer in 3 days.
- **O04** (A04, Ken): a long project over five months: needs, safety of the data, questions of the doctors, a test in one clinic, the offer.
  **Next step**: show the plan of the test to 事務長 in 6 days.

All other records have one to three ordinary notes.

## 9. Special record → which record

| Requirement | Point | Record |
|---|---|---|
| FR-013 | overdue, two owners in Mari's team | O06, O09 (Ken), O19 (Rin); also O33 (Taro) |
| | Negotiation in her team, highest first | O01 12,000,000; O17 7,500,000; O03 6,400,000; O09 and O18 3,600,000 |
| | the same amount | O09 and O18 |
| | without an amount | O08 (Ken), O24 (Rin) |
| | closed in the last 30 days | Won O10, O31; Lost O12, O26 |
| | closed earlier | Won O11, O22, O37; Lost O23, O32 |
| | Account hidden from the owner | O21: owner Rin, Account A01 of Ken |
| FR-014 | By stage / Commit / Not counted, open | O02 / O01 / O13 |
| | overdue with an amount that counts | O06, O09, O19, O33 |
| | open without an amount | O08, O24 |
| | Won this month | O10 (Ken), O31 (Taro) |
| | after the last month of the chart | O14 (Ken), O40 (Jun) |
| FR-015 | histories of five or more | O01 (7), O02 (7), O03 (6) |
| | one of them with the old open next action | O02, due today − 38 |
| | more than 30 Activities | O04 (32) |
| FR-016 | the CEO sees more than 50, every type | 118; section 8 |
| FR-017 | Leads in each stage | New L01–L05, Contacted L06–L10, Qualified L11–L13, Converted L14–L16, Not a fit L17–L20 |
| | converted, with Account, Contact, Opportunity | L14, L15, L16 |
| | open Lead with a visible match | L11 (Ken) → A02 and C04 |
| FR-018 | due today | O01, A02 (Ken), O17 (Rin), O28 (Taro) |
| | overdue | O02, O09, A05 (Ken), O19 (Rin) |
| | later | O03, O04 (Ken), O25, A12 (Mari), O27 (Taro) |
| | Done | O16, A01 (Ken), O31 (Taro), O35, A17 (Nao) |
| | quiet, with days | Ken: O05 30, O06 22, O07 18, O08 15; Taro: O33 20; Nao: O38 24 |
| | open and not quiet | all other open ones, for example O01 |

## 10. The chart

In yen. **The sums are the same on every day**, because the rules (E) and (S) keep each deal in its bar. Checked by hand for 2027-01-15 (normal day),
2027-03-01 (first day) and 2026-12-31 (last day), and by calculation for every day from 2026-12-01 to 2028-03-31. Only the names of the months differ.

| Bar | Ken | Mari (team) | Sato, Aiko |
|---|---|---|---|
| Overdue | 5,850,000 | 8,450,000 | 9,750,000 |
| This month | 14,600,000 | 22,100,000 | 31,975,000 |
| month + 1 | 12,000,000 | 14,700,000 | 21,450,000 |
| month + 2 | 4,800,000 | 5,200,000 | 15,450,000 |
| month + 3 | 7,500,000 | 8,000,000 | 8,000,000 |
| month + 4 | 3,280,000 | 12,280,000 | 12,830,000 |
| month + 5 | 1,500,000 | 1,500,000 | 16,500,000 |
| after the last month (number) | 1 | 1 | 2 |
| without an amount (number) | 1 | 2 | 2 |

How they are made (amount × probability; **C** = Commit, full amount; **W** = Won):

| Bar | Ken | + Mari's team | + the rest for Sato |
|---|---|---|---|
| Overdue | O06 2,250,000 + O09 3,600,000 C | O19 2,600,000 | O33 1,300,000 |
| This month | O10 9,800,000 W + O03 4,800,000 | O17 7,500,000 C | O31 4,200,000 W + O28 2,750,000 + O35 2,925,000 |
| month + 1 | O01 12,000,000 C | O18 2,700,000 | O27 6,750,000 |
| month + 2 | O02 4,000,000 + O05 800,000 | O20 400,000 | O29 2,750,000 + O30 300,000 + O34 7,200,000 C |
| month + 3 | O04 7,500,000 | O21 500,000 | – |
| month + 4 | O07 280,000 + O16 3,000,000 | O25 9,000,000 | O36 550,000 |
| month + 5 | O15 1,500,000 | – | O39 15,000,000 |

The dates on the three days, for the rules that depend on the day:

| Rule | 2027-01-15 | 2027-03-01 | 2026-12-31 |
|---|---|---|---|
| O10 Won, today − 3 (S) | 2027-01-12 | 2027-03-01 | 2026-12-28 |
| O31 Won, today − 6 (S) | 2027-01-09 | 2027-03-01 | 2026-12-25 |
| O03 today + 10 (E) | 2027-01-25 | 2027-03-11 | 2026-12-31 |
| O28 today + 12 (E) | 2027-01-27 | 2027-03-13 | 2026-12-31 |
| O01 month + 1, day 20 | 2027-02-20 | 2027-04-20 | 2027-01-20 |
| O15 month + 5, day 10 | 2027-06-10 | 2027-08-10 | 2027-05-10 |
| O40 month + 6, day 10 | 2027-07-10 | 2027-09-10 | 2027-06-10 |

## 11. What the command removes

`DELETE` in the order Activities, Leads, Opportunities, Contacts, Accounts, `password_change_attempts`, `login_attempts`, users. The manager of each user is
emptied first, because MySQL refuses to delete a manager before the team. `app_locks` and `alembic_version` are not touched.
