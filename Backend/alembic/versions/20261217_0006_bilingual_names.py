"""bilingual names for makes, types, fuels, drivetrains, ports and common models

The list below is only the starting point: from here on staff change it at /admin/names, so don't edit this file to add a name.

Revision ID: 0006
Revises: 0005
Create Date: 2026-12-17 15:30:00.000000+00:00
"""
import re
import unicodedata
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op


revision: str = '0006'
down_revision: Union[str, Sequence[str], None] = '0005'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

# kind, then category (v = vehicle, e = equipment, b = both), then one name per line: English | Japanese | other names
NAMES = """
# make b
Toyota | トヨタ | トヨタ自動車, トヨタL&F
Mitsubishi | 三菱 | ミツビシ, 三菱自動車, 三菱自動車工業, 三菱重工, 三菱農機, Mitsubishi Motors
Volvo | ボルボ |
Isuzu | いすゞ | いすず, イスズ, イスヾ, いすゞ自動車
Hino | 日野 | ヒノ, 日野自動車
Mitsubishi Fuso | 三菱ふそう | ふそう, フソウ, 三菱フソウ, ミツビシフソウ, Fuso
UD Trucks | UDトラックス | UD, 日産ディーゼル, ニッサンディーゼル, Nissan Diesel
Scania | スカニア |
# make v
Lexus | レクサス |
Nissan | 日産 | ニッサン, 日産自動車
Infiniti | インフィニティ |
Honda | ホンダ | 本田, 本田技研, 本田技研工業
Acura | アキュラ |
Mazda | マツダ | マツダ自動車
Subaru | スバル | 富士重工, 富士重工業
Suzuki | スズキ | スズキ自動車
Daihatsu | ダイハツ | ダイハツ工業
Mercedes-Benz | メルセデス・ベンツ | ベンツ, メルセデス, Mercedes, Benz
BMW | | ビーエムダブリュー
Audi | アウディ |
Volkswagen | フォルクスワーゲン | ワーゲン, VW
Porsche | ポルシェ |
Mini | ミニ | ミニクーパー
Land Rover | ランドローバー | レンジローバー
Jaguar | ジャガー |
Jeep | ジープ |
Ford | フォード |
Chevrolet | シボレー | Chevy
GMC | |
Cadillac | キャデラック |
Chrysler | クライスラー |
Dodge | ダッジ |
Ram | |
Lincoln | リンカーン |
Mercury | マーキュリー |
Tesla | テスラ |
Bentley | ベントレー |
Rolls-Royce | ロールス・ロイス |
Maserati | マセラティ |
Ferrari | フェラーリ |
Lamborghini | ランボルギーニ |
Alfa Romeo | アルファロメオ |
Aston Martin | アストンマーティン |
McLaren | マクラーレン |
MG | |
Kia | 起亜 | キア
Hyundai | ヒョンデ | ヒュンダイ, 現代
Fiat | フィアット |
Peugeot | プジョー |
Renault | ルノー |
Citroen | シトロエン | Citroën
# make e
Komatsu | コマツ | 小松, 小松製作所
Caterpillar | キャタピラー | キャタピラ, CAT, キャタピラージャパン, キャタピラー三菱, 新キャタピラー三菱
Hitachi | 日立 | ヒタチ, 日立建機, Hitachi Construction Machinery
Kobelco | コベルコ | コベルコ建機, 神戸製鋼, 神鋼
Kubota | クボタ | 久保田, 久保田鉄工
Yanmar | ヤンマー | ヤンマー建機, ヤンマーディーゼル, ヤンマー農機
Sumitomo | 住友 | スミトモ, 住友建機, 住友重機
Kato | 加藤 | カトウ, 加藤製作所, Kato Works
Tadano | タダノ | 多田野, 多田野鉄工所
Takeuchi | 竹内 | タケウチ, 竹内製作所
IHI | | 石川島, 石川島建機, IHI建機
Furukawa | 古河 | フルカワ
Unic | ユニック | 古河ユニック, Furukawa Unic
TCM | | 東洋運搬機
Nichiyu | ニチユ | 日本輸送機
Aichi | アイチ | アイチコーポレーション
Sakai | 酒井 | サカイ, 酒井重工業
Kawasaki | カワサキ | 川崎, 川崎重工, 川崎重工業
Iseki | イセキ | 井関, 井関農機, ヰセキ
Shibaura | シバウラ | 芝浦, IHIシバウラ
Hinomoto | ヒノモト | 日の本
Airman | エアマン | 北越工業, Hokuetsu
Denyo | デンヨー |
Morooka | 諸岡 | モロオカ
Canycom | キャニコム | 筑水キャニコム
Bobcat | ボブキャット |
JCB | |
John Deere | ジョンディア | ジョン・ディア
Doosan | 斗山 | ドゥーサン
Liebherr | リープヘル |
# body_type v
SUV | | SUV / Crossover, Crossover, クロカン, クロスカントリー
Sedan | セダン |
Coupe | クーペ |
Convertible | オープンカー | Convert, Cabriolet, カブリオレ, コンバーチブル
Hatchback | ハッチバック | Hatch
Wagon | ステーションワゴン | ワゴン, Station Wagon
Van | バン | Vans, ライトバン, 商用バン
Minivan | ミニバン |
Kei Car | 軽自動車 | 軽, 軽四
Kei Truck | 軽トラック | 軽トラ
Pickup Truck | ピックアップトラック | Pickup, ピックアップ
Bus | バス |
Microbus | マイクロバス |
# body_type b
Flatbed Truck | 平ボディ | 平車, 平ボデー, 平ボディー
Dump Truck | ダンプ | ダンプカー, ダンプトラック, Dump, Dumper
Box Truck | 箱車 | バントラック, アルミバン
Refrigerated Truck | 冷凍車 | 冷蔵車, 冷蔵冷凍車, 冷凍冷蔵車
Truck with Crane | クレーン付きトラック | ユニック車, クレーン付トラック
Mixer Truck | ミキサー車 | コンクリートミキサー車, 生コン車
Garbage Truck | パッカー車 | 塵芥車, ゴミ収集車
Tractor Head | トラクターヘッド | トレーラーヘッド, トラクタヘッド
Trailer | トレーラー | トレーラ
# body_type e
Excavator | 油圧ショベル | ユンボ, バックホー, バックホウ, パワーショベル, ショベルカー, Hydraulic Excavator, Digger
Mini Excavator | ミニショベル | ミニユンボ, ミニバックホー, ミニ油圧ショベル, Mini Digger
Wheel Loader | ホイールローダー | タイヤショベル, ホイールローダ, ホイルローダー, ショベルローダー
Bulldozer | ブルドーザー | ブル, ブルドーザ, Dozer
Crane | クレーン | クレーン車
Rough Terrain Crane | ラフタークレーン | ラフター, ラフテレーンクレーン
Crawler Crane | クローラークレーン | クローラクレーン
Crawler Dump | クローラーダンプ | クローラダンプ, キャリアダンプ, 不整地運搬車, Crawler Carrier
Forklift | フォークリフト | フォーク, Forklift Truck
Tractor | トラクター | トラクタ, 農業用トラクター, Farm Tractor
Combine Harvester | コンバイン | Combine
Rice Transplanter | 田植機 | 田植え機
Motor Grader | モーターグレーダー | グレーダー, モータグレーダ, Grader
Road Roller | ロードローラー | ローラー, 振動ローラー, Roller
Aerial Work Platform | 高所作業車 | Boom Lift
Skid Steer Loader | スキッドステアローダー | スキッドステア, Skid Steer
Generator | 発電機 |
Compressor | コンプレッサー | コンプレッサ, エアコンプレッサー, Air Compressor
# fuel_type b
Gasoline | ガソリン | Petrol, Gas, レギュラー, ハイオク
Diesel | ディーゼル | 軽油, Diesel/BioDiesel
Hybrid | ハイブリッド | Hybrid Gas/Electric, HV, HEV
Plug-in Hybrid | プラグインハイブリッド | PHV, PHEV
Electric | 電気 | EV, 電気自動車, バッテリー
LPG | LPガス | プロパン
# drivetrain b
4WD | 四輪駆動 | 四駆, 4駆, 4x4
AWD | 全輪駆動 |
FWD | 前輪駆動 | FF
RWD | 後輪駆動 | FR
2WD | 二輪駆動 | 2駆
# port b
Yokohama | 横浜 | 横浜港, Yokohama Port, Port of Yokohama
Nagoya | 名古屋 | 名古屋港, Nagoya Port, Port of Nagoya
# model v
Hiace | ハイエース | ハイエースバン
Regius Ace | レジアスエース |
Townace | タウンエース |
Dyna | ダイナ |
Toyoace | トヨエース |
Coaster | コースター |
Land Cruiser | ランドクルーザー | ランクル
Land Cruiser Prado | ランドクルーザープラド | プラド, ランクルプラド, Prado
Hilux | ハイラックス |
Harrier | ハリアー |
Prius | プリウス |
Aqua | アクア |
Alphard | アルファード |
Vellfire | ヴェルファイア |
Noah | ノア |
Voxy | ヴォクシー |
Crown | クラウン |
Corolla | カローラ |
Probox | プロボックス |
Vitz | ヴィッツ |
Yaris | ヤリス |
Caravan | キャラバン |
X-Trail | エクストレイル |
Note | ノート |
Serena | セレナ |
Atlas | アトラス |
Civilian | シビリアン |
Fit | フィット |
Step WGN | ステップワゴン |
Freed | フリード |
N-BOX | エヌボックス |
Vezel | ヴェゼル |
Acty | アクティ | アクティトラック
Canter | キャンター |
Fighter | ファイター |
Super Great | スーパーグレート |
Pajero | パジェロ |
Delica | デリカ |
Elf | エルフ |
Forward | フォワード |
Giga | ギガ |
Dutro | デュトロ |
Ranger | レンジャー |
Profia | プロフィア |
Carry | キャリイ | キャリー, キャリイトラック
Every | エブリイ | エブリィ, エブリー
Jimny | ジムニー |
Wagon R | ワゴンR |
Hijet | ハイゼット | ハイゼットトラック
Tanto | タント |
Bongo | ボンゴ |
Titan | タイタン |
Demio | デミオ |
Forester | フォレスター |
Impreza | インプレッサ |
Sambar | サンバー |
Quon | クオン |
Condor | コンドル |
"""
COLUMNS = ("make", "body_type", "fuel_type", "drivetrain", "port")  # models stay free text

_AUDITED = "entity_type IN ('unit','quote_request','sourcing_request','buyback_lead','review','user','order'{})"


def _key(value: str) -> str:
    """A frozen copy of name_key() in app/Utils/catalog_normalize.py."""
    return re.sub(r"[\s\-‐‑–—・･/().,&]+", "", unicodedata.normalize("NFKC", value)).lower()


def _parse():
    kind = category = None
    for line in NAMES.strip().splitlines():
        if line.startswith("# "):
            kind, letter = line[2:].split()
            category = {"v": "vehicle", "e": "equipment", "b": None}[letter]
            continue
        english, japanese, others = (part.strip() for part in line.split("|"))
        yield kind, category, english, japanese or None, [o.strip() for o in others.split(",") if o.strip()]


def _audit_check(extra: str) -> None:
    op.drop_constraint('ck_audit_logs_entity_type', 'audit_logs', type_='check')
    op.create_check_constraint('ck_audit_logs_entity_type', 'audit_logs', _AUDITED.format(extra))


def upgrade() -> None:
    terms = op.create_table(
        'reference_terms',
        sa.Column('id', sa.BigInteger(), primary_key=True),
        sa.Column('kind', sa.Text(), nullable=False),
        sa.Column('label_en', sa.Text(), nullable=False),
        sa.Column('label_ja', sa.Text(), nullable=True),
        sa.Column('category', sa.Text(), nullable=True),
        sa.Column('created_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.TIMESTAMP(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.CheckConstraint("kind IN ('make','model','body_type','fuel_type','drivetrain','port')", name='ck_reference_terms_kind'),
        sa.CheckConstraint("category IN ('vehicle','equipment')", name='ck_reference_terms_category'),
        sa.UniqueConstraint('id', 'kind', name='uq_reference_terms_id_kind'),
        sa.UniqueConstraint('kind', 'label_en', name='uq_reference_terms_label_en'),
    )
    names = op.create_table(
        'reference_names',
        sa.Column('kind', sa.Text(), nullable=False),
        sa.Column('key', sa.Text(), nullable=False),
        sa.Column('term_id', sa.BigInteger(), nullable=False),
        sa.Column('name', sa.Text(), nullable=False),
        sa.PrimaryKeyConstraint('kind', 'key'),
        sa.ForeignKeyConstraint(['term_id', 'kind'], ['reference_terms.id', 'reference_terms.kind'],
                                name='reference_names_term_fkey', ondelete='CASCADE'),
    )
    op.create_index('idx_reference_names_term', 'reference_names', ['term_id'])
    _audit_check(",'reference_term'")

    bind = op.get_bind()
    known: dict[tuple[str, str], str] = {}

    def add(kind, category, english, japanese, others):
        term_id = bind.execute(
            terms.insert().values(kind=kind, category=category, label_en=english, label_ja=japanese).returning(terms.c.id)
        ).scalar_one()
        for name in (english, japanese, *others):
            if name and known.get((kind, _key(name))) != english:
                bind.execute(names.insert().values(kind=kind, key=_key(name), term_id=term_id, name=name))
                known[kind, _key(name)] = english

    for row in _parse():
        add(*row)

    # Units already here: use the listed spelling, and list what buyers can already see so those units stay editable.
    for column in COLUMNS:
        values = bind.execute(sa.text(
            f"SELECT {column} AS value, bool_or(status IN ('available','reserved')) AS shown FROM units "
            f"WHERE {column} IS NOT NULL AND deleted_at IS NULL GROUP BY 1 ORDER BY 1"
        )).all()
        for value, shown in values:
            if not _key(value):
                continue
            if (column, _key(value)) not in known and shown:
                add(column, None, value, None, [])
            label = known.get((column, _key(value)))
            if label and label != value:
                bind.execute(sa.text(f"UPDATE units SET {column} = :label WHERE {column} = :value"), {"label": label, "value": value})


def downgrade() -> None:
    op.execute("DELETE FROM audit_logs WHERE entity_type = 'reference_term'")
    _audit_check("")
    op.drop_table('reference_names')
    op.drop_table('reference_terms')
