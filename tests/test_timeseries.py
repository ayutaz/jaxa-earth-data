"""analyze_timeseries のテスト（バグ修正検証含む）"""

from unittest.mock import MagicMock, patch

import numpy as np
import pandas as pd
import pytest
from PIL import Image

import app
from conftest import _make_png_bytes


def _default_args(**overrides):
    args = {
        "dataset_name": "降水量（日次）- GSMaP",
        "collection": "col1",
        "band": "band1",
        "date_start": "2021-07-01T00:00:00",
        "date_end": "2021-07-03T00:00:00",
        "ppu": 4,
        "bbox_str": "130,30,145,45",
        "cmap": "turbo",
        "clim_min": "0",
        "clim_max": "20",
        "stat_method": "mean",
    }
    args.update(overrides)
    return args


@patch("app._fetch_data")
class TestAnalyzeTimeseries:
    def test_normal(self, mock_fetch, mock_image_process):
        mock_fetch.return_value = mock_image_process
        stat_img, spatial_img, df, status = app.analyze_timeseries(**_default_args())
        assert isinstance(stat_img, Image.Image)
        assert isinstance(spatial_img, Image.Image)
        assert isinstance(df, pd.DataFrame)
        assert "時系列統計完了" in status

    @pytest.mark.parametrize("method", ["mean", "max", "min", "std", "median"])
    def test_stat_methods(self, mock_fetch, mock_image_process, method):
        mock_fetch.return_value = mock_image_process
        app.analyze_timeseries(**_default_args(stat_method=method))
        mock_image_process.calc_temporal_stats.assert_called_with(method_query=method)

    def test_returns_pil_images(self, mock_fetch, mock_image_process):
        mock_fetch.return_value = mock_image_process
        stat_img, spatial_img, df, status = app.analyze_timeseries(**_default_args())
        assert isinstance(stat_img, Image.Image)
        assert isinstance(spatial_img, Image.Image)

    def test_dataframe_columns(self, mock_fetch, mock_image_process):
        mock_fetch.return_value = mock_image_process
        _, _, df, _ = app.analyze_timeseries(**_default_args())
        assert "date" in df.columns
        assert "mean" in df.columns

    def test_dataframe_date_index(self, mock_fetch, mock_image_process):
        mock_fetch.return_value = mock_image_process
        _, _, df, _ = app.analyze_timeseries(**_default_args())
        assert df["date"].tolist() == ["2021-07-01", "2021-07-02", "2021-07-03"]

    def test_exception_handling(self, mock_fetch):
        mock_fetch.side_effect = RuntimeError("fail")
        stat_img, spatial_img, df, status = app.analyze_timeseries(**_default_args())
        assert stat_img is None
        assert spatial_img is None
        assert len(df) == 0
        assert "エラー" in status

    def test_clim_min_only_yields_empty_clim(self, mock_fetch, mock_image_process):
        """clim_min のみ指定の場合、clim=[] になる。"""
        mock_fetch.return_value = mock_image_process
        app.analyze_timeseries(**_default_args(clim_min="10", clim_max=""))
        ip_stats = mock_image_process.calc_temporal_stats.return_value
        call_kwargs = ip_stats.show_images.call_args[1]
        assert call_kwargs["clim"] == []

    def test_clim_max_only_yields_empty_clim(self, mock_fetch, mock_image_process):
        """clim_max のみ指定の場合、clim=[] になる。"""
        mock_fetch.return_value = mock_image_process
        app.analyze_timeseries(**_default_args(clim_min="", clim_max="50"))
        ip_stats = mock_image_process.calc_temporal_stats.return_value
        call_kwargs = ip_stats.show_images.call_args[1]
        assert call_kwargs["clim"] == []


# ---------------------------------------------------------------------------
# バグ修正検証: date_id / timeseries 長さ不一致
# ---------------------------------------------------------------------------
@patch("app._fetch_data")
class TestTimeseriesDateIdSync:
    def test_mismatched_dates_are_synced(self, mock_fetch, mock_image_process_mismatched_dates):
        """date_id (5) > timeseries (3) の場合、date_id が3に切り詰められる。"""
        mock_fetch.return_value = mock_image_process_mismatched_dates
        ip_spatial = mock_image_process_mismatched_dates.calc_spatial_stats.return_value

        app.analyze_timeseries(**_default_args())

        # date_id がtimeseriesのサイズに合わせて切り詰められていること
        assert len(ip_spatial.date_id) == 3

    def test_matched_dates_unchanged(self, mock_fetch, mock_image_process):
        """date_id と timeseries が一致している場合は変更なし。"""
        mock_fetch.return_value = mock_image_process
        ip_spatial = mock_image_process.calc_spatial_stats.return_value
        original_dates = list(ip_spatial.date_id)

        app.analyze_timeseries(**_default_args())

        assert ip_spatial.date_id == original_dates

    def test_synced_dates_preserve_order(self, mock_fetch, mock_image_process_mismatched_dates):
        """切り詰め後も先頭からの順序が保持されること。"""
        mock_fetch.return_value = mock_image_process_mismatched_dates
        ip_spatial = mock_image_process_mismatched_dates.calc_spatial_stats.return_value

        app.analyze_timeseries(**_default_args())

        assert ip_spatial.date_id == ["2021-07-01", "2021-07-02", "2021-07-03"]

    def test_empty_timeseries(self, mock_fetch):
        """timeseries が空の場合はエラーにならない。"""
        ip = MagicMock()
        result_show = MagicMock()
        result_show.png_buffers = [_make_png_bytes()]
        ip.show_images.return_value = result_show

        ip_stats = MagicMock()
        ip_stats.show_images.return_value = result_show
        ip.calc_temporal_stats.return_value = ip_stats

        ip_spatial = MagicMock()
        ip_spatial.timeseries = {}
        ip_spatial.date_id = []
        result_sp = MagicMock()
        result_sp.png_buffers_stats = [_make_png_bytes()]
        ip_spatial.show_spatial_stats.return_value = result_sp
        ip.calc_spatial_stats.return_value = ip_spatial

        mock_fetch.return_value = ip
        stat_img, spatial_img, df, status = app.analyze_timeseries(**_default_args())
        assert "時系列統計完了" in status

    def test_empty_png_buffers_stats(self, mock_fetch, mock_image_process):
        """png_buffers_stats が空の場合 spatial_image は None。"""
        mock_fetch.return_value = mock_image_process
        ip_spatial = mock_image_process.calc_spatial_stats.return_value
        result_sp = ip_spatial.show_spatial_stats.return_value
        result_sp.png_buffers_stats = []

        stat_img, spatial_img, df, status = app.analyze_timeseries(**_default_args())
        assert spatial_img is None

    def test_no_png_buffers_stats_attr(self, mock_fetch):
        """png_buffers_stats 属性がない場合 spatial_image は None。"""
        ip = MagicMock()
        result_show = MagicMock()
        result_show.png_buffers = [_make_png_bytes()]
        ip.show_images.return_value = result_show

        ip_stats = MagicMock()
        ip_stats.show_images.return_value = result_show
        ip.calc_temporal_stats.return_value = ip_stats

        ip_spatial = MagicMock()
        ip_spatial.timeseries = {"mean": np.array([[1.0], [2.0], [3.0]])}
        ip_spatial.date_id = ["2021-07-01", "2021-07-02", "2021-07-03"]
        result_sp = MagicMock(spec=[])  # no attributes
        ip_spatial.show_spatial_stats.return_value = result_sp
        ip.calc_spatial_stats.return_value = ip_spatial

        mock_fetch.return_value = ip
        stat_img, spatial_img, df, status = app.analyze_timeseries(**_default_args())
        assert spatial_img is None

    def test_timeseries_non_dict(self, mock_fetch):
        """timeseries が dict でない場合は空 DataFrame。"""
        ip = MagicMock()
        result_show = MagicMock()
        result_show.png_buffers = [_make_png_bytes()]
        ip.show_images.return_value = result_show

        ip_stats = MagicMock()
        ip_stats.show_images.return_value = result_show
        ip.calc_temporal_stats.return_value = ip_stats

        ip_spatial = MagicMock()
        ip_spatial.timeseries = None
        ip_spatial.date_id = []
        result_sp = MagicMock()
        result_sp.png_buffers_stats = [_make_png_bytes()]
        ip_spatial.show_spatial_stats.return_value = result_sp
        ip.calc_spatial_stats.return_value = ip_spatial

        mock_fetch.return_value = ip
        _, _, df, _ = app.analyze_timeseries(**_default_args())
        assert len(df) == 0

    def test_short_date_id_synced(self, mock_fetch, mock_image_process_short_dates):
        """date_id (2) < timeseries (3) の場合、両方が min(2,3)=2 に切り詰められる。"""
        mock_fetch.return_value = mock_image_process_short_dates
        ip_spatial = mock_image_process_short_dates.calc_spatial_stats.return_value

        stat_img, spatial_img, df, status = app.analyze_timeseries(**_default_args())

        # date_id と timeseries が2件に同期されること
        assert len(ip_spatial.date_id) == 2
        assert ip_spatial.timeseries["mean"].shape[0] == 2
        assert "時系列統計完了" in status

    def test_show_spatial_stats_fallback(self, mock_fetch, mock_image_process_show_spatial_raises):
        """show_spatial_stats が ValueError を発生させた場合、フォールバックで描画する。"""
        mock_fetch.return_value = mock_image_process_show_spatial_raises
        stat_img, spatial_img, df, status = app.analyze_timeseries(**_default_args())

        assert isinstance(spatial_img, Image.Image)
        assert "時系列統計完了" in status

    def test_show_spatial_stats_fallback_no_timeseries(self, mock_fetch):
        """show_spatial_stats がエラー、timeseries も空の場合は spatial_image=None。"""
        ip = MagicMock()
        result_show = MagicMock()
        result_show.png_buffers = [_make_png_bytes()]
        ip.show_images.return_value = result_show

        ip_stats = MagicMock()
        ip_stats.show_images.return_value = result_show
        ip.calc_temporal_stats.return_value = ip_stats

        ip_spatial = MagicMock()
        ip_spatial.timeseries = {}
        ip_spatial.date_id = []
        ip_spatial.show_spatial_stats.side_effect = ValueError("empty")
        ip.calc_spatial_stats.return_value = ip_spatial

        mock_fetch.return_value = ip
        stat_img, spatial_img, df, status = app.analyze_timeseries(**_default_args())
        assert spatial_img is None
        assert "時系列統計完了" in status
