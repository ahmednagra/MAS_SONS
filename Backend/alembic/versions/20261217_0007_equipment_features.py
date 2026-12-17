"""equipment features: Japanese names, machinery, and the basics every buyer asks about

Revision ID: 0007
Revises: 0006
Create Date: 2026-12-17 16:30:00.000000+00:00
"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op


revision: str = '0007'
down_revision: Union[str, Sequence[str], None] = '0006'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

# category, applies to, then: English | Japanese
FEATURES = """
# comfort both
Air Conditioning | エアコン
Radio | ラジオ
# comfort vehicle
Android Auto | Android Auto
Bluetooth | Bluetooth
CarPlay | CarPlay
DVD Entertainment System | DVDプレーヤー
Heated Seats | シートヒーター
Keyless Entry | キーレスエントリー
Leather Seats | 革シート
Multi Zone Climate Control | 左右独立エアコン
Navigation System | カーナビ
Power Sliding Doors | 電動スライドドア
Power Steering | パワーステアリング
Power Windows | パワーウィンドウ
Push Button Start | プッシュスタート
Remote Start | リモートスタート
Sunroof/Moonroof | サンルーフ
Third Row Seating | 3列シート
# comfort equipment
Enclosed Cab | キャビン
Heater | ヒーター
# safety both
Backup Camera | バックカメラ
# safety vehicle
ABS | ABS
Adaptive Cruise Control | アダプティブクルーズコントロール
Airbags | エアバッグ
Automatic Emergency Braking | 自動ブレーキ
Blind Spot Monitoring | 後側方検知
Dash Camera | ドライブレコーダー
Parking Sensors | パーキングセンサー
# safety equipment
Canopy | キャノピー
ROPS | 転倒時保護構造 (ROPS)
Travel Alarm | 走行アラーム
Work Lights | 作業灯
# exterior vehicle
Alloy Wheels | アルミホイール
Fog Lights | フォグランプ
LED Headlights | LEDヘッドライト
Premium Wheels | プレミアムホイール
Roof Rails | ルーフレール
Tow Hitch | ヒッチメンバー
# mechanical vehicle
Adaptive Suspension | 電子制御サスペンション
Differential Lock | デフロック
Tail Lift | パワーゲート
Turbo | ターボ
# mechanical both
Power Take-Off (PTO) | PTO
# mechanical equipment
Auxiliary Hydraulics | 油圧配管
Crane Function | クレーン仕様
Quick Coupler | クイックカプラー
Reduced Tail Swing | 後方小旋回
Rubber Tracks | ゴムクローラー
Steel Tracks | 鉄クローラー
# equipment_attachment equipment
Auger | オーガー
Bucket | バケット
Crusher | 圧砕機
Dozer Blade | 排土板
Extra Bucket | 予備バケット
Fork Positioner | フォークポジショナー
Front Loader | フロントローダー
Grapple | グラップル
Hydraulic Breaker | 油圧ブレーカー
Pallet Forks | パレットフォーク
Rotary Tiller | ロータリー
Side Shift | サイドシフト
Tilting Bucket | チルトバケット
"""


def _parse():
    category = applies_to = None
    for line in FEATURES.strip().splitlines():
        if line.startswith("# "):
            category, applies_to = line[2:].split()
            continue
        name, name_ja = (part.strip() for part in line.split("|"))
        yield {"name": name, "name_ja": name_ja, "category": category, "applies_to": applies_to}


def upgrade() -> None:
    op.add_column('features', sa.Column('name_ja', sa.Text(), nullable=True))
    bind = op.get_bind()
    for feature in _parse():
        found = bind.execute(sa.text("UPDATE features SET name_ja = :name_ja, applies_to = :applies_to WHERE name = :name"),
                             {k: feature[k] for k in ("name", "name_ja", "applies_to")})
        if not found.rowcount:
            bind.execute(sa.text(
                "INSERT INTO features (name, name_ja, category, applies_to) VALUES (:name, :name_ja, :category, :applies_to)"), feature)


def downgrade() -> None:
    # The added features stay: units may already use them, and the earlier version shows them without trouble.
    op.drop_column('features', 'name_ja')
