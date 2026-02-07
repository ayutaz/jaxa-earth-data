"""JAXA Earth Data Gradio Viewer

JAXA Earth API (jaxa-earth v0.1.5) を使った衛星データ閲覧アプリ。
5つのタブで構成: コレクション検索、画像ビューア、時系列解析、差分解析、マスキング
"""

import io
import traceback

import gradio as gr
import matplotlib
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from PIL import Image

matplotlib.use("Agg")

from jaxa.earth import je

# ---------------------------------------------------------------------------
# データセット定義
# ---------------------------------------------------------------------------
DATASETS = {
    # --- 大気・降水 ---
    "降水量（日次）- GSMaP": {
        "collection": "JAXA.EORC_GSMaP_standard.Gauge.00Z-23Z.v6_daily",
        "band": "PRECIP",
        "date_start": "2021-07-01T00:00:00",
        "date_end": "2021-07-03T00:00:00",
        "ppu": 4,
        "bbox": [130.0, 30.0, 145.0, 45.0],
        "cmap": "turbo",
        "clim": [0, 20],
    },
    "降水量（月次）- GSMaP": {
        "collection": "JAXA.EORC_GSMaP_standard.Gauge.00Z-23Z.v6_monthly",
        "band": "PRECIP",
        "date_start": "2021-01-01T00:00:00",
        "date_end": "2021-03-01T00:00:00",
        "ppu": 4,
        "bbox": [130.0, 30.0, 145.0, 45.0],
        "cmap": "turbo",
        "clim": [0, 300],
    },
    "降水量（半月・平年値）- GSMaP": {
        "collection": "JAXA.EORC_GSMaP_standard.Gauge.00Z-23Z.v6_half-monthly-normal",
        "band": "PRECIP_2012_2021",
        "date_start": "",
        "date_end": "",
        "ppu": 4,
        "bbox": [130.0, 30.0, 145.0, 45.0],
        "cmap": "turbo",
        "clim": [0, 15],
    },
    # --- 陸域 ---
    "デジタル標高モデル - AW3D30": {
        "collection": "JAXA.EORC_ALOS.PRISM_AW3D30.v3.2_global",
        "band": "DSM",
        "date_start": "",
        "date_end": "",
        "ppu": 16,
        "bbox": [139.5, 35.5, 140.0, 36.0],
        "cmap": "spectral",
        "clim": [0, 2000],
    },
    "森林/非森林マップ - PALSAR-2": {
        "collection": "JAXA.EORC_ALOS-2.PALSAR-2_FNF.v2.1.0_global_yearly",
        "band": "FNF",
        "date_start": "2020-01-01T00:00:00",
        "date_end": "2020-12-31T00:00:00",
        "ppu": 16,
        "bbox": [139.0, 35.0, 140.0, 36.0],
        "cmap": "ndvi",
        "clim": [0, 3],
    },
    "土地被覆分類 - PROBA-V": {
        "collection": "Copernicus.C3S_PROBA-V_LCCS_global_yearly",
        "band": "LCCS",
        "date_start": "2019-01-01T00:00:00",
        "date_end": "2019-12-31T00:00:00",
        "ppu": 16,
        "bbox": [139.0, 35.0, 140.0, 36.0],
        "cmap": "spectral",
        "clim": [0, 220],
    },
    "陸域表面温度（MODIS半月）": {
        "collection": "NASA.EOSDIS_Terra.MODIS_MOD11C1-LST.daytime.v061_global_half-monthly",
        "band": "LST",
        "date_start": "2021-07-01T00:00:00",
        "date_end": "2021-07-31T00:00:00",
        "ppu": 4,
        "bbox": [130.0, 30.0, 145.0, 45.0],
        "cmap": "turbo",
        "clim": [270, 320],
    },
    "陸域表面温度（MODIS平年値）": {
        "collection": "NASA.EOSDIS_Aqua.MODIS_MYD11C1-LST.daytime.v061_global_half-monthly-normal",
        "band": "LST_2012_2021",
        "date_start": "",
        "date_end": "",
        "ppu": 4,
        "bbox": [130.0, 30.0, 145.0, 45.0],
        "cmap": "turbo",
        "clim": [270, 320],
    },
    "土壌水分量 - AMSR2": {
        "collection": "JAXA.G-Portal_GCOM-W.AMSR2_standard.L3-SMC.daytime.v3_global_daily",
        "band": "SMC",
        "date_start": "2021-07-01T00:00:00",
        "date_end": "2021-07-03T00:00:00",
        "ppu": 4,
        "bbox": [130.0, 30.0, 145.0, 45.0],
        "cmap": "turbo",
        "clim": [0, 60],
    },
    "植生指数 NDVI（MODIS月次）": {
        "collection": "JAXA.JASMES_Terra.MODIS-Aqua.MODIS_ndvi.v811_global_monthly",
        "band": "ndvi",
        "date_start": "2021-07-01T00:00:00",
        "date_end": "2021-09-01T00:00:00",
        "ppu": 4,
        "bbox": [130.0, 30.0, 145.0, 45.0],
        "cmap": "ndvi",
        "clim": [0, 1],
    },
    "植生指数 NDVI（MODIS平年値）": {
        "collection": "JAXA.JASMES_Terra.MODIS-Aqua.MODIS_ndvi.v811_global_monthly-normal",
        "band": "ndvi_2012_2021",
        "date_start": "",
        "date_end": "",
        "ppu": 4,
        "bbox": [130.0, 30.0, 145.0, 45.0],
        "cmap": "ndvi",
        "clim": [0, 1],
    },
    "短波放射（日次）- MODIS": {
        "collection": "JAXA.JASMES_Aqua.MODIS_swr.v811_global_daily",
        "band": "swr",
        "date_start": "2021-07-01T00:00:00",
        "date_end": "2021-07-03T00:00:00",
        "ppu": 4,
        "bbox": [130.0, 30.0, 145.0, 45.0],
        "cmap": "turbo",
        "clim": [0, 400],
    },
    "短波放射（半月・平年値）- MODIS": {
        "collection": "JAXA.JASMES_Aqua.MODIS_swr.v811_global_half-monthly-normal",
        "band": "swr_2012_2021",
        "date_start": "",
        "date_end": "",
        "ppu": 4,
        "bbox": [130.0, 30.0, 145.0, 45.0],
        "cmap": "turbo",
        "clim": [0, 400],
    },
    # --- 海洋 ---
    "海面水温 SST（GCOM-C 日次）": {
        "collection": "JAXA.G-Portal_GCOM-C.SGLI_standard.L3-SST.daytime.v3_global_daily",
        "band": "SST",
        "date_start": "2021-07-01T00:00:00",
        "date_end": "2021-07-03T00:00:00",
        "ppu": 4,
        "bbox": [125.0, 25.0, 150.0, 50.0],
        "cmap": "turbo",
        "clim": [270, 310],
    },
    "海面水温 SST（GCOM-C 月次）": {
        "collection": "JAXA.G-Portal_GCOM-C.SGLI_standard.L3-SST.daytime.v3_global_monthly",
        "band": "SST",
        "date_start": "2021-07-01T00:00:00",
        "date_end": "2021-09-01T00:00:00",
        "ppu": 4,
        "bbox": [125.0, 25.0, 150.0, 50.0],
        "cmap": "turbo",
        "clim": [270, 310],
    },
    "クロロフィルa濃度（GCOM-C 日次）": {
        "collection": "JAXA.G-Portal_GCOM-C.SGLI_standard.L3-CHLA.v3_global_daily",
        "band": "CHLA",
        "date_start": "2021-07-01T00:00:00",
        "date_end": "2021-07-03T00:00:00",
        "ppu": 4,
        "bbox": [125.0, 25.0, 150.0, 50.0],
        "cmap": "turbo",
        "clim": [0, 10],
    },
    "クロロフィルa濃度（GCOM-C 月次）": {
        "collection": "JAXA.G-Portal_GCOM-C.SGLI_standard.L3-CHLA.v3_global_monthly",
        "band": "CHLA",
        "date_start": "2021-07-01T00:00:00",
        "date_end": "2021-09-01T00:00:00",
        "ppu": 4,
        "bbox": [125.0, 25.0, 150.0, 50.0],
        "cmap": "turbo",
        "clim": [0, 10],
    },
    "海氷密接度（AMSR2 北極）": {
        "collection": "JAXA.JASMES_GCOM-W.AMSR2_ic0.v201_arctic_daily",
        "band": "ic0",
        "date_start": "2021-03-01T00:00:00",
        "date_end": "2021-03-03T00:00:00",
        "ppu": 4,
        "bbox": [-180.0, 60.0, 180.0, 90.0],
        "cmap": "turbo",
        "clim": [0, 100],
    },
    # --- 衛星画像・その他 ---
    "陸域表面温度 LST（GCOM-C 日次）": {
        "collection": "JAXA.G-Portal_GCOM-C.SGLI_standard.L3-LST.daytime.v3_global_daily",
        "band": "LST",
        "date_start": "2021-07-01T00:00:00",
        "date_end": "2021-07-03T00:00:00",
        "ppu": 4,
        "bbox": [130.0, 30.0, 145.0, 45.0],
        "cmap": "turbo",
        "clim": [270, 320],
    },
    "植生指数 NDVI（GCOM-C 月次）": {
        "collection": "JAXA.G-Portal_GCOM-C.SGLI_standard.L3-NDVI.v3_global_monthly",
        "band": "NDVI",
        "date_start": "2021-07-01T00:00:00",
        "date_end": "2021-09-01T00:00:00",
        "ppu": 4,
        "bbox": [130.0, 30.0, 145.0, 45.0],
        "cmap": "ndvi",
        "clim": [0, 1],
    },
}

DATASET_NAMES = list(DATASETS.keys())


# ---------------------------------------------------------------------------
# ヘルパー関数
# ---------------------------------------------------------------------------
def _fetch_data(collection, band, date_start, date_end, ppu, bbox_str):
    """ImageCollection を取得して ImageProcess を返す。"""
    bbox = [float(x.strip()) for x in bbox_str.split(",")]
    if len(bbox) != 4:
        raise ValueError("bbox は4つの値をカンマ区切りで指定してください（例: 130,30,145,45）")

    ic = je.ImageCollection(collection=collection)
    if date_start and date_end:
        ic.filter_date(dlim=[date_start, date_end])
    else:
        ic.filter_date()
    ic.filter_resolution(ppu=int(ppu))
    ic.filter_bounds(bbox=bbox)
    ic.select(band=band)
    ic.get_images()
    return je.ImageProcess(data=ic)


def _png_bytes_to_pil(png_bytes):
    """PNG バイト列を PIL Image に変換。"""
    return Image.open(io.BytesIO(png_bytes))


def _fill_defaults(dataset_name):
    """選択されたデータセット名からデフォルトパラメータを返す。"""
    ds = DATASETS[dataset_name]
    bbox_str = ", ".join(str(v) for v in ds["bbox"])
    return (
        ds["collection"],
        ds["band"],
        ds["date_start"],
        ds["date_end"],
        ds["ppu"],
        bbox_str,
        ds["cmap"],
        str(ds["clim"][0]),
        str(ds["clim"][1]),
    )


def _build_spatial_stats_chart(ip_spatial):
    """show_spatial_stats のフォールバック: matplotlib で直接描画。

    ライブラリ内部の date_id / timeseries 長さ不一致バグを回避するため、
    matplotlib で直接グラフを描画して PIL Image を返す。
    """
    ts = ip_spatial.timeseries
    if not ts or "mean" not in ts:
        return None

    dates = ip_spatial.date_id or [str(i) for i in range(ts["mean"].shape[0])]
    mean_vals = ts["mean"]
    std_vals = ts.get("std")

    # 2D (n_times, n_bands) → 最初のバンドのみ
    if mean_vals.ndim == 2:
        mean_vals = mean_vals[:, 0]
        if std_vals is not None and std_vals.ndim == 2:
            std_vals = std_vals[:, 0]

    # 長さ同期
    n = min(len(dates), len(mean_vals))
    dates = dates[:n]
    mean_vals = mean_vals[:n]

    fig, ax = plt.subplots()
    x = range(n)
    ax.errorbar(
        x,
        mean_vals,
        yerr=std_vals[:n] if std_vals is not None else None,
        fmt="ob-",
        linewidth=2,
        capsize=4,
        elinewidth=1,
    )
    ax.set_xticks(list(x))
    ax.set_xticklabels(dates, rotation=90, ha="right")
    ax.set_title(getattr(ip_spatial, "collection", ""))
    ax.grid(color="gray", linestyle="--", linewidth=0.5)
    fig.tight_layout()

    buf = io.BytesIO()
    fig.savefig(buf, format="png")
    plt.close(fig)
    buf.seek(0)
    return Image.open(buf)


# ---------------------------------------------------------------------------
# Tab 1: コレクション検索
# ---------------------------------------------------------------------------
def search_collections(keyword):
    """キーワードでコレクション検索。空文字なら全件取得。"""
    try:
        icl = je.ImageCollectionList()
        keywords = [k.strip() for k in keyword.split(",") if k.strip()] if keyword else []
        collections, bands = icl.filter_name(keywords=keywords)
        rows = []
        for col, bnd in zip(collections, bands):
            rows.append({"Collection ID": col, "バンド": ", ".join(bnd)})
        df = pd.DataFrame(rows)
        return df, f"{len(rows)} 件のコレクションが見つかりました"
    except Exception:
        return pd.DataFrame(), f"エラー:\n{traceback.format_exc()}"


# ---------------------------------------------------------------------------
# Tab 2: 衛星画像ビューア
# ---------------------------------------------------------------------------
def view_images(dataset_name, collection, band, date_start, date_end, ppu, bbox_str, cmap, clim_min, clim_max):
    """衛星画像を取得・可視化して PIL 画像のリストで返す。"""
    try:
        ip = _fetch_data(collection, band, date_start, date_end, int(ppu), bbox_str)
        clim = []
        if clim_min and clim_max:
            clim = [float(clim_min), float(clim_max)]
        result = ip.show_images(cmap=cmap or "turbo", clim=clim, output="png_buffer")
        images = [_png_bytes_to_pil(buf) for buf in result.png_buffers]
        status = f"{len(images)} 枚の画像を取得しました（{collection} / {band}）"
        return images, status
    except Exception:
        return [], f"エラー:\n{traceback.format_exc()}"


# ---------------------------------------------------------------------------
# Tab 3: 時系列解析
# ---------------------------------------------------------------------------
def analyze_timeseries(dataset_name, collection, band, date_start, date_end, ppu, bbox_str, cmap, clim_min, clim_max, stat_method):
    """時系列統計を計算し、画像と統計グラフを返す。"""
    try:
        ip = _fetch_data(collection, band, date_start, date_end, int(ppu), bbox_str)

        # 時系列統計
        ip_stats = ip.calc_temporal_stats(method_query=stat_method)
        clim = []
        if clim_min and clim_max:
            clim = [float(clim_min), float(clim_max)]
        result = ip_stats.show_images(cmap=cmap or "turbo", clim=clim, output="png_buffer")
        stat_image = _png_bytes_to_pil(result.png_buffers[0]) if result.png_buffers else None

        # 空間統計
        ip_spatial = ip.calc_spatial_stats()

        # ---- ワークアラウンド: date_id / timeseries 長さ双方向同期 ----
        if ip_spatial.timeseries and "mean" in ip_spatial.timeseries:
            n_ts = ip_spatial.timeseries["mean"].shape[0]
            n_dates = len(ip_spatial.date_id) if ip_spatial.date_id else 0
            if n_dates != n_ts:
                n_min = min(n_ts, n_dates) if n_dates > 0 else n_ts
                ip_spatial.date_id = (
                    ip_spatial.date_id or [f"T{i}" for i in range(n_ts)]
                )[:n_min]
                for key in list(ip_spatial.timeseries):
                    arr = ip_spatial.timeseries[key]
                    if hasattr(arr, "shape") and arr.shape[0] != n_min:
                        ip_spatial.timeseries[key] = arr[:n_min]

        # show_spatial_stats をフォールバック付きで呼び出し
        spatial_image = None
        try:
            result_sp = ip_spatial.show_spatial_stats(output="png_buffer")
            if hasattr(result_sp, "png_buffers_stats") and result_sp.png_buffers_stats:
                spatial_image = _png_bytes_to_pil(result_sp.png_buffers_stats[0])
        except (ValueError, Exception):
            spatial_image = _build_spatial_stats_chart(ip_spatial)

        # timeseries データをテーブル化
        ts = ip_spatial.timeseries
        if isinstance(ts, dict):
            table_data = {}
            for key, val in ts.items():
                if isinstance(val, np.ndarray):
                    table_data[key] = val.flatten().tolist()
            df = pd.DataFrame(table_data)
            if hasattr(ip_spatial, "date_id") and ip_spatial.date_id:
                df.index = ip_spatial.date_id[: len(df)]
            df.index.name = "date"
            df = df.reset_index()
        else:
            df = pd.DataFrame()

        status = f"時系列統計完了（{stat_method}）- {collection}"
        return stat_image, spatial_image, df, status
    except Exception:
        return None, None, pd.DataFrame(), f"エラー:\n{traceback.format_exc()}"


# ---------------------------------------------------------------------------
# Tab 4: 差分解析
# ---------------------------------------------------------------------------
def analyze_diff(collection, band, date_start_1, date_end_1, date_start_2, date_end_2, ppu, bbox_str, cmap, clim_min, clim_max):
    """2時期の差分解析を実行。"""
    try:
        # 期間1
        ip1 = _fetch_data(collection, band, date_start_1, date_end_1, int(ppu), bbox_str)
        clim = []
        if clim_min and clim_max:
            clim = [float(clim_min), float(clim_max)]

        # 期間1の統計（複数画像の場合は平均）
        ip1_avg = ip1.calc_temporal_stats(method_query="mean")
        result1 = ip1_avg.show_images(cmap=cmap or "turbo", clim=clim, output="png_buffer")
        img1 = _png_bytes_to_pil(result1.png_buffers[0]) if result1.png_buffers else None

        # 期間2
        ip2 = _fetch_data(collection, band, date_start_2, date_end_2, int(ppu), bbox_str)
        ip2_avg = ip2.calc_temporal_stats(method_query="mean")
        result2 = ip2_avg.show_images(cmap=cmap or "turbo", clim=clim, output="png_buffer")
        img2 = _png_bytes_to_pil(result2.png_buffers[0]) if result2.png_buffers else None

        # 差分
        ip_diff = ip2_avg.diff_images(ref=ip1_avg)
        result_diff = ip_diff.show_images(cmap=cmap or "turbo", output="png_buffer")
        img_diff = _png_bytes_to_pil(result_diff.png_buffers[0]) if result_diff.png_buffers else None

        status = f"差分解析完了 - {collection}"
        return img1, img2, img_diff, status
    except Exception:
        return None, None, None, f"エラー:\n{traceback.format_exc()}"


# ---------------------------------------------------------------------------
# Tab 5: マスキング
# ---------------------------------------------------------------------------
def apply_mask(
    data_collection, data_band, mask_collection, mask_band,
    date_start, date_end, ppu, bbox_str,
    cmap, clim_min, clim_max,
    mask_method, mask_values,
):
    """マスキング処理を実行。"""
    try:
        # データ取得
        ip_data = _fetch_data(data_collection, data_band, date_start, date_end, int(ppu), bbox_str)
        # マスクデータ取得
        ip_mask = _fetch_data(mask_collection, mask_band, date_start, date_end, int(ppu), bbox_str)

        # マスク値のパース
        values = [float(v.strip()) for v in mask_values.split(",") if v.strip()]

        # マスク適用
        ip_masked = ip_data.mask_images(mask=ip_mask, method_query=mask_method, values=values)

        clim = []
        if clim_min and clim_max:
            clim = [float(clim_min), float(clim_max)]

        # マスク前
        result_before = ip_data.show_images(cmap=cmap or "turbo", clim=clim, output="png_buffer")
        img_before = _png_bytes_to_pil(result_before.png_buffers[0]) if result_before.png_buffers else None

        # マスク後
        result_after = ip_masked.show_images(cmap=cmap or "turbo", clim=clim, output="png_buffer")
        img_after = _png_bytes_to_pil(result_after.png_buffers[0]) if result_after.png_buffers else None

        status = f"マスキング完了（{mask_method}, values={values}）"
        return img_before, img_after, status
    except Exception:
        return None, None, f"エラー:\n{traceback.format_exc()}"


# ---------------------------------------------------------------------------
# Gradio UI
# ---------------------------------------------------------------------------
def build_app():
    with gr.Blocks(title="JAXA Earth Data Viewer") as app:
        gr.Markdown("# JAXA Earth Data Viewer\nJAXA Earth API を使った衛星データ閲覧アプリ")

        # ===== Tab 1: コレクション検索 =====
        with gr.Tab("コレクション検索"):
            gr.Markdown("### コレクション一覧の検索\nキーワードをカンマ区切りで入力（空欄で全件取得）")
            with gr.Row():
                search_input = gr.Textbox(label="キーワード", placeholder="例: GSMaP, NDVI", scale=3)
                search_btn = gr.Button("検索", variant="primary", scale=1)
            search_status = gr.Textbox(label="ステータス", interactive=False)
            search_result = gr.Dataframe(label="コレクション一覧", interactive=False)
            search_btn.click(search_collections, inputs=[search_input], outputs=[search_result, search_status])

        # ===== Tab 2: 衛星画像ビューア =====
        with gr.Tab("衛星画像ビューア"):
            gr.Markdown("### 衛星画像の取得と表示")
            with gr.Row():
                ds_dropdown = gr.Dropdown(choices=DATASET_NAMES, label="データセット", value=DATASET_NAMES[0], scale=2)
                load_defaults_btn = gr.Button("デフォルト値をセット", scale=1)

            with gr.Row():
                v_collection = gr.Textbox(label="Collection ID", value=DATASETS[DATASET_NAMES[0]]["collection"])
                v_band = gr.Textbox(label="バンド", value=DATASETS[DATASET_NAMES[0]]["band"])
            with gr.Row():
                v_date_start = gr.Textbox(label="開始日時", value=DATASETS[DATASET_NAMES[0]]["date_start"], placeholder="例: 2021-07-01T00:00:00")
                v_date_end = gr.Textbox(label="終了日時", value=DATASETS[DATASET_NAMES[0]]["date_end"], placeholder="例: 2021-07-31T00:00:00")
            with gr.Row():
                v_ppu = gr.Slider(minimum=1, maximum=100, step=1, value=DATASETS[DATASET_NAMES[0]]["ppu"], label="PPU（解像度）")
                v_bbox = gr.Textbox(label="Bounding Box (min_lon, min_lat, max_lon, max_lat)", value=", ".join(str(v) for v in DATASETS[DATASET_NAMES[0]]["bbox"]))
            with gr.Row():
                v_cmap = gr.Dropdown(choices=["turbo", "ndvi", "spectral"], value=DATASETS[DATASET_NAMES[0]]["cmap"], label="カラーマップ")
                v_clim_min = gr.Textbox(label="色範囲 最小値", value=str(DATASETS[DATASET_NAMES[0]]["clim"][0]))
                v_clim_max = gr.Textbox(label="色範囲 最大値", value=str(DATASETS[DATASET_NAMES[0]]["clim"][1]))

            view_btn = gr.Button("画像を取得・表示", variant="primary")
            view_status = gr.Textbox(label="ステータス", interactive=False)
            view_gallery = gr.Gallery(label="衛星画像", columns=2, height=500)

            load_defaults_btn.click(
                _fill_defaults,
                inputs=[ds_dropdown],
                outputs=[v_collection, v_band, v_date_start, v_date_end, v_ppu, v_bbox, v_cmap, v_clim_min, v_clim_max],
            )
            view_btn.click(
                view_images,
                inputs=[ds_dropdown, v_collection, v_band, v_date_start, v_date_end, v_ppu, v_bbox, v_cmap, v_clim_min, v_clim_max],
                outputs=[view_gallery, view_status],
            )

        # ===== Tab 3: 時系列解析 =====
        with gr.Tab("時系列解析"):
            gr.Markdown("### 時系列統計解析\n複数日の画像を取得し、統計処理（平均・最大・最小など）を実行")
            with gr.Row():
                ts_dropdown = gr.Dropdown(choices=DATASET_NAMES, label="データセット", value=DATASET_NAMES[0], scale=2)
                ts_load_btn = gr.Button("デフォルト値をセット", scale=1)

            with gr.Row():
                ts_collection = gr.Textbox(label="Collection ID", value=DATASETS[DATASET_NAMES[0]]["collection"])
                ts_band = gr.Textbox(label="バンド", value=DATASETS[DATASET_NAMES[0]]["band"])
            with gr.Row():
                ts_date_start = gr.Textbox(label="開始日時", value=DATASETS[DATASET_NAMES[0]]["date_start"])
                ts_date_end = gr.Textbox(label="終了日時", value=DATASETS[DATASET_NAMES[0]]["date_end"])
            with gr.Row():
                ts_ppu = gr.Slider(minimum=1, maximum=100, step=1, value=DATASETS[DATASET_NAMES[0]]["ppu"], label="PPU")
                ts_bbox = gr.Textbox(label="Bounding Box", value=", ".join(str(v) for v in DATASETS[DATASET_NAMES[0]]["bbox"]))
            with gr.Row():
                ts_cmap = gr.Dropdown(choices=["turbo", "ndvi", "spectral"], value="turbo", label="カラーマップ")
                ts_clim_min = gr.Textbox(label="色範囲 最小値", value=str(DATASETS[DATASET_NAMES[0]]["clim"][0]))
                ts_clim_max = gr.Textbox(label="色範囲 最大値", value=str(DATASETS[DATASET_NAMES[0]]["clim"][1]))
            ts_stat_method = gr.Radio(choices=["mean", "max", "min", "std", "median"], value="mean", label="統計手法")

            ts_btn = gr.Button("時系列解析を実行", variant="primary")
            ts_status = gr.Textbox(label="ステータス", interactive=False)

            with gr.Row():
                ts_stat_image = gr.Image(label="統計画像（時系列集約）", height=400)
                ts_spatial_image = gr.Image(label="空間統計グラフ", height=400)
            ts_table = gr.Dataframe(label="統計データテーブル", interactive=False)

            def _ts_fill_defaults(name):
                return _fill_defaults(name)

            ts_load_btn.click(
                _ts_fill_defaults,
                inputs=[ts_dropdown],
                outputs=[ts_collection, ts_band, ts_date_start, ts_date_end, ts_ppu, ts_bbox, ts_cmap, ts_clim_min, ts_clim_max],
            )
            ts_btn.click(
                analyze_timeseries,
                inputs=[ts_dropdown, ts_collection, ts_band, ts_date_start, ts_date_end, ts_ppu, ts_bbox, ts_cmap, ts_clim_min, ts_clim_max, ts_stat_method],
                outputs=[ts_stat_image, ts_spatial_image, ts_table, ts_status],
            )

        # ===== Tab 4: 差分解析 =====
        with gr.Tab("差分解析"):
            gr.Markdown("### 2時期の差分解析\n異なる時期のデータを比較し、差分を可視化")
            with gr.Row():
                diff_collection = gr.Textbox(label="Collection ID", value="JAXA.EORC_GSMaP_standard.Gauge.00Z-23Z.v6_monthly")
                diff_band = gr.Textbox(label="バンド", value="PRECIP")
            gr.Markdown("**期間1（参照）**")
            with gr.Row():
                diff_date_start_1 = gr.Textbox(label="開始日時", value="2020-07-01T00:00:00")
                diff_date_end_1 = gr.Textbox(label="終了日時", value="2020-09-01T00:00:00")
            gr.Markdown("**期間2（比較対象）**")
            with gr.Row():
                diff_date_start_2 = gr.Textbox(label="開始日時", value="2021-07-01T00:00:00")
                diff_date_end_2 = gr.Textbox(label="終了日時", value="2021-09-01T00:00:00")
            with gr.Row():
                diff_ppu = gr.Slider(minimum=1, maximum=100, step=1, value=4, label="PPU")
                diff_bbox = gr.Textbox(label="Bounding Box", value="130.0, 30.0, 145.0, 45.0")
            with gr.Row():
                diff_cmap = gr.Dropdown(choices=["turbo", "ndvi", "spectral"], value="turbo", label="カラーマップ")
                diff_clim_min = gr.Textbox(label="色範囲 最小値", value="0")
                diff_clim_max = gr.Textbox(label="色範囲 最大値", value="300")

            diff_btn = gr.Button("差分解析を実行", variant="primary")
            diff_status = gr.Textbox(label="ステータス", interactive=False)
            with gr.Row():
                diff_img1 = gr.Image(label="期間1（参照）", height=350)
                diff_img2 = gr.Image(label="期間2（比較）", height=350)
                diff_img_diff = gr.Image(label="差分", height=350)

            diff_btn.click(
                analyze_diff,
                inputs=[
                    diff_collection, diff_band,
                    diff_date_start_1, diff_date_end_1,
                    diff_date_start_2, diff_date_end_2,
                    diff_ppu, diff_bbox,
                    diff_cmap, diff_clim_min, diff_clim_max,
                ],
                outputs=[diff_img1, diff_img2, diff_img_diff, diff_status],
            )

        # ===== Tab 5: マスキング =====
        with gr.Tab("マスキング"):
            gr.Markdown("### マスキング処理\nマスクデータを使ってデータをフィルタリング")
            gr.Markdown("**対象データ**")
            with gr.Row():
                mask_data_collection = gr.Textbox(label="Collection ID", value="JAXA.EORC_ALOS.PRISM_AW3D30.v3.2_global")
                mask_data_band = gr.Textbox(label="バンド", value="DSM")
            gr.Markdown("**マスクデータ**")
            with gr.Row():
                mask_mask_collection = gr.Textbox(label="マスク Collection ID", value="JAXA.EORC_ALOS.PRISM_AW3D30.v3.2_global")
                mask_mask_band = gr.Textbox(label="マスクバンド", value="MSK")
            with gr.Row():
                mask_date_start = gr.Textbox(label="開始日時", value="")
                mask_date_end = gr.Textbox(label="終了日時", value="")
            with gr.Row():
                mask_ppu = gr.Slider(minimum=1, maximum=100, step=1, value=16, label="PPU")
                mask_bbox = gr.Textbox(label="Bounding Box", value="139.5, 35.5, 140.0, 36.0")
            with gr.Row():
                mask_cmap = gr.Dropdown(choices=["turbo", "ndvi", "spectral"], value="spectral", label="カラーマップ")
                mask_clim_min = gr.Textbox(label="色範囲 最小値", value="0")
                mask_clim_max = gr.Textbox(label="色範囲 最大値", value="2000")
            with gr.Row():
                mask_method = gr.Radio(
                    choices=["values_equal", "range", "bits_equal"],
                    value="values_equal",
                    label="マスク手法",
                )
                mask_values = gr.Textbox(label="マスク値（カンマ区切り）", value="0, 1", placeholder="例: 0, 1")

            mask_btn = gr.Button("マスキングを実行", variant="primary")
            mask_status = gr.Textbox(label="ステータス", interactive=False)
            with gr.Row():
                mask_img_before = gr.Image(label="マスク前", height=400)
                mask_img_after = gr.Image(label="マスク後", height=400)

            mask_btn.click(
                apply_mask,
                inputs=[
                    mask_data_collection, mask_data_band,
                    mask_mask_collection, mask_mask_band,
                    mask_date_start, mask_date_end,
                    mask_ppu, mask_bbox,
                    mask_cmap, mask_clim_min, mask_clim_max,
                    mask_method, mask_values,
                ],
                outputs=[mask_img_before, mask_img_after, mask_status],
            )

    return app


if __name__ == "__main__":
    app = build_app()
    app.launch(theme=gr.themes.Soft(), server_port=7861)
