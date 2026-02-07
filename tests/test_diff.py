"""analyze_diff のテスト"""

from unittest.mock import MagicMock, call, patch

import pytest
from PIL import Image

import app
from conftest import _make_png_bytes


def _default_args(**overrides):
    args = {
        "collection": "col1",
        "band": "band1",
        "date_start_1": "2020-07-01T00:00:00",
        "date_end_1": "2020-09-01T00:00:00",
        "date_start_2": "2021-07-01T00:00:00",
        "date_end_2": "2021-09-01T00:00:00",
        "ppu": 4,
        "bbox_str": "130,30,145,45",
        "cmap": "turbo",
        "clim_min": "0",
        "clim_max": "300",
    }
    args.update(overrides)
    return args


@patch("app._fetch_data")
class TestAnalyzeDiff:
    def _setup_mock(self, mock_fetch):
        ip1 = MagicMock()
        ip2 = MagicMock()
        result_show = MagicMock()
        result_show.png_buffers = [_make_png_bytes()]

        ip1_avg = MagicMock()
        ip1_avg.show_images.return_value = result_show
        ip1.calc_temporal_stats.return_value = ip1_avg

        ip2_avg = MagicMock()
        ip2_avg.show_images.return_value = result_show
        ip2.calc_temporal_stats.return_value = ip2_avg

        ip_diff = MagicMock()
        ip_diff.show_images.return_value = result_show
        ip2_avg.diff_images.return_value = ip_diff

        mock_fetch.side_effect = [ip1, ip2]
        return ip1, ip2, ip1_avg, ip2_avg, ip_diff

    def test_normal(self, mock_fetch):
        self._setup_mock(mock_fetch)
        img1, img2, img_diff, status = app.analyze_diff(**_default_args())
        assert isinstance(img1, Image.Image)
        assert isinstance(img2, Image.Image)
        assert isinstance(img_diff, Image.Image)
        assert "差分解析完了" in status

    def test_returns_pil_images(self, mock_fetch):
        self._setup_mock(mock_fetch)
        img1, img2, img_diff, _ = app.analyze_diff(**_default_args())
        for img in [img1, img2, img_diff]:
            assert isinstance(img, Image.Image)

    def test_fetch_called_twice(self, mock_fetch):
        self._setup_mock(mock_fetch)
        app.analyze_diff(**_default_args())
        assert mock_fetch.call_count == 2

    def test_temporal_stats_uses_mean(self, mock_fetch):
        ip1, ip2, ip1_avg, ip2_avg, ip_diff = self._setup_mock(mock_fetch)
        app.analyze_diff(**_default_args())
        ip1.calc_temporal_stats.assert_called_once_with(method_query="mean")
        ip2.calc_temporal_stats.assert_called_once_with(method_query="mean")

    def test_diff_images_called(self, mock_fetch):
        ip1, ip2, ip1_avg, ip2_avg, ip_diff = self._setup_mock(mock_fetch)
        app.analyze_diff(**_default_args())
        ip2_avg.diff_images.assert_called_once_with(ref=ip1_avg)

    def test_clim_passed(self, mock_fetch):
        ip1, ip2, ip1_avg, ip2_avg, ip_diff = self._setup_mock(mock_fetch)
        app.analyze_diff(**_default_args(clim_min="10", clim_max="50"))
        call_kwargs = ip1_avg.show_images.call_args[1]
        assert call_kwargs["clim"] == [10.0, 50.0]

    def test_empty_buffers(self, mock_fetch):
        ip1 = MagicMock()
        ip2 = MagicMock()
        result_empty = MagicMock()
        result_empty.png_buffers = []

        ip1_avg = MagicMock()
        ip1_avg.show_images.return_value = result_empty
        ip1.calc_temporal_stats.return_value = ip1_avg

        ip2_avg = MagicMock()
        ip2_avg.show_images.return_value = result_empty
        ip2.calc_temporal_stats.return_value = ip2_avg

        ip_diff = MagicMock()
        ip_diff.show_images.return_value = result_empty
        ip2_avg.diff_images.return_value = ip_diff

        mock_fetch.side_effect = [ip1, ip2]

        img1, img2, img_diff, status = app.analyze_diff(**_default_args())
        assert img1 is None
        assert img2 is None
        assert img_diff is None

    def test_exception_handling(self, mock_fetch):
        mock_fetch.side_effect = RuntimeError("fail")
        img1, img2, img_diff, status = app.analyze_diff(**_default_args())
        assert img1 is None
        assert img2 is None
        assert img_diff is None
        assert "エラー" in status

    def test_status_contains_collection(self, mock_fetch):
        self._setup_mock(mock_fetch)
        _, _, _, status = app.analyze_diff(**_default_args(collection="MY_COL"))
        assert "MY_COL" in status

    def test_fetch_receives_correct_dates(self, mock_fetch):
        self._setup_mock(mock_fetch)
        app.analyze_diff(**_default_args())
        calls = mock_fetch.call_args_list
        # 期間1: positional args (collection, band, date_start, date_end, ppu, bbox_str)
        assert calls[0][0][2] == "2020-07-01T00:00:00"
        # 期間2
        assert calls[1][0][2] == "2021-07-01T00:00:00"

    def test_clim_min_only_yields_empty_clim(self, mock_fetch):
        """clim_min のみ指定の場合、clim=[] になる。"""
        ip1, ip2, ip1_avg, ip2_avg, ip_diff = self._setup_mock(mock_fetch)
        app.analyze_diff(**_default_args(clim_min="10", clim_max=""))
        call_kwargs = ip1_avg.show_images.call_args[1]
        assert call_kwargs["clim"] == []

    def test_clim_max_only_yields_empty_clim(self, mock_fetch):
        """clim_max のみ指定の場合、clim=[] になる。"""
        ip1, ip2, ip1_avg, ip2_avg, ip_diff = self._setup_mock(mock_fetch)
        app.analyze_diff(**_default_args(clim_min="", clim_max="300"))
        call_kwargs = ip1_avg.show_images.call_args[1]
        assert call_kwargs["clim"] == []
