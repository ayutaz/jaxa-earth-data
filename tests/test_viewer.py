"""view_images のテスト"""

from unittest.mock import MagicMock, patch

import pytest
from PIL import Image

import app
from conftest import _make_png_bytes


@patch("app._fetch_data")
class TestViewImages:
    def _default_args(self, **overrides):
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
        }
        args.update(overrides)
        return args

    def test_normal(self, mock_fetch):
        ip = MagicMock()
        result_show = MagicMock()
        result_show.png_buffers = [_make_png_bytes()]
        ip.show_images.return_value = result_show
        mock_fetch.return_value = ip

        args = self._default_args()
        images, status = app.view_images(**args)
        assert len(images) == 1
        assert isinstance(images[0], Image.Image)

    def test_with_clim(self, mock_fetch):
        ip = MagicMock()
        result_show = MagicMock()
        result_show.png_buffers = [_make_png_bytes()]
        ip.show_images.return_value = result_show
        mock_fetch.return_value = ip

        args = self._default_args(clim_min="10", clim_max="50")
        app.view_images(**args)
        ip.show_images.assert_called_once()
        call_kwargs = ip.show_images.call_args[1]
        assert call_kwargs["clim"] == [10.0, 50.0]

    def test_without_clim(self, mock_fetch):
        ip = MagicMock()
        result_show = MagicMock()
        result_show.png_buffers = [_make_png_bytes()]
        ip.show_images.return_value = result_show
        mock_fetch.return_value = ip

        args = self._default_args(clim_min="", clim_max="")
        app.view_images(**args)
        call_kwargs = ip.show_images.call_args[1]
        assert call_kwargs["clim"] == []

    def test_cmap_specified(self, mock_fetch):
        ip = MagicMock()
        result_show = MagicMock()
        result_show.png_buffers = [_make_png_bytes()]
        ip.show_images.return_value = result_show
        mock_fetch.return_value = ip

        args = self._default_args(cmap="ndvi")
        app.view_images(**args)
        call_kwargs = ip.show_images.call_args[1]
        assert call_kwargs["cmap"] == "ndvi"

    def test_cmap_empty_defaults_to_turbo(self, mock_fetch):
        ip = MagicMock()
        result_show = MagicMock()
        result_show.png_buffers = [_make_png_bytes()]
        ip.show_images.return_value = result_show
        mock_fetch.return_value = ip

        args = self._default_args(cmap="")
        app.view_images(**args)
        call_kwargs = ip.show_images.call_args[1]
        assert call_kwargs["cmap"] == "turbo"

    def test_multiple_images(self, mock_fetch):
        ip = MagicMock()
        result_show = MagicMock()
        result_show.png_buffers = [_make_png_bytes(), _make_png_bytes(), _make_png_bytes()]
        ip.show_images.return_value = result_show
        mock_fetch.return_value = ip

        args = self._default_args()
        images, status = app.view_images(**args)
        assert len(images) == 3
        assert "3 枚" in status

    def test_exception_handling(self, mock_fetch):
        mock_fetch.side_effect = RuntimeError("fetch failed")

        args = self._default_args()
        images, status = app.view_images(**args)
        assert images == []
        assert "エラー" in status

    def test_status_format(self, mock_fetch):
        ip = MagicMock()
        result_show = MagicMock()
        result_show.png_buffers = [_make_png_bytes()]
        ip.show_images.return_value = result_show
        mock_fetch.return_value = ip

        args = self._default_args(collection="MY_COL", band="MY_BAND")
        _, status = app.view_images(**args)
        assert "MY_COL" in status
        assert "MY_BAND" in status

    def test_clim_min_only_yields_empty_clim(self, mock_fetch):
        """clim_min のみ指定の場合、clim=[] になる。"""
        ip = MagicMock()
        result_show = MagicMock()
        result_show.png_buffers = [_make_png_bytes()]
        ip.show_images.return_value = result_show
        mock_fetch.return_value = ip

        args = self._default_args(clim_min="10", clim_max="")
        app.view_images(**args)
        call_kwargs = ip.show_images.call_args[1]
        assert call_kwargs["clim"] == []

    def test_clim_max_only_yields_empty_clim(self, mock_fetch):
        """clim_max のみ指定の場合、clim=[] になる。"""
        ip = MagicMock()
        result_show = MagicMock()
        result_show.png_buffers = [_make_png_bytes()]
        ip.show_images.return_value = result_show
        mock_fetch.return_value = ip

        args = self._default_args(clim_min="", clim_max="50")
        app.view_images(**args)
        call_kwargs = ip.show_images.call_args[1]
        assert call_kwargs["clim"] == []

    def test_empty_png_buffers(self, mock_fetch):
        """png_buffers が空の場合、画像リストも空。"""
        ip = MagicMock()
        result_show = MagicMock()
        result_show.png_buffers = []
        ip.show_images.return_value = result_show
        mock_fetch.return_value = ip

        args = self._default_args()
        images, status = app.view_images(**args)
        assert images == []
        assert "0 枚" in status
