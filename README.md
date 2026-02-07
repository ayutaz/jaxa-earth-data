# JAXA Earth Data Viewer

[![CI](https://github.com/ayutaz/jaxa-earth-data/actions/workflows/ci.yml/badge.svg)](https://github.com/ayutaz/jaxa-earth-data/actions/workflows/ci.yml)

JAXA Earth API (`jaxa-earth`) を使った衛星データ閲覧 Gradio アプリです。
JAXAが保有するCOG/STAC形式の地球観測衛星データをブラウザ上で対話的に取得・可視化できます。

## 機能

5つのタブで構成されています。

| タブ | 機能 |
|------|------|
| コレクション検索 | キーワードで JAXA データセット・バンドを検索 |
| 衛星画像ビューア | データセットを選択して衛星画像を取得・表示 |
| 時系列解析 | 複数日の画像から統計処理（平均・最大・最小・標準偏差・中央値） |
| 差分解析 | 2時期のデータを比較し差分を可視化 |
| マスキング | マスクデータを使ったフィルタリング処理 |

## セットアップ

[uv](https://docs.astral.sh/uv/) を使用します。

```bash
git clone https://github.com/ayutaz/jaxa-earth-data.git
cd jaxa-earth-data
uv sync
```

## 起動方法

```bash
uv run python app.py
```

ブラウザで `http://localhost:7861` を開くとアプリが表示されます。

## 対応データセット

### 大気・降水

| データセット | Collection ID | バンド |
|---|---|---|
| 降水量（日次） | GSMaP Gauge v6 daily | PRECIP |
| 降水量（月次） | GSMaP Gauge v6 monthly | PRECIP |
| 降水量（半月・平年値） | GSMaP Gauge v6 half-monthly-normal | PRECIP_2012_2021 |

### 陸域

| データセット | Collection ID | バンド |
|---|---|---|
| デジタル標高モデル | ALOS PRISM AW3D30 v3.2 | DSM |
| 森林/非森林マップ | ALOS-2 PALSAR-2 FNF v2.1.0 | FNF |
| 土地被覆分類 | Copernicus PROBA-V LCCS | LCCS |
| 陸域表面温度（MODIS半月） | Terra MODIS MOD11C1 LST v061 | LST |
| 陸域表面温度（MODIS平年値） | Aqua MODIS MYD11C1 LST v061 | LST_2012_2021 |
| 土壌水分量 | GCOM-W AMSR2 SMC v3 | SMC |
| 植生指数 NDVI（MODIS月次） | JASMES MODIS NDVI v811 | ndvi |
| 植生指数 NDVI（MODIS平年値） | JASMES MODIS NDVI v811 normal | ndvi_2012_2021 |
| 短波放射（日次） | JASMES MODIS SWR v811 | swr |
| 短波放射（半月・平年値） | JASMES MODIS SWR v811 normal | swr_2012_2021 |

### 海洋

| データセット | Collection ID | バンド |
|---|---|---|
| 海面水温 SST（日次） | GCOM-C SGLI SST v3 daily | SST |
| 海面水温 SST（月次） | GCOM-C SGLI SST v3 monthly | SST |
| クロロフィルa濃度（日次） | GCOM-C SGLI CHLA v3 daily | CHLA |
| クロロフィルa濃度（月次） | GCOM-C SGLI CHLA v3 monthly | CHLA |
| 海氷密接度（北極） | JASMES AMSR2 IC0 v201 arctic | ic0 |

### その他

| データセット | Collection ID | バンド |
|---|---|---|
| 陸域表面温度 LST（GCOM-C 日次） | GCOM-C SGLI LST v3 daily | LST |
| 植生指数 NDVI（GCOM-C 月次） | GCOM-C SGLI NDVI v3 monthly | NDVI |

## テスト

```bash
uv run pytest tests/ -v
```

## プロジェクト構成

```
jaxa-earth-data/
├── .github/
│   └── workflows/
│       └── ci.yml          # GitHub Actions CI
├── tests/
│   ├── __init__.py
│   ├── test_build_app.py
│   ├── test_diff.py
│   ├── test_helpers.py
│   ├── test_mask.py
│   ├── test_search.py
│   ├── test_timeseries.py
│   └── test_viewer.py
├── app.py                  # Gradio アプリ本体
├── CLAUDE.md               # Claude Code 用ガイド
├── pyproject.toml           # プロジェクト設定（uv）
├── uv.lock                 # 依存ロックファイル
└── .python-version          # Python 3.13
```

## ライセンス

- JAXA データ利用規約: https://data.earth.jaxa.jp/license/
- JAXA Earth データポータル: https://data.earth.jaxa.jp/
