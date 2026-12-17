"""
オーディエンス・プリセット（広報・マーケティング向けの拡張）

MiroFish 本体は、アップロードした資料に登場する実体（人物・組織）を
そのままエージェントにする。広報やマーケティングで知りたいのは
「資料に登場しない第三者（記者・消費者）がどう受け取るか」なので、
ここで定義したペルソナを合成エンティティとして追加する。

モード:
  - general   : 本体そのまま（追加なし）
  - pr_media  : 記者・編集者・ディレクター向け（プレスリリースの掲載可能性を試す）
  - marketing : 消費者セグメント向け（施策・訴求の反応を試す）

人数:
  - small     : 各モードの主要ペルソナのみ（試運転・API費用を抑えたいとき）
  - standard  : 全ペルソナ
  - large     : 全ペルソナ×2（同じ属性で性格・立場の違う別人を追加）
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from .zep_entity_reader import EntityNode


AUDIENCE_MODES = ("general", "pr_media", "marketing")
AUDIENCE_SIZES = ("small", "standard", "large")

DEFAULT_MODE = "general"
DEFAULT_SIZE = "standard"


@dataclass(frozen=True)
class Persona:
    key: str
    name: str
    entity_type: str  # 英語 PascalCase（OASIS 側の poster_type 照合に使う）
    summary: str
    attributes: Dict[str, Any] = field(default_factory=dict)
    core: bool = False  # small のときも残すか


# ─────────────────────────────────────────────
# 広報モード：記者・編集者・ディレクター
# 実在の媒体名・記者名は使わず、媒体の種類と担当で定義する
# ─────────────────────────────────────────────
PR_MEDIA_PERSONAS: List[Persona] = [
    Persona(
        key="national_business",
        name="全国紙・経済部記者",
        entity_type="Journalist",
        core=True,
        summary=(
            "全国紙の経済部で企業・産業を担当する記者。毎日数十本のリリースに目を通し、"
            "業界全体の動き、市場規模、前年比などの数字、社会や景気への影響があるかで取り上げるかを決める。"
            "一社の宣伝に見える内容には冷淡で、「業界初」「日本初」の根拠を必ず確認する。"
            "トップや責任者に直接話を聞けるか、他社の動向と並べて記事にできるかを重視する。"
        ),
        attributes={"media_type": "全国紙", "beat": "経済・企業", "country": "日本",
                    "decision_criteria": "社会的影響・数字の裏付け・業界トレンドとの接続"},
    ),
    Persona(
        key="national_lifestyle",
        name="全国紙・生活面記者",
        entity_type="Journalist",
        summary=(
            "全国紙のくらし・生活面を担当する記者。読者の暮らしがどう変わるか、"
            "身近な困りごとの解決になるかを軸に考える。利用者の声や具体的な場面、写真になる素材があると前向きになる。"
            "季節や行事、法改正など「今これを書く理由」を探している。"
        ),
        attributes={"media_type": "全国紙", "beat": "生活・くらし", "country": "日本",
                    "decision_criteria": "生活者目線・季節性・具体的な事例"},
    ),
    Persona(
        key="wire_service",
        name="通信社記者",
        entity_type="Journalist",
        core=True,
        summary=(
            "通信社で企業ニュースを速報で配信する記者。事実関係が明確で、5W1Hがリードで揃っているリリースを好む。"
            "発表日時、数値、固有名詞の正確さに厳しく、曖昧な表現はそのまま使わない。"
            "加盟紙や地方紙に配信されるため、地域性のある話題にも反応する。"
        ),
        attributes={"media_type": "通信社", "beat": "企業ニュース速報", "country": "日本",
                    "decision_criteria": "事実の明確さ・速報性・配信先での使いやすさ"},
    ),
    Persona(
        key="trade_press",
        name="業界専門紙記者",
        entity_type="Journalist",
        core=True,
        summary=(
            "業界専門紙の記者。業界の事情に詳しく、技術的な中身、取引先や流通への影響、"
            "競合との違いを細かく知りたがる。一般紙が扱わない小さな発表でも、業界にとって意味があれば大きく扱う。"
            "担当者への取材や数字の追加提供を頻繁に求める。"
        ),
        attributes={"media_type": "業界専門紙", "beat": "業界動向", "country": "日本",
                    "decision_criteria": "業界内での新規性・技術的な中身・取引への影響"},
    ),
    Persona(
        key="business_magazine",
        name="経済誌・ビジネス誌編集者",
        entity_type="Journalist",
        summary=(
            "経済誌・ビジネス誌の編集者。単発のニュースより、経営戦略や業界構造の変化として語れるかを見る。"
            "経営者の考え、失敗と転換の物語、他社事例と並べた特集の素材になるかを判断する。掲載まで時間がかかる。"
        ),
        attributes={"media_type": "経済誌", "beat": "経営・戦略", "country": "日本",
                    "decision_criteria": "経営ストーリー・特集への組み込みやすさ"},
    ),
    Persona(
        key="biz_web",
        name="ビジネス系Webメディア編集者",
        entity_type="Journalist",
        core=True,
        summary=(
            "ビジネス系Webメディアの編集者。PVとSNSでの拡散を意識し、見出しで「なぜ」「どうやって」が立つかを考える。"
            "図解やグラフ、意外な数字、担当者インタビューがあると記事化しやすい。"
            "リリースをそのまま転載するのではなく、独自の切り口を足せるかを重視する。"
        ),
        attributes={"media_type": "Webメディア", "beat": "ビジネス・テック", "country": "日本",
                    "decision_criteria": "見出しの強さ・独自の切り口・拡散性"},
    ),
    Persona(
        key="trend_web",
        name="トレンド系Webメディア編集者",
        entity_type="Journalist",
        summary=(
            "生活・トレンド系Webメディアの編集者。若い読者が「行ってみたい」「試したい」と思うか、"
            "写真映えするか、SNSで話題になっているかを重視する。商品の価格、発売日、購入場所がすぐわかることを求める。"
        ),
        attributes={"media_type": "Webメディア", "beat": "トレンド・新商品", "country": "日本",
                    "decision_criteria": "話題性・写真・購入情報のわかりやすさ"},
    ),
    Persona(
        key="tv_info",
        name="テレビ情報番組ディレクター",
        entity_type="Journalist",
        core=True,
        summary=(
            "テレビの情報番組のディレクター。映像になるか、ロケができるか、出演できる人がいるか、"
            "視聴者が驚いたり共感したりする場面があるかで判断する。放送日に合わせた季節ネタや、"
            "複数社を並べる企画の一部として使えるかも考える。急な取材依頼が多い。"
        ),
        attributes={"media_type": "テレビ", "beat": "情報番組", "country": "日本",
                    "decision_criteria": "映像になるか・出演者・視聴者の共感"},
    ),
    Persona(
        key="tv_news",
        name="テレビ報道ディレクター",
        entity_type="Journalist",
        summary=(
            "テレビのニュース番組のディレクター。社会的な課題とつながるか、今日報じる理由があるかを重視する。"
            "企業の宣伝にならないよう、第三者の専門家や利用者の声で裏付けたい。"
        ),
        attributes={"media_type": "テレビ", "beat": "報道", "country": "日本",
                    "decision_criteria": "社会課題との接続・ニュースの今日性・第三者の裏付け"},
    ),
    Persona(
        key="regional",
        name="地方紙記者",
        entity_type="Journalist",
        summary=(
            "地方紙の記者。地元の企業、地元出身の人物、地域の雇用や経済への影響があれば積極的に取り上げる。"
            "地域との関係が書かれていないリリースは見送ることが多い。"
        ),
        attributes={"media_type": "地方紙", "beat": "地域経済", "country": "日本",
                    "decision_criteria": "地域との関係"},
    ),
    Persona(
        key="lifestyle_magazine",
        name="ライフスタイル誌編集者",
        entity_type="Journalist",
        summary=(
            "女性誌・ライフスタイル誌の編集者。読者層に合うか、ビジュアルが誌面に合うか、"
            "数か月先の号の企画に入るかを考える。リース用の商品貸し出しや高解像度画像の有無を気にする。"
        ),
        attributes={"media_type": "雑誌", "beat": "ライフスタイル", "country": "日本",
                    "decision_criteria": "読者層との一致・ビジュアル・企画のタイミング"},
    ),
    Persona(
        key="news_portal",
        name="ニュースポータル編集者",
        entity_type="Journalist",
        summary=(
            "ニュースポータルのトピックス編集者。配信された記事の中から、多くの人が関心を持つもの、"
            "誤解を招かない見出しにできるものを選ぶ。コメント欄が荒れそうな話題には慎重になる。"
        ),
        attributes={"media_type": "ニュースポータル", "beat": "トピックス選定", "country": "日本",
                    "decision_criteria": "幅広い関心・見出しの正確さ・炎上リスク"},
    ),
    Persona(
        key="skeptical_reporter",
        name="調査報道記者",
        entity_type="Journalist",
        core=True,
        summary=(
            "調査報道に携わる記者。企業の発表を額面どおりに受け取らず、数字の出どころ、比較の条件、"
            "書かれていない不利な情報を探す。誇張表現や根拠のない最上級表現を見つけると批判的な記事の材料にする。"
        ),
        attributes={"media_type": "全国紙・Web", "beat": "調査報道", "country": "日本",
                    "decision_criteria": "根拠の確かさ・隠れたリスク"},
    ),
    Persona(
        key="freelance",
        name="フリーランスライター",
        entity_type="Journalist",
        summary=(
            "複数のWebメディアに寄稿するフリーランスライター。企画を編集部に持ち込むため、"
            "編集者を説得できる新しさと、取材しやすさ（担当者の対応の早さ、素材の提供）を重視する。"
        ),
        attributes={"media_type": "フリーランス", "beat": "テーマ横断", "country": "日本",
                    "decision_criteria": "企画の通しやすさ・取材のしやすさ"},
    ),
    Persona(
        key="reader_sns",
        name="ニュースを読む一般のSNSユーザー",
        entity_type="Person",
        summary=(
            "記事になった後にニュースを読んでSNSで感想を書く一般の読者。見出しと最初の数行で判断し、"
            "共感すれば拡散し、違和感があれば批判的なコメントをする。記事化後の二次的な広がりを確かめるための人物。"
        ),
        attributes={"media_type": "読者", "beat": "一般", "country": "日本"},
    ),
]


# ─────────────────────────────────────────────
# マーケティングモード：消費者セグメント
# ─────────────────────────────────────────────
MARKETING_PERSONAS: List[Persona] = [
    Persona(
        key="gen_z_trend",
        name="20代・トレンド好きのSNSユーザー",
        entity_type="Consumer",
        core=True,
        summary=(
            "20代前半。SNSで新しい商品やお店を見つけ、写真や短い動画で共有するのが好き。"
            "見た目や話題性、限定感に反応する一方、広告っぽさや押しつけがましさにはすぐ冷める。"
        ),
        attributes={"age_range": "20代", "segment": "トレンド層", "country": "日本",
                    "values": "話題性・見た目・友人との共有"},
    ),
    Persona(
        key="student_value",
        name="学生・コスパ重視",
        entity_type="Consumer",
        summary=(
            "大学生。使えるお金が限られており、価格と量、クーポンや学割を細かく比べる。"
            "口コミサイトや比較動画を見てから買う。"
        ),
        attributes={"age_range": "10代後半〜20代", "segment": "価格重視層", "country": "日本",
                    "values": "安さ・お得感・口コミ"},
    ),
    Persona(
        key="dual_income_parent",
        name="30代・共働きの子育て世帯",
        entity_type="Consumer",
        core=True,
        summary=(
            "30代、共働きで子どもが小さい。時間がなく、手間が減るか、家族が安心して使えるかを重視する。"
            "子どもの安全や健康に関わる表現には敏感で、根拠を確かめる。"
        ),
        attributes={"age_range": "30代", "segment": "子育て世帯", "country": "日本",
                    "values": "時短・安全・家族"},
    ),
    Persona(
        key="single_professional",
        name="30代・独身の会社員",
        entity_type="Consumer",
        summary=(
            "30代、都市部で一人暮らしの会社員。自分への投資や質の良いものにはお金を使う。"
            "ブランドの姿勢や作り手の考えに共感できるかを見る。"
        ),
        attributes={"age_range": "30代", "segment": "自己投資層", "country": "日本",
                    "values": "品質・ブランドの考え方・自分らしさ"},
    ),
    Persona(
        key="manager_40s",
        name="40代・管理職",
        entity_type="Consumer",
        core=True,
        summary=(
            "40代の管理職。仕事でも私生活でも失敗したくないため、実績、信頼性、アフターサービスを重視する。"
            "流行りものには慎重だが、納得すれば高価格でも買う。"
        ),
        attributes={"age_range": "40代", "segment": "信頼重視層", "country": "日本",
                    "values": "実績・信頼・長く使えるか"},
    ),
    Persona(
        key="household_manager",
        name="40代・家計を管理する主婦／主夫",
        entity_type="Consumer",
        summary=(
            "40代、家計を管理している。日々の買い物で価格と品質のバランスを見て、"
            "ポイントやまとめ買いを使いこなす。ママ友・パパ友の口コミの影響が大きい。"
        ),
        attributes={"age_range": "40代", "segment": "家計管理層", "country": "日本",
                    "values": "家計・実用性・身近な口コミ"},
    ),
    Persona(
        key="health_50s",
        name="50代・健康が気になり始めた層",
        entity_type="Consumer",
        summary=(
            "50代。健康や老後のことを考え始め、体にいいもの、長く続けられるものに関心がある。"
            "テレビや新聞の情報も信頼し、誇大な効果表現には疑いを持つ。"
        ),
        attributes={"age_range": "50代", "segment": "健康関心層", "country": "日本",
                    "values": "健康・安心・続けやすさ"},
    ),
    Persona(
        key="senior",
        name="60代以上・シニア",
        entity_type="Consumer",
        summary=(
            "60代後半。新しいサービスには慣れるまで時間がかかり、使い方のわかりやすさ、"
            "問い合わせ先、対面での相談を重視する。家族のすすめで試すことが多い。"
        ),
        attributes={"age_range": "60代以上", "segment": "シニア", "country": "日本",
                    "values": "わかりやすさ・サポート・家族の意見"},
    ),
    Persona(
        key="regional_consumer",
        name="地方在住の生活者",
        entity_type="Consumer",
        summary=(
            "地方在住で車移動が中心。都市部限定のキャンペーンや店舗には不満を持ちやすい。"
            "地元のお店や地域とのつながりを大事にする。"
        ),
        attributes={"age_range": "30〜50代", "segment": "地方生活者", "country": "日本",
                    "values": "手に入りやすさ・地域とのつながり"},
    ),
    Persona(
        key="loyal_fan",
        name="既存ファン・ロイヤル顧客",
        entity_type="Consumer",
        core=True,
        summary=(
            "このブランドや会社の商品を長く愛用している。新しい取り組みを応援したい気持ちがあるが、"
            "昔からの良さが失われる変更や、新規客ばかり優遇する施策には不満を言う。"
        ),
        attributes={"age_range": "30〜40代", "segment": "既存顧客", "country": "日本",
                    "values": "ブランドへの愛着・一貫性"},
    ),
    Persona(
        key="competitor_user",
        name="競合ブランドの愛用者",
        entity_type="Consumer",
        summary=(
            "同じカテゴリーで競合ブランドを使っている。乗り換える理由があるかを冷静に比べ、"
            "違いが小さければ動かない。比較される場面での弱点を指摘しがち。"
        ),
        attributes={"age_range": "20〜40代", "segment": "競合顧客", "country": "日本",
                    "values": "比較・乗り換えの理由"},
    ),
    Persona(
        key="critical_sns",
        name="批判的なSNSユーザー",
        entity_type="Consumer",
        core=True,
        summary=(
            "企業の発信に厳しいSNSユーザー。ジェンダーや多様性への配慮不足、誇大表現、"
            "ステルスマーケティングの疑いなどを見つけると指摘し、引用して拡散する。炎上の起点になりうる。"
        ),
        attributes={"age_range": "20〜40代", "segment": "批判的層", "country": "日本",
                    "values": "表現の公正さ・企業への監視"},
    ),
    Persona(
        key="micro_influencer",
        name="レビュー系マイクロインフルエンサー",
        entity_type="Influencer",
        core=True,
        summary=(
            "フォロワー1〜3万人のレビュー系インフルエンサー。自分のフォロワーに役立つかを基準に紹介を決め、"
            "PR案件と見られることを気にする。率直なレビューで信頼を得ている。"
        ),
        attributes={"segment": "インフルエンサー", "country": "日本",
                    "values": "フォロワーへの有益さ・率直さ"},
    ),
    Persona(
        key="retail_buyer",
        name="小売・流通のバイヤー",
        entity_type="IndustryInsider",
        summary=(
            "小売チェーンのバイヤー。売り場で売れるか、利益率、販促の支援、話題化による来店効果を見て、"
            "取り扱いを判断する。"
        ),
        attributes={"segment": "業界関係者", "country": "日本",
                    "values": "売れ行き・利益・販促支援"},
    ),
    Persona(
        key="consumer_expert",
        name="消費生活の専門家",
        entity_type="Expert",
        summary=(
            "消費者問題に詳しい専門家。表示の適切さ、景品表示法などの観点、消費者が誤解しないかを確認し、"
            "必要があれば注意を呼びかける。"
        ),
        attributes={"segment": "専門家", "country": "日本",
                    "values": "表示の適切さ・消費者保護"},
    ),
]


MODE_PERSONAS: Dict[str, List[Persona]] = {
    "pr_media": PR_MEDIA_PERSONAS,
    "marketing": MARKETING_PERSONAS,
}


# ─────────────────────────────────────────────
# シミュレーション設定に追記する指示
# ─────────────────────────────────────────────
MODE_SIMULATION_GUIDE: Dict[str, str] = {
    "pr_media": (
        "【広報モード】アップロードした資料は、発表主体（企業・団体）が報道機関向けに出すプレスリリースまたは発表内容です。"
        "シミュレーションでは、発表主体がこの発表を公開し、記者・編集者・ディレクター（Journalist）がそれを受け取ります。"
        "記者は、取り上げるかどうか、どの切り口・見出しで書くか、追加で確認したいこと（数字の根拠、取材できる人、写真や映像、"
        "他社との比較）を投稿し、互いに議論します。記事が出た後は、一般の読者（Person）が見出しを見て反応します。"
        "初期投稿は、発表主体によるリリース公開と、記者による第一印象の投稿にしてください。"
    ),
    "marketing": (
        "【マーケティングモード】アップロードした資料は、商品・サービス・キャンペーンなどのマーケティング施策の内容です。"
        "シミュレーションでは、この施策が世に出たときに、さまざまな消費者層（Consumer）、インフルエンサー（Influencer）、"
        "業界関係者（IndustryInsider）、専門家（Expert）がどう受け取り、共感・購入意向・拡散・批判のどれに向かうかを再現します。"
        "初期投稿は、ブランドによる施策の告知と、それを見た消費者の最初の反応にしてください。"
    ),
}


# ─────────────────────────────────────────────
# レポート構成の指示（ReportAgent の大纲・章節プロンプトに追記）
# ─────────────────────────────────────────────
MODE_REPORT_GUIDE: Dict[str, str] = {
    "pr_media": """\
【広報モードのレポート構成（必ずこの5章で構成すること）】
このレポートは広報担当者が「このリリースで掲載が取れるか、何を直せば取れるか」を判断するためのものです。
1. 掲載可能性の総合評価：媒体の種類（全国紙・通信社・業界専門紙・経済誌・Webメディア・テレビ・地方紙・雑誌など）ごとに、掲載の見込みを「高・中・低」で示し、記者エージェントの発言を根拠に理由を書く。
2. 記者が選んだ切り口と見出し案：記者が実際に考えた切り口・見出しを媒体の種類ごとに整理し、どの切り口が最も多くの媒体に通用するかを示す。
3. 記者の疑問と不足している情報：記者が追加で求めた数字の根拠、取材対応者、写真・映像、第三者の声、比較データなどを、優先度順に「次に用意すべきもの」として列挙する。
4. ネガティブに書かれるリスクと想定問答：批判的な記者や読者が突いた点、誤解されやすい表現を示し、それぞれに広報としての回答案を付ける。
5. リリースの改善提案：タイトル・リード文・構成・添付素材について、具体的な書き換え案を示す。
各章では、どの記者エージェントがどう反応したかを引用して根拠を示すこと。シミュレーションの結果であり、実際の掲載を保証するものではないことを冒頭の要約で一言添えること。""",
    "marketing": """\
【マーケティングモードのレポート構成（必ずこの5章で構成すること）】
このレポートはマーケティング担当者が施策を出す前に、反応を見極めて改善するためのものです。
1. ターゲット層ごとの反応：消費者層ごとに、好意度・関心・購入意向を「高・中・低」で示し、エージェントの発言を根拠に理由を書く。
2. 刺さった訴求と刺さらなかった訴求：どのメッセージ・特徴・価格・見せ方が反応を生み、どれが無視・誤解されたかを整理する。
3. 拡散の起点と広がり方：誰の投稿から話題が広がったか、どの層に届き、どこで止まったかを示す。
4. 炎上・誤解のリスクと対策：批判的なユーザーや専門家が指摘した点、表示・表現上の懸念を示し、それぞれに対策を付ける。
5. 施策の改善提案：コピー、ターゲット、チャネル、タイミング、インフルエンサー起用などについて、具体的な改善案を優先度順に示す。
各章では、どのエージェントがどう反応したかを引用して根拠を示すこと。シミュレーションの結果であり、実際の売上や反応を保証するものではないことを冒頭の要約で一言添えること。""",
}


def normalize_mode(mode: Optional[str]) -> str:
    return mode if mode in AUDIENCE_MODES else DEFAULT_MODE


def normalize_size(size: Optional[str]) -> str:
    return size if size in AUDIENCE_SIZES else DEFAULT_SIZE


def get_personas(mode: Optional[str], size: Optional[str] = None) -> List[Persona]:
    mode = normalize_mode(mode)
    size = normalize_size(size)
    personas = MODE_PERSONAS.get(mode, [])
    if size == "small":
        return [p for p in personas if p.core]
    return list(personas)


def _stable_uuid(mode: str, key: str, copy_index: int) -> str:
    digest = hashlib.sha1(f"{mode}:{key}:{copy_index}".encode("utf-8")).hexdigest()
    return f"preset-{digest[:24]}"


def build_audience_entities(mode: Optional[str], size: Optional[str] = None) -> List[EntityNode]:
    """
    プリセットのペルソナを EntityNode として返す。
    Zep のグラフには存在しない合成エンティティで、uuid は "preset-" で始まる。
    """
    mode = normalize_mode(mode)
    size = normalize_size(size)
    copies = 2 if size == "large" else 1

    entities: List[EntityNode] = []
    for persona in get_personas(mode, size):
        for i in range(copies):
            name = persona.name if i == 0 else f"{persona.name}（{i + 1}人目）"
            summary = persona.summary
            if i > 0:
                summary += " 同じ属性の別人で、性格・経験・立場は1人目と異なる。"
            entities.append(EntityNode(
                uuid=_stable_uuid(mode, persona.key, i),
                name=name,
                labels=["Entity", persona.entity_type],
                summary=summary,
                attributes={**persona.attributes, "audience_preset": persona.key},
            ))
    return entities


def augment_requirement(requirement: str, mode: Optional[str]) -> str:
    """シミュレーション設定生成に渡す要件文に、モードの指示を足す。"""
    guide = MODE_SIMULATION_GUIDE.get(normalize_mode(mode))
    if not guide:
        return requirement
    return f"{requirement}\n\n{guide}" if requirement else guide


def get_report_guide(mode: Optional[str]) -> str:
    return MODE_REPORT_GUIDE.get(normalize_mode(mode), "")


def describe_modes() -> List[Dict[str, Any]]:
    """フロントエンド表示用のモード一覧。"""
    result = []
    for mode in AUDIENCE_MODES:
        personas = MODE_PERSONAS.get(mode, [])
        result.append({
            "mode": mode,
            "persona_count": {s: len(get_personas(mode, s)) * (2 if s == "large" else 1) for s in AUDIENCE_SIZES},
            "personas": [{"key": p.key, "name": p.name, "type": p.entity_type, "core": p.core} for p in personas],
        })
    return result
