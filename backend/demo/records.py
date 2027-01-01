"""The demo data: the values of specs/010-demo-data/data-model.md, sections 2 to 8.

Only values. The numbers (A01, O01, ...) are names for this code and its messages and are never stored. Dates
are rules, counted from the day of the run; build.py works them out. All names are invented.
"""

from typing import NamedTuple

# ---------------------------------------------------------------------------
# The day rules (data-model.md, section 1)


class Today(NamedTuple):
    """`days` after today (before it: below 0). "E": at the latest the last day of this month. "S": at the
    earliest the first day of this month."""

    days: int
    keep: str | None = None


class InMonth(NamedTuple):
    """A day of the month that is `months` after this one. Days only up to 25, so it always exists."""

    months: int
    day: int


# ---------------------------------------------------------------------------
# Section 2


class UserRow(NamedTuple):
    name: str  # also the first part of the email address, in lower case
    full_name: str
    role: str
    manager: str | None = None


USERS = [
    UserRow("Aiko", "青木 愛子", "Administrator"),
    UserRow("Sato", "佐藤 正隆", "CEO"),
    UserRow("Mari", "中村 真理", "Sales Manager"),
    UserRow("Jun", "小林 淳", "Sales Manager"),
    UserRow("Ken", "高橋 健", "Sales Rep", "Mari"),
    UserRow("Rin", "山本 凛", "Sales Rep", "Mari"),
    UserRow("Taro", "伊藤 太郎", "Sales Rep", "Jun"),
    UserRow("Nao", "渡辺 奈央", "Sales Rep", "Jun"),
]

# ---------------------------------------------------------------------------
# Section 3


class AccountRow(NamedTuple):
    number: str
    name: str
    site: str  # the first word of the reading
    owner: str
    industry: str
    city: str
    created: int  # days ago
    description: str


ACCOUNTS = [
    AccountRow("A01", "霧坂精工株式会社", "kirisaka", "Ken", "Manufacturing", "神奈川県川崎市", 300,
               "精密部品の加工と組み立てを行う製造会社です。"),
    AccountRow("A02", "株式会社ひばり野フーズ", "hibarino", "Ken", "Retail and Wholesale", "埼玉県さいたま市", 280,
               "食品スーパーを展開する小売会社です。"),
    AccountRow("A03", "月見橋ロジスティクス株式会社", "tsukimibashi", "Ken", "Transport and Logistics", "千葉県船橋市", 200,
               "企業向けの配送と倉庫の運営を行う物流会社です。"),
    AccountRow("A04", "株式会社あかね雲メディカル", "akanegumo", "Ken", "Healthcare", "神奈川県横浜市", 240,
               "複数のクリニックの運営を支援する会社です。"),
    AccountRow("A05", "藤波原建工株式会社", "fujinamihara", "Ken", "Construction and Real Estate", "東京都八王子市", 190,
               "住宅と店舗の建築工事を請け負う会社です。"),
    AccountRow("A06", "株式会社若葉坂書房", "wakabazaka", "Ken", "Retail and Wholesale", "東京都千代田区", 210,
               "書籍と文具を扱う書店を運営する会社です。"),
    AccountRow("A07", "白樺台電子株式会社", "shirakabadai", "Ken", "Manufacturing", "長野県松本市", 18,
               "電子部品の製造と検査を行う会社です。"),
    AccountRow("A08", "株式会社すずかけ野薬品", "suzukakeno", "Rin", "Healthcare", "東京都文京区", 260,
               "調剤薬局を運営する会社です。"),
    AccountRow("A09", "汐音坂運輸株式会社", "shionezaka", "Rin", "Transport and Logistics", "千葉県市川市", 170,
               "トラックによる地域配送を中心とした運送会社です。"),
    AccountRow("A10", "株式会社こもれび坂学習社", "komorebizaka", "Rin", "Education", "東京都立川市", 150,
               "学習塾の運営と教材の制作を行う会社です。"),
    AccountRow("A11", "花籠橋リテール株式会社", "hanakagobashi", "Rin", "Retail and Wholesale", "神奈川県藤沢市", 11,
               "生活雑貨の店舗を展開する小売会社です。"),
    AccountRow("A12", "株式会社暁橋ホールディングス", "akatsukibashi", "Mari", "Finance and Insurance", "東京都港区", 320,
               "金融関連のグループ会社をまとめる持株会社です。"),
    AccountRow("A13", "雪代原機械株式会社", "yukishirohara", "Taro", "Manufacturing", "新潟県長岡市", 290,
               "産業用機械の設計と製造を行う会社です。"),
    AccountRow("A14", "株式会社星降る丘ソフト", "hoshifuruoka", "Taro", "IT and Software", "宮城県仙台市", 180,
               "業務用ソフトウェアを開発する会社です。"),
    AccountRow("A15", "琥珀川信用サービス株式会社", "kohakugawa", "Taro", "Finance and Insurance", "岩手県盛岡市", 140,
               "信用審査と事務代行のサービスを提供する会社です。"),
    AccountRow("A16", "株式会社つむぎ丘不動産", "tsumugioka", "Taro", "Construction and Real Estate", "福島県福島市", 9,
               "賃貸住宅の仲介と管理を行う不動産会社です。"),
    AccountRow("A17", "風見原農産株式会社", "kazamihara", "Nao", "Other", "青森県弘前市", 220,
               "果物の選別と出荷を行う農産会社です。"),
    AccountRow("A18", "株式会社ことのね坂印刷", "kotonezaka", "Nao", "Other", "山形県山形市", 130,
               "冊子や包装資材の印刷を行う会社です。"),
    AccountRow("A19", "緑ヶ淵クリニックサービス株式会社", "midorigafuchi", "Nao", "Healthcare", "秋田県秋田市", 110,
               "クリニックの受付と事務を支援する会社です。"),
    AccountRow("A20", "株式会社天音原エナジー", "amanehara", "Jun", "Other", "福島県いわき市", 160,
               "太陽光発電所の運営と電力の供給を行う会社です。"),
]

# ---------------------------------------------------------------------------
# Section 5


class OpportunityRow(NamedTuple):
    number: str
    name: str
    account: str
    owner: str
    stage: str
    amount: int | None
    forecast: str
    expected: Today | InMonth | None  # None: the same as closed
    closed: Today | None
    created: int  # days ago
    changed: int | None  # days ago; None: on the closed date
    description: str | None  # None: the description of the Lead it was made from
    lost_reason: str | None = None
    lost_note: str | None = None


OPPORTUNITIES = [
    OpportunityRow("O01", "生産管理システムの刷新", "A01", "Ken", "Negotiation", 12_000_000, "Commit",
                   InMonth(1, 20), None, 85, 4,
                   "手作業の生産計画を自動化し、古い生産管理システムを入れ替える案件です。"),
    OpportunityRow("O02", "店舗在庫クラウドの導入", "A02", "Ken", "Proposal", 8_000_000, "By stage",
                   InMonth(2, 15), None, 75, 17,
                   "店舗の在庫をまとめて把握し、欠品を減らすための案件です。"),
    OpportunityRow("O03", "配送管理システムの導入", "A03", "Ken", "Negotiation", 6_400_000, "By stage",
                   Today(10, "E"), None, 60, 10,
                   "紙で作っている配送計画をシステムに置き換える案件です。"),
    OpportunityRow("O04", "電子カルテ連携基盤の構築", "A04", "Ken", "Proposal", 15_000_000, "By stage",
                   InMonth(3, 10), None, 160, 7,
                   "各クリニックの電子カルテを安全に連携させる基盤を作る案件です。"),
    OpportunityRow("O05", "現場写真管理アプリ", "A05", "Ken", "Discovery", 3_200_000, "By stage",
                   InMonth(2, 25), None, 95, 95,
                   "工事現場の写真を整理し、報告書の作成を楽にする案件です。"),
    OpportunityRow("O06", "書店向けPOSの更新", "A06", "Ken", "Proposal", 4_500_000, "By stage",
                   Today(-12), None, 100, 40,
                   "書店で使っている古いレジを新しいPOSに入れ替える案件です。"),
    OpportunityRow("O07", "検査データ管理システム", "A07", "Ken", "New", 2_800_000, "By stage",
                   InMonth(4, 15), None, 18, 18, None),
    OpportunityRow("O08", "倉庫の入退室管理", "A03", "Ken", "New", None, "By stage",
                   InMonth(3, 20), None, 50, 15,
                   "倉庫への入退室を記録し、安全管理を強化する案件です。"),
    OpportunityRow("O09", "年間保守契約の更新", "A01", "Ken", "Negotiation", 3_600_000, "Commit",
                   Today(-5), None, 70, 26,
                   "現在の設備に関する保守契約を更新する案件です。"),
    OpportunityRow("O10", "受発注システムの導入", "A02", "Ken", "Won", 9_800_000, "By stage",
                   None, Today(-3, "S"), 95, None,
                   "取引先との受発注を電子化する案件です。"),
    OpportunityRow("O11", "勤怠管理クラウドの導入", "A05", "Ken", "Won", 2_400_000, "By stage",
                   None, Today(-52), 130, None,
                   "現場の社員の勤務時間をスマートフォンで記録する案件です。"),
    OpportunityRow("O12", "会計システムの入れ替え", "A06", "Ken", "Lost", 5_000_000, "By stage",
                   None, Today(-9), 80, None,
                   "本部で使っている会計システムを入れ替える案件です。", "Price"),
    OpportunityRow("O13", "全社基幹システムの構想", "A01", "Ken", "New", 50_000_000, "Not counted",
                   InMonth(5, 20), None, 60, 9,
                   "販売、生産、会計を一つのシステムにまとめる構想です。"),
    OpportunityRow("O14", "分院展開のネットワーク整備", "A04", "Ken", "New", 7_000_000, "By stage",
                   InMonth(7, 15), None, 70, 11,
                   "新しく開く分院のネットワークを整える案件です。"),
    OpportunityRow("O15", "情報セキュリティ診断", "A04", "Ken", "Discovery", 6_000_000, "By stage",
                   InMonth(5, 10), None, 55, 24,
                   "院内のシステムと運用の安全性を診断する案件です。"),
    OpportunityRow("O16", "棚卸し用ハンディ端末", "A02", "Ken", "Proposal", 6_000_000, "By stage",
                   InMonth(4, 22), None, 65, 20,
                   "店舗の棚卸しを短い時間で終えるための端末を導入する案件です。"),
    OpportunityRow("O17", "調剤在庫システムの導入", "A08", "Rin", "Negotiation", 7_500_000, "Commit",
                   Today(8, "E"), None, 62, 5,
                   "薬局の薬剤在庫と使用期限を管理するシステムを導入する案件です。"),
    OpportunityRow("O18", "運行管理アプリの導入", "A09", "Rin", "Negotiation", 3_600_000, "By stage",
                   InMonth(1, 12), None, 58, 11,
                   "ドライバーの運行記録をアプリで管理する案件です。"),
    OpportunityRow("O19", "学習動画の配信基盤", "A10", "Rin", "Proposal", 5_200_000, "By stage",
                   Today(-8), None, 72, 13,
                   "生徒が自宅で見られる学習動画の配信基盤を作る案件です。"),
    OpportunityRow("O20", "会員アプリの開発", "A11", "Rin", "New", 4_000_000, "By stage",
                   InMonth(2, 10), None, 11, 11, None),
    OpportunityRow("O21", "工場向け安全教育プログラム", "A01", "Rin", "Discovery", 2_000_000, "By stage",
                   InMonth(3, 5), None, 45, 10,
                   "工場で働く方に向けた安全教育を提供する案件です。"),
    OpportunityRow("O22", "服薬指導タブレットの導入", "A08", "Rin", "Won", 6_200_000, "By stage",
                   None, Today(-40), 110, None,
                   "薬剤師の説明に使うタブレットを各店舗に導入する案件です。"),
    OpportunityRow("O23", "車両点検の電子化", "A09", "Rin", "Lost", 1_800_000, "By stage",
                   None, Today(-60), 120, None,
                   "紙で行っている車両点検の記録を電子化する案件です。", "Competitor"),
    OpportunityRow("O24", "教室予約システム", "A10", "Rin", "Discovery", None, "By stage",
                   InMonth(1, 25), None, 30, 9,
                   "自習室と教室の予約をオンラインで受け付ける案件です。"),
    OpportunityRow("O25", "グループ会計の統合", "A12", "Mari", "Proposal", 18_000_000, "By stage",
                   InMonth(4, 20), None, 90, 6,
                   "グループ各社の会計を一つの仕組みにまとめる案件です。"),
    OpportunityRow("O26", "経費精算クラウドの導入", "A12", "Mari", "Lost", 3_000_000, "By stage",
                   None, Today(-20), 90, None,
                   "出張費などの経費精算を電子化する案件です。", "No decision"),
    OpportunityRow("O27", "設備保全システムの導入", "A13", "Taro", "Negotiation", 9_000_000, "By stage",
                   InMonth(1, 15), None, 66, 4,
                   "工場の設備の点検と修理の記録を管理する案件です。"),
    OpportunityRow("O28", "開発環境のクラウド移行", "A14", "Taro", "Proposal", 5_500_000, "By stage",
                   Today(12, "E"), None, 47, 7,
                   "社内の開発環境をクラウドに移す案件です。"),
    OpportunityRow("O29", "審査業務の電子化", "A15", "Taro", "Discovery", 11_000_000, "By stage",
                   InMonth(2, 24), None, 52, 12,
                   "紙の書類で行っている審査業務を電子化する案件です。"),
    OpportunityRow("O30", "物件情報ポータルの構築", "A16", "Taro", "New", 3_000_000, "By stage",
                   InMonth(2, 5), None, 9, 9, None),
    OpportunityRow("O31", "部品表管理ツールの導入", "A13", "Taro", "Won", 4_200_000, "By stage",
                   None, Today(-6, "S"), 70, None,
                   "製品ごとの部品表を一か所で管理する案件です。"),
    OpportunityRow("O32", "社内チャットの導入", "A14", "Taro", "Lost", 1_200_000, "By stage",
                   None, Today(-75), 140, None,
                   "社内の連絡をチャットにまとめる案件です。", "Other",
                   "自社で開発したチャットを使うことになったため、見送りとなりました。"),
    OpportunityRow("O33", "帳票の電子保管サービス", "A15", "Taro", "Proposal", 2_600_000, "By stage",
                   Today(-15), None, 88, 32,
                   "紙で保管している帳票を電子データで保管する案件です。"),
    OpportunityRow("O34", "選果ラインの管理システム", "A17", "Nao", "Proposal", 7_200_000, "Commit",
                   InMonth(2, 18), None, 54, 8,
                   "果物を選別するラインの稼働状況を管理する案件です。"),
    OpportunityRow("O35", "Web入稿システムの導入", "A18", "Nao", "Negotiation", 3_900_000, "By stage",
                   Today(5, "E"), None, 42, 2,
                   "印刷データをWebで受け付ける仕組みを導入する案件です。"),
    OpportunityRow("O36", "予約受付システムの導入", "A19", "Nao", "Discovery", 2_200_000, "By stage",
                   InMonth(4, 8), None, 25, 10,
                   "クリニックの診察予約をWebで受け付ける案件です。"),
    OpportunityRow("O37", "出荷ラベル発行の自動化", "A17", "Nao", "Won", 1_500_000, "By stage",
                   None, Today(-65), 130, None,
                   "出荷ラベルの作成と印刷を自動化する案件です。"),
    OpportunityRow("O38", "工場見学の予約サイト", "A18", "Nao", "New", 900_000, "Not counted",
                   InMonth(3, 12), None, 50, 24,
                   "印刷工場の見学予約を受け付けるサイトを作る案件です。"),
    OpportunityRow("O39", "電力監視システムの構築", "A20", "Jun", "Proposal", 30_000_000, "By stage",
                   InMonth(5, 15), None, 76, 13,
                   "発電所の発電量と設備の状態を一か所で監視する案件です。"),
    OpportunityRow("O40", "蓄電池の遠隔監視", "A20", "Jun", "New", 6_000_000, "By stage",
                   InMonth(6, 10), None, 28, 12,
                   "各地に置かれた蓄電池の状態を遠隔で確認する案件です。"),
]

# ---------------------------------------------------------------------------
# Section 6. The owner is the owner of the Account.


class ContactRow(NamedTuple):
    number: str
    last_name: str
    first_name: str
    mail_name: str
    job_title: str
    account: str
    created: int  # days ago


CONTACTS = [
    ContactRow("C01", "黒田", "誠一", "kuroda.seiichi", "生産管理部 部長", "A01", 298),
    ContactRow("C02", "三浦", "由香", "miura.yuka", "情報システム課 課長", "A01", 250),
    ContactRow("C03", "野村", "拓也", "nomura.takuya", "総務部 主任", "A01", 120),
    ContactRow("C04", "石田", "美咲", "ishida.misaki", "店舗運営部 課長", "A02", 200),
    ContactRow("C05", "原田", "浩二", "harada.koji", "取締役 営業本部長", "A02", 275),
    ContactRow("C06", "上野", "彩", "ueno.aya", "商品部 主任", "A02", 90),
    ContactRow("C07", "森本", "大輔", "morimoto.daisuke", "配送管理部 部長", "A03", 195),
    ContactRow("C08", "竹内", "恵", "takeuchi.megumi", "倉庫課 課長", "A03", 100),
    ContactRow("C09", "松井", "隆", "matsui.takashi", "事務長", "A04", 235),
    ContactRow("C10", "平田", "千尋", "hirata.chihiro", "医療情報室 室長", "A04", 165),
    ContactRow("C11", "増田", "勝", "masuda.masaru", "工事部 部長", "A05", 185),
    ContactRow("C12", "小野寺", "薫", "onodera.kaoru", "店舗企画室 室長", "A06", 205),
    ContactRow("C13", "西村", "和也", "nishimura.kazuya", "品質保証部 課長", "A07", 18),
    ContactRow("C14", "岡崎", "真由", "okazaki.mayu", "薬剤管理課 課長", "A08", 255),
    ContactRow("C15", "大西", "亮", "onishi.ryo", "経営企画部 部長", "A08", 140),
    ContactRow("C16", "長谷川", "剛", "hasegawa.tsuyoshi", "運行管理課 課長", "A09", 165),
    ContactRow("C17", "菊地", "麻衣", "kikuchi.mai", "教材開発部 部長", "A10", 148),
    ContactRow("C18", "杉山", "翔", "sugiyama.sho", "販売促進部 主任", "A11", 11),
    ContactRow("C19", "藤原", "雅人", "fujiwara.masato", "経理部 部長", "A12", 310),
    ContactRow("C20", "今井", "修", "imai.osamu", "設備課 課長", "A13", 285),
    ContactRow("C21", "河野", "里奈", "kono.rina", "購買部 主任", "A13", 100),
    ContactRow("C22", "水野", "圭", "mizuno.kei", "開発部 部長", "A14", 175),
    ContactRow("C23", "内田", "聡子", "uchida.satoko", "審査部 課長", "A15", 138),
    ContactRow("C24", "服部", "俊介", "hattori.shunsuke", "事務企画課 主任", "A15", 90),
    ContactRow("C25", "福田", "直美", "fukuda.naomi", "営業企画課 課長", "A16", 9),
    ContactRow("C26", "工藤", "茂", "kudo.shigeru", "代表取締役", "A17", 218),
    ContactRow("C27", "千葉", "亜希", "chiba.aki", "出荷管理課 主任", "A17", 135),
    ContactRow("C28", "本間", "勇気", "honma.yuki", "制作部 部長", "A18", 128),
    ContactRow("C29", "須藤", "裕子", "sudo.yuko", "受付課 課長", "A19", 108),
    ContactRow("C30", "遠藤", "光", "endo.hikaru", "電力事業部 部長", "A20", 158),
]

# ---------------------------------------------------------------------------
# Section 7. Converted by the owner.


class LeadRow(NamedTuple):
    number: str
    last_name: str
    first_name: str
    mail_name: str
    company: str
    job_title: str
    owner: str
    stage: str
    source: str
    created: int  # days ago
    changed: int  # days ago
    description: str
    not_a_fit_reason: str | None = None
    not_a_fit_note: str | None = None
    converted_to: tuple[str, str, str] | None = None  # Account, Contact, Opportunity


LEADS = [
    LeadRow("L01", "坂口", "健太", "sakaguchi.kenta", "株式会社朝凪坂製パン", "製造部 主任",
            "Ken", "New", "Website", 2, 2,
            "パン工場の製造記録を電子化したいとのお問い合わせです。"),
    LeadRow("L02", "久保", "明日香", "kubo.asuka", "夕霧谷工業株式会社", "総務部 課長",
            "Ken", "New", "Exhibition", 6, 6,
            "展示会で、社内の備品管理についてご相談をいただきました。"),
    LeadRow("L03", "浜田", "優", "hamada.yu", "株式会社ほたる沢観光", "企画部 主任",
            "Rin", "New", "Website", 3, 3,
            "観光ツアーの予約管理を見直したいとのお問い合わせです。"),
    LeadRow("L04", "安藤", "啓介", "ando.keisuke", "銀杏原テクノ株式会社", "技術部 課長",
            "Taro", "New", "Email", 1, 1,
            "技術文書を社内で共有する仕組みについて資料のご請求がありました。"),
    LeadRow("L05", "武田", "詩織", "takeda.shiori", "株式会社はるかぜ台保育サービス", "運営部 主任",
            "Nao", "New", "Phone call", 4, 4,
            "保護者への連絡をアプリにまとめたいとのお電話をいただきました。"),
    LeadRow("L06", "吉川", "慎吾", "yoshikawa.shingo", "千鳥ヶ淵野設備株式会社", "工事部 課長",
            "Ken", "Contacted", "Referral", 21, 8,
            "設備工事の日程管理について、ご紹介でご相談をいただきました。"),
    LeadRow("L07", "川村", "葵", "kawamura.aoi", "株式会社桜霞橋デザイン", "制作部 主任",
            "Rin", "Contacted", "Website", 19, 10,
            "制作案件の進み具合を見えるようにしたいとのご相談です。"),
    LeadRow("L08", "大塚", "英樹", "otsuka.hideki", "雲雀沢倉庫株式会社", "業務部 部長",
            "Mari", "Contacted", "Referral", 24, 12,
            "倉庫の在庫管理を見直したいと、ご紹介でご相談をいただきました。"),
    LeadRow("L09", "永井", "沙織", "nagai.saori", "株式会社うぐいす原化粧品", "販売部 課長",
            "Taro", "Contacted", "Exhibition", 16, 7,
            "展示会で、販売データの分析についてご興味をお持ちでした。"),
    LeadRow("L10", "菅原", "学", "sugawara.manabu", "青嵐橋自動車株式会社", "整備部 課長",
            "Nao", "Contacted", "Phone call", 27, 9,
            "車両整備の予約をオンラインで受け付けたいとのご相談です。"),
    LeadRow("L11", "石田", "美咲", "ishida.misaki", "株式会社ひばり野フーズ", "店舗運営部 課長",
            "Ken", "Qualified", "Exhibition", 14, 5,
            "展示会で、店舗スタッフの研修動画についてご相談をいただきました。"),
    LeadRow("L12", "桑原", "徹", "kuwahara.toru", "株式会社つきのわ谷システム", "営業部 部長",
            "Taro", "Qualified", "Website", 33, 11,
            "自社製品と組み合わせて使える顧客管理の仕組みをお探しです。"),
    LeadRow("L13", "飯田", "紗希", "iida.saki", "楓ヶ淵金属株式会社", "品質管理部 主任",
            "Nao", "Qualified", "Referral", 29, 6,
            "金属部品の検査記録を電子化したいとのご相談です。"),
    LeadRow("L14", "西村", "和也", "nishimura.kazuya", "白樺台電子株式会社", "品質保証部 課長",
            "Ken", "Converted", "Exhibition", 32, 18,
            "検査データを一か所にまとめ、報告書を自動で作りたいとのご相談です。",
            converted_to=("A07", "C13", "O07")),
    LeadRow("L15", "杉山", "翔", "sugiyama.sho", "花籠橋リテール株式会社", "販売促進部 主任",
            "Rin", "Converted", "Website", 25, 11,
            "会員証とクーポンを一つのアプリにまとめたいとのご相談です。",
            converted_to=("A11", "C18", "O20")),
    LeadRow("L16", "福田", "直美", "fukuda.naomi", "株式会社つむぎ丘不動産", "営業企画課 課長",
            "Taro", "Converted", "Referral", 22, 9,
            "賃貸物件の情報を探しやすく見せるサイトを作りたいとのご相談です。",
            converted_to=("A16", "C25", "O30")),
    LeadRow("L17", "島田", "弘", "shimada.hiroshi", "株式会社ひなた坂食堂", "店舗管理部 課長",
            "Ken", "Not a fit", "Phone call", 48, 30,
            "食堂の注文を電子化したいとのお電話をいただきました。", "No budget"),
    LeadRow("L18", "北川", "奈々", "kitagawa.nana", "北斗原水産株式会社", "営業部 主任",
            "Rin", "Not a fit", "Email", 55, 26,
            "水産物の受注管理について資料のご請求がありました。", "No reply"),
    LeadRow("L19", "松尾", "豊", "matsuo.yutaka", "株式会社しおさい台ホテル", "宿泊部 部長",
            "Taro", "Not a fit", "Exhibition", 44, 23,
            "展示会で、客室の清掃管理についてご相談をいただきました。", "Other",
            "グループ会社が共通のシステムを選ぶことになったため、個別の検討は終了しました。"),
    LeadRow("L20", "中島", "遥", "nakajima.haruka", "紅葉淵警備株式会社", "人事部 主任",
            "Nao", "Not a fit", "Website", 38, 19,
            "警備員の勤務表の作成についてお問い合わせをいただきました。", "Wrong contact"),
]

# ---------------------------------------------------------------------------
# Section 8. C Call, V Visit, E Email, N Note; the number: days before today; *: logged by the manager of the
# owner. The texts are in notes.py.

ACTIVITY_TYPES = {"C": "Call", "V": "Visit", "E": "Email", "N": "Note"}

ACTIVITIES = {
    "O01": "C84 V70 E56 V42 V28* E12 C4",
    "O02": "V74 C61 E52 V45 C31 V17 E6",
    "O03": "C58 V45 E33 V21 C10 E3",
    "O04": "C157 E152 V147 E142 C137 N132* C127 V122 "
           "C117 E112 V107 E102 C97* N92 C87 V82 "
           "C77 E72 V67 E62* C57 N52 C47 V42 "
           "C37 E32 V27* E22 C17 N12 C7 V2",
    "O05": "V30",
    "O06": "C36 E22",
    "O08": "C34",
    "O09": "E26 C12",
    "O10": "V50 E33 C20",
    "O11": "C60",
    "O12": "V40 C15",
    "O13": "N27",
    "O14": "N45",
    "O15": "C24 V8",
    "O16": "V20 C10",
    "O17": "V40 C19* E5",
    "O18": "V29 C11",
    "O19": "E33 C13",
    "O20": "V5",
    "O21": "C16",
    "O22": "V48",
    "O23": "C70",
    "O24": "C9",
    "O25": "V50 C25 E6",
    "O26": "C30",
    "O27": "C38 V17* C4",
    "O28": "V21 E7",
    "O29": "C35 V12",
    "O30": "C3",
    "O31": "V40 C22",
    "O32": "N82",
    "O33": "E20",
    "O34": "V30 C8",
    "O35": "C28 E14 V2",
    "O36": "C10",
    "O37": "E72",
    "O39": "V41 C13",
    "O40": "N12",
    "A01": "V30",
    "A02": "C6",
    "A05": "C16",
    "A08": "N35",
    "A09": "C18",
    "A12": "V8",
    "A13": "N26",
    "A17": "C25",
    "A19": "V15",
    "A20": "N31",
}


class FollowUp(NamedTuple):
    day: int  # the Activity with this day has the next action
    due: int  # days after today (before it: below 0)
    done: bool = False


FOLLOW_UPS = {
    "O01": FollowUp(4, 0),
    "O02": FollowUp(45, -38),
    "O03": FollowUp(3, 3),
    "O04": FollowUp(2, 6),
    "O09": FollowUp(12, -3),
    "O16": FollowUp(20, -10, done=True),
    "O17": FollowUp(5, 0),
    "O19": FollowUp(13, -5),
    "O25": FollowUp(6, 7),
    "O27": FollowUp(4, 4),
    "O28": FollowUp(7, 0),
    "O31": FollowUp(22, -14, done=True),
    "O35": FollowUp(14, -7, done=True),
    "A01": FollowUp(30, -20, done=True),
    "A02": FollowUp(6, 0),
    "A05": FollowUp(16, -6),
    "A12": FollowUp(8, 10),
    "A17": FollowUp(25, -15, done=True),
}
