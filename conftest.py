"""共通テストフィクスチャ"""

import io
import struct
import zlib
from unittest.mock import MagicMock

import numpy as np
import pytest


def _make_png_bytes(width=4, height=4):
    """最小限の有効な PNG バイト列を生成する。"""

    def _chunk(chunk_type, data):
        c = chunk_type + data
        crc = struct.pack(">I", zlib.crc32(c) & 0xFFFFFFFF)
        return struct.pack(">I", len(data)) + c + crc

    header = b"\x89PNG\r\n\x1a\n"
    ihdr_data = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    ihdr = _chunk(b"IHDR", ihdr_data)

    raw_rows = b""
    for _ in range(height):
        raw_rows += b"\x00" + b"\xff\x00\x00" * width  # filter=None, red pixels
    compressed = zlib.compress(raw_rows)
    idat = _chunk(b"IDAT", compressed)
    iend = _chunk(b"IEND", b"")
    return header + ihdr + idat + iend


@pytest.fixture
def png_bytes():
    """有効な PNG バイト列。"""
    return _make_png_bytes()


@pytest.fixture
def mock_image_process():
    """正常系の MockImageProcess を返す。

    date_id 3件、timeseries shape (3, 1)
    """
    ip = MagicMock()

    # show_images
    result_show = MagicMock()
    result_show.png_buffers = [_make_png_bytes()]
    ip.show_images.return_value = result_show

    # calc_temporal_stats
    ip_stats = MagicMock()
    ip_stats.show_images.return_value = result_show
    ip.calc_temporal_stats.return_value = ip_stats

    # calc_spatial_stats
    ip_spatial = MagicMock()
    ip_spatial.timeseries = {"mean": np.array([[1.0], [2.0], [3.0]])}
    ip_spatial.date_id = ["2021-07-01", "2021-07-02", "2021-07-03"]

    result_sp = MagicMock()
    result_sp.png_buffers_stats = [_make_png_bytes()]
    ip_spatial.show_spatial_stats.return_value = result_sp
    ip_spatial.calc_spatial_stats = MagicMock(return_value=ip_spatial)

    ip.calc_spatial_stats.return_value = ip_spatial

    # diff_images
    ip_diff = MagicMock()
    ip_diff.show_images.return_value = result_show
    ip_stats.diff_images.return_value = ip_diff

    # mask_images
    ip_masked = MagicMock()
    ip_masked.show_images.return_value = result_show
    ip.mask_images.return_value = ip_masked

    return ip


@pytest.fixture
def mock_image_process_mismatched_dates():
    """date_id 5件、timeseries shape (3, 1) — バグ再現用。"""
    ip = MagicMock()

    result_show = MagicMock()
    result_show.png_buffers = [_make_png_bytes()]
    ip.show_images.return_value = result_show

    ip_stats = MagicMock()
    ip_stats.show_images.return_value = result_show
    ip.calc_temporal_stats.return_value = ip_stats

    ip_spatial = MagicMock()
    ip_spatial.timeseries = {"mean": np.array([[1.0], [2.0], [3.0]])}
    ip_spatial.date_id = [
        "2021-07-01",
        "2021-07-02",
        "2021-07-03",
        "2021-07-04",
        "2021-07-05",
    ]

    result_sp = MagicMock()
    result_sp.png_buffers_stats = [_make_png_bytes()]
    ip_spatial.show_spatial_stats.return_value = result_sp

    ip.calc_spatial_stats.return_value = ip_spatial

    return ip


@pytest.fixture
def mock_image_process_short_dates():
    """date_id 2件、timeseries shape (3, 1) — date_id < timeseries の逆方向不一致用。"""
    ip = MagicMock()

    result_show = MagicMock()
    result_show.png_buffers = [_make_png_bytes()]
    ip.show_images.return_value = result_show

    ip_stats = MagicMock()
    ip_stats.show_images.return_value = result_show
    ip.calc_temporal_stats.return_value = ip_stats

    ip_spatial = MagicMock()
    ip_spatial.timeseries = {"mean": np.array([[1.0], [2.0], [3.0]])}
    ip_spatial.date_id = ["2021-07-01", "2021-07-02"]

    result_sp = MagicMock()
    result_sp.png_buffers_stats = [_make_png_bytes()]
    ip_spatial.show_spatial_stats.return_value = result_sp

    ip.calc_spatial_stats.return_value = ip_spatial

    return ip


@pytest.fixture
def mock_image_process_show_spatial_raises():
    """show_spatial_stats が ValueError を発生させる — フォールバック検証用。"""
    ip = MagicMock()

    result_show = MagicMock()
    result_show.png_buffers = [_make_png_bytes()]
    ip.show_images.return_value = result_show

    ip_stats = MagicMock()
    ip_stats.show_images.return_value = result_show
    ip.calc_temporal_stats.return_value = ip_stats

    ip_spatial = MagicMock()
    ip_spatial.timeseries = {
        "mean": np.array([[1.0], [2.0], [3.0]]),
        "std": np.array([[0.1], [0.2], [0.3]]),
    }
    ip_spatial.date_id = ["2021-07-01", "2021-07-02", "2021-07-03"]
    ip_spatial.collection = "test_collection"
    ip_spatial.show_spatial_stats.side_effect = ValueError("shape mismatch")

    ip.calc_spatial_stats.return_value = ip_spatial

    return ip
