"""_fetch_data, _png_bytes_to_pil, _fill_defaults のテスト"""

import io
from unittest.mock import MagicMock, patch

import numpy as np
import pytest
from PIL import Image

import app
from conftest import _make_png_bytes


# ---------------------------------------------------------------------------
# _fetch_data
# ---------------------------------------------------------------------------
class TestFetchData:
    @patch("app.je")
    def test_normal_bbox(self, mock_je):
        mock_ic = MagicMock()
        mock_je.ImageCollection.return_value = mock_ic
        mock_ip = MagicMock()
        mock_je.ImageProcess.return_value = mock_ip

        result = app._fetch_data(
            "col1", "band1", "2021-07-01T00:00:00", "2021-07-02T00:00:00", 4, "130,30,145,45"
        )

        mock_ic.filter_date.assert_called_once_with(dlim=["2021-07-01T00:00:00", "2021-07-02T00:00:00"])
        mock_ic.filter_resolution.assert_called_once_with(ppu=4)
        mock_ic.filter_bounds.assert_called_once_with(bbox=[130.0, 30.0, 145.0, 45.0])
        mock_ic.select.assert_called_once_with(band="band1")
        mock_ic.get_images.assert_called_once()
        assert result is mock_ip

    @patch("app.je")
    def test_with_dates(self, mock_je):
        mock_ic = MagicMock()
        mock_je.ImageCollection.return_value = mock_ic
        mock_je.ImageProcess.return_value = MagicMock()

        app._fetch_data("col1", "band1", "2021-01-01T00:00:00", "2021-12-31T00:00:00", 4, "130,30,145,45")
        mock_ic.filter_date.assert_called_once_with(dlim=["2021-01-01T00:00:00", "2021-12-31T00:00:00"])

    @patch("app.je")
    def test_without_dates(self, mock_je):
        mock_ic = MagicMock()
        mock_je.ImageCollection.return_value = mock_ic
        mock_je.ImageProcess.return_value = MagicMock()

        app._fetch_data("col1", "band1", "", "", 4, "130,30,145,45")
        mock_ic.filter_date.assert_called_once_with()

    def test_bbox_too_few_values(self):
        with pytest.raises(ValueError, match="4つの値"):
            app._fetch_data("col1", "band1", "", "", 4, "130,30,145")

    def test_bbox_too_many_values(self):
        with pytest.raises(ValueError, match="4つの値"):
            app._fetch_data("col1", "band1", "", "", 4, "130,30,145,45,50")

    def test_bbox_non_numeric(self):
        with pytest.raises(ValueError):
            app._fetch_data("col1", "band1", "", "", 4, "abc,30,145,45")

    def test_bbox_empty_string(self):
        with pytest.raises(ValueError):
            app._fetch_data("col1", "band1", "", "", 4, "")

    def test_bbox_spaces_only(self):
        with pytest.raises(ValueError):
            app._fetch_data("col1", "band1", "", "", 4, "   ")

    @patch("app.je")
    def test_bbox_with_extra_spaces(self, mock_je):
        mock_ic = MagicMock()
        mock_je.ImageCollection.return_value = mock_ic
        mock_je.ImageProcess.return_value = MagicMock()

        app._fetch_data("col1", "band1", "", "", 4, " 130 , 30 , 145 , 45 ")
        mock_ic.filter_bounds.assert_called_once_with(bbox=[130.0, 30.0, 145.0, 45.0])

    @patch("app.je")
    def test_ppu_float_truncated_to_int(self, mock_je):
        mock_ic = MagicMock()
        mock_je.ImageCollection.return_value = mock_ic
        mock_je.ImageProcess.return_value = MagicMock()

        app._fetch_data("col1", "band1", "", "", 4.7, "130,30,145,45")
        mock_ic.filter_resolution.assert_called_once_with(ppu=4)


# ---------------------------------------------------------------------------
# _png_bytes_to_pil
# ---------------------------------------------------------------------------
class TestPngBytesToPil:
    def test_normal_conversion(self):
        png = _make_png_bytes(8, 8)
        img = app._png_bytes_to_pil(png)
        assert isinstance(img, Image.Image)

    def test_size(self):
        png = _make_png_bytes(16, 12)
        img = app._png_bytes_to_pil(png)
        assert img.size == (16, 12)

    def test_none_input_raises(self):
        with pytest.raises(Exception):
            app._png_bytes_to_pil(None)

    def test_empty_bytes_raises(self):
        with pytest.raises(Exception):
            app._png_bytes_to_pil(b"")

    def test_corrupted_bytes_raises(self):
        with pytest.raises(Exception):
            app._png_bytes_to_pil(b"not a png at all")


# ---------------------------------------------------------------------------
# _fill_defaults
# ---------------------------------------------------------------------------
class TestFillDefaults:
    def test_normal_return(self):
        name = list(app.DATASETS.keys())[0]
        result = app._fill_defaults(name)
        assert len(result) == 9
        # collection, band, date_start, date_end, ppu, bbox_str, cmap, clim_min, clim_max
        ds = app.DATASETS[name]
        assert result[0] == ds["collection"]
        assert result[1] == ds["band"]

    def test_bbox_format(self):
        name = list(app.DATASETS.keys())[0]
        result = app._fill_defaults(name)
        bbox_str = result[5]
        parts = [x.strip() for x in bbox_str.split(",")]
        assert len(parts) == 4
        for p in parts:
            float(p)  # should not raise

    def test_unknown_dataset_raises(self):
        with pytest.raises(KeyError):
            app._fill_defaults("存在しないデータセット")
