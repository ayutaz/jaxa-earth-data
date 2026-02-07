"""apply_mask のテスト"""

from unittest.mock import MagicMock, patch

import pytest
from PIL import Image

import app
from conftest import _make_png_bytes


def _default_args(**overrides):
    args = {
        "data_collection": "col_data",
        "data_band": "band_data",
        "mask_collection": "col_mask",
        "mask_band": "band_mask",
        "date_start": "",
        "date_end": "",
        "ppu": 16,
        "bbox_str": "139.5,35.5,140.0,36.0",
        "cmap": "spectral",
        "clim_min": "0",
        "clim_max": "2000",
        "mask_method": "values_equal",
        "mask_values": "0, 1",
    }
    args.update(overrides)
    return args


@patch("app._fetch_data")
class TestApplyMask:
    def _setup_mock(self, mock_fetch):
        ip_data = MagicMock()
        ip_mask = MagicMock()
        result_show = MagicMock()
        result_show.png_buffers = [_make_png_bytes()]

        ip_data.show_images.return_value = result_show
        ip_masked = MagicMock()
        ip_masked.show_images.return_value = result_show
        ip_data.mask_images.return_value = ip_masked

        mock_fetch.side_effect = [ip_data, ip_mask]
        return ip_data, ip_mask, ip_masked

    def test_normal(self, mock_fetch):
        self._setup_mock(mock_fetch)
        img_before, img_after, status = app.apply_mask(**_default_args())
        assert isinstance(img_before, Image.Image)
        assert isinstance(img_after, Image.Image)
        assert "マスキング完了" in status

    def test_returns_pil_images(self, mock_fetch):
        self._setup_mock(mock_fetch)
        img_before, img_after, _ = app.apply_mask(**_default_args())
        assert isinstance(img_before, Image.Image)
        assert isinstance(img_after, Image.Image)

    def test_fetch_called_twice(self, mock_fetch):
        self._setup_mock(mock_fetch)
        app.apply_mask(**_default_args())
        assert mock_fetch.call_count == 2

    def test_values_parsed(self, mock_fetch):
        ip_data, ip_mask, ip_masked = self._setup_mock(mock_fetch)
        app.apply_mask(**_default_args(mask_values="0, 1, 2"))
        call_kwargs = ip_data.mask_images.call_args[1]
        assert call_kwargs["values"] == [0.0, 1.0, 2.0]

    def test_single_value(self, mock_fetch):
        ip_data, ip_mask, ip_masked = self._setup_mock(mock_fetch)
        app.apply_mask(**_default_args(mask_values="1"))
        call_kwargs = ip_data.mask_images.call_args[1]
        assert call_kwargs["values"] == [1.0]

    def test_mask_method_values_equal(self, mock_fetch):
        ip_data, ip_mask, ip_masked = self._setup_mock(mock_fetch)
        app.apply_mask(**_default_args(mask_method="values_equal"))
        call_kwargs = ip_data.mask_images.call_args[1]
        assert call_kwargs["method_query"] == "values_equal"

    def test_mask_method_range(self, mock_fetch):
        ip_data, ip_mask, ip_masked = self._setup_mock(mock_fetch)
        app.apply_mask(**_default_args(mask_method="range"))
        call_kwargs = ip_data.mask_images.call_args[1]
        assert call_kwargs["method_query"] == "range"

    def test_clim_passed(self, mock_fetch):
        ip_data, ip_mask, ip_masked = self._setup_mock(mock_fetch)
        app.apply_mask(**_default_args(clim_min="100", clim_max="500"))
        call_kwargs = ip_data.show_images.call_args[1]
        assert call_kwargs["clim"] == [100.0, 500.0]

    def test_exception_handling(self, mock_fetch):
        mock_fetch.side_effect = RuntimeError("fail")
        img_before, img_after, status = app.apply_mask(**_default_args())
        assert img_before is None
        assert img_after is None
        assert "エラー" in status

    def test_status_contains_method_and_values(self, mock_fetch):
        self._setup_mock(mock_fetch)
        _, _, status = app.apply_mask(**_default_args())
        assert "values_equal" in status

    def test_mask_method_bits_equal(self, mock_fetch):
        ip_data, ip_mask, ip_masked = self._setup_mock(mock_fetch)
        app.apply_mask(**_default_args(mask_method="bits_equal"))
        call_kwargs = ip_data.mask_images.call_args[1]
        assert call_kwargs["method_query"] == "bits_equal"

    def test_mask_values_empty_string(self, mock_fetch):
        """mask_values が空文字列の場合、values=[] になる。"""
        ip_data, ip_mask, ip_masked = self._setup_mock(mock_fetch)
        app.apply_mask(**_default_args(mask_values=""))
        call_kwargs = ip_data.mask_images.call_args[1]
        assert call_kwargs["values"] == []

    def test_mask_values_spaces_only(self, mock_fetch):
        """mask_values がスペースのみの場合、values=[] になる。"""
        ip_data, ip_mask, ip_masked = self._setup_mock(mock_fetch)
        app.apply_mask(**_default_args(mask_values="   "))
        call_kwargs = ip_data.mask_images.call_args[1]
        assert call_kwargs["values"] == []

    def test_mask_values_non_numeric_raises(self, mock_fetch):
        """mask_values に非数値がある場合、エラーとして処理される。"""
        self._setup_mock(mock_fetch)
        img_before, img_after, status = app.apply_mask(**_default_args(mask_values="abc, 1"))
        assert img_before is None
        assert "エラー" in status

    def test_clim_min_only_yields_empty_clim(self, mock_fetch):
        """clim_min のみ指定の場合、clim=[] になる。"""
        ip_data, ip_mask, ip_masked = self._setup_mock(mock_fetch)
        app.apply_mask(**_default_args(clim_min="100", clim_max=""))
        call_kwargs = ip_data.show_images.call_args[1]
        assert call_kwargs["clim"] == []

    def test_clim_max_only_yields_empty_clim(self, mock_fetch):
        """clim_max のみ指定の場合、clim=[] になる。"""
        ip_data, ip_mask, ip_masked = self._setup_mock(mock_fetch)
        app.apply_mask(**_default_args(clim_min="", clim_max="500"))
        call_kwargs = ip_data.show_images.call_args[1]
        assert call_kwargs["clim"] == []

    def test_empty_png_buffers_before(self, mock_fetch):
        """マスク前画像のpng_buffersが空の場合、img_beforeはNone。"""
        ip_data = MagicMock()
        ip_mask = MagicMock()
        result_empty = MagicMock()
        result_empty.png_buffers = []
        result_show = MagicMock()
        result_show.png_buffers = [_make_png_bytes()]

        ip_data.show_images.return_value = result_empty
        ip_masked = MagicMock()
        ip_masked.show_images.return_value = result_show
        ip_data.mask_images.return_value = ip_masked

        mock_fetch.side_effect = [ip_data, ip_mask]
        img_before, img_after, status = app.apply_mask(**_default_args())
        assert img_before is None
        assert isinstance(img_after, Image.Image)
