# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## プロジェクト概要

JAXA Earth Data API (`jaxa.earth`) を用いた地球観測衛星データの取得・処理・可視化プロジェクト。
JAXAが保有するCOG/STAC形式の衛星データにPythonからアクセスする。

## セットアップ

```bash
# インストール（JAXA独自リポジトリから）
pip install --extra-index-url https://data.earth.jaxa.jp/api/python/repository/ jaxa-earth

# バージョン指定インストール
pip install --extra-index-url https://data.earth.jaxa.jp/api/python/repository/ jaxa-earth==0.1.5

# 依存ライブラリ: matplotlib, requests（自動インストール）
# Python 3.8.10で開発・検証済み
```

インストール確認:
```python
from jaxa.earth import je
```

## JAXA Earth API アーキテクチャ

### コアモジュール: `jaxa.earth.je`

4つの主要クラスで構成。メソッドチェーンで使用するパイプライン型設計。

| クラス | 役割 |
|---|---|
| `ImageCollectionList` | 利用可能なコレクション・バンドの検索 |
| `ImageCollection` | 衛星画像データの取得（メインクラス） |
| `ImageProcess` | 画像の処理・統計・可視化 |
| `FeatureCollection` | GeoJSONデータの読み込み・フィルタリング |

### 標準的なデータ取得パイプライン

```python
from jaxa.earth import je

# 1. コレクション検索
icl = je.ImageCollectionList()
collections, bands = icl.filter_name(keywords=["GCOM"])

# 2. データ取得（メソッドチェーン必須、順序固定）
ic = je.ImageCollection(collection="データセットID")
ic.filter_date(dlim=["開始日時", "終了日時"])
ic.filter_resolution(ppu=解像度)
ic.filter_bounds(bbox=[min_lon, min_lat, max_lon, max_lat])  # またはgeoj=GeoJSON
ic.select(band="バンド名")
ic.get_images()

# 3. 画像処理・可視化
ip = je.ImageProcess(data=ic)
ip.show_images(cmap="ndvi", clim=[min, max])
```

**重要**: `ImageCollection`のメソッド呼び出し順序は固定:
`filter_date()` → `filter_resolution()` → `filter_bounds()` → `select()` → `get_images()`

### 主要データセット

- **ALOS PRISM AW3D30**: デジタル標高モデル（デフォルト）
- **GCOM-C SGLI**: 衛星画像RGB
- **GSMaP**: 降水量データ
- **JASMES**: 日本域データ
- **Forest/Non-Forest**: 森林分類（2017-2020年）
- **Land Cover Class**: 土地被覆分類
- **MODIS**: 短波放射データ

全データセット一覧: https://data.earth.jaxa.jp/en/datasets/

### ImageProcess 主要メソッド

- `calc_spatial_stats()`: ピクセルレベル空間統計
- `calc_temporal_stats(method_query="mean")`: 時系列統計（mean/max/min/std/median）
- `diff_images(ref)`: 参照画像との差分計算（解像度・範囲一致必須）
- `mask_images(mask, method_query="values_equal", values=[0,1])`: マスキング（range/values_equal/bits_equal）
- `show_images(cmap, clim, output="show")`: 可視化（cmap: "ndvi"/"turbo"/"spectral"）
- `show_spatial_stats(ylim, output="show")`: 統計グラフ表示

### 座標系・解像度

- **EPSG4326**: 標準座標系、PPU 1.25〜36,000
- **EPSG3995/EPSG3031**: 極地域用、PPU 1〜256
- `ppu` (Pixels Per Unit) で解像度を指定

## 統合環境

- **QGIS**: `show_images_qgis()`を使用（`show_images()`の代わり）、QGIS 3.10.6以降
- **Google Colab**: Google Driveマウント経由で使用
- **Claude Desktop MCP**: `mcp_server.py`でローカルMCPサーバーとして統合可能

## API リファレンス

- ドキュメント: https://data.earth.jaxa.jp/api/python/v0.1.5/en/
- ライセンス: https://data.earth.jaxa.jp/license/
- ポータル: https://data.earth.jaxa.jp/
