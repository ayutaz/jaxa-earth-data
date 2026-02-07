"""build_app, DATASETS 定義の検証テスト"""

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


class TestBuildApp:
    def test_returns_blocks(self):
        result = app.build_app()
        assert isinstance(result, gr.Blocks)
