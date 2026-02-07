"""build_app, DATASETS 定義の検証テスト"""

import re
from unittest.mock import patch

import gradio as gr
import pytest

import app


class TestDatasets:
    def test_datasets_not_empty(self):
        assert len(app.DATASETS) > 0

    def test_dataset_names_match_datasets(self):
        assert app.DATASET_NAMES == list(app.DATASETS.keys())

    def test_each_dataset_has_required_keys(self):
        required_keys = {"collection", "band", "date_start", "date_end", "ppu", "bbox", "cmap", "clim"}
        for name, ds in app.DATASETS.items():
            missing = required_keys - set(ds.keys())
            assert not missing, f"Dataset '{name}' is missing keys: {missing}"

    def test_bbox_has_4_values(self):
        for name, ds in app.DATASETS.items():
            assert len(ds["bbox"]) == 4, f"Dataset '{name}' bbox should have 4 values"

    def test_clim_has_2_values(self):
        for name, ds in app.DATASETS.items():
            assert len(ds["clim"]) == 2, f"Dataset '{name}' clim should have 2 values"

    def test_bbox_values_are_numeric(self):
        for name, ds in app.DATASETS.items():
            for v in ds["bbox"]:
                assert isinstance(v, (int, float)), f"Dataset '{name}' bbox has non-numeric value: {v}"

    def test_clim_min_less_than_max(self):
        for name, ds in app.DATASETS.items():
            assert ds["clim"][0] <= ds["clim"][1], f"Dataset '{name}' clim[0] > clim[1]"

    def test_collection_not_empty(self):
        for name, ds in app.DATASETS.items():
            assert ds["collection"], f"Dataset '{name}' has empty collection"

    def test_band_not_empty(self):
        for name, ds in app.DATASETS.items():
            assert ds["band"], f"Dataset '{name}' has empty band"

    def test_ppu_positive_integer(self):
        for name, ds in app.DATASETS.items():
            assert isinstance(ds["ppu"], int), f"Dataset '{name}' ppu is not int: {type(ds['ppu'])}"
            assert ds["ppu"] > 0, f"Dataset '{name}' ppu must be positive: {ds['ppu']}"

    def test_cmap_is_valid(self):
        valid_cmaps = {"turbo", "ndvi", "spectral"}
        for name, ds in app.DATASETS.items():
            assert ds["cmap"] in valid_cmaps, f"Dataset '{name}' cmap '{ds['cmap']}' not in {valid_cmaps}"

    def test_date_format_or_empty(self):
        iso_pattern = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}$")
        for name, ds in app.DATASETS.items():
            for key in ("date_start", "date_end"):
                val = ds[key]
                assert val == "" or iso_pattern.match(val), \
                    f"Dataset '{name}' {key}='{val}' is not ISO8601 or empty"

    def test_bbox_lon_lat_order(self):
        for name, ds in app.DATASETS.items():
            min_lon, min_lat, max_lon, max_lat = ds["bbox"]
            assert min_lon <= max_lon, f"Dataset '{name}' bbox: min_lon > max_lon"
            assert min_lat <= max_lat, f"Dataset '{name}' bbox: min_lat > max_lat"


class TestBuildApp:
    def test_returns_blocks(self):
        result = app.build_app()
        assert isinstance(result, gr.Blocks)

    def test_fill_defaults_returns_correct_count(self):
        """_fill_defaults の戻り値が全データセットで9要素を返す。"""
        for name in app.DATASET_NAMES:
            result = app._fill_defaults(name)
            assert len(result) == 9, f"Dataset '{name}' _fill_defaults returned {len(result)} items"

    def test_fill_defaults_all_datasets_no_error(self):
        """全データセットで _fill_defaults がエラーなく動作する。"""
        for name in app.DATASET_NAMES:
            app._fill_defaults(name)  # should not raise
