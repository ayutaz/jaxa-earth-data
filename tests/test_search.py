"""search_collections のテスト"""

from unittest.mock import MagicMock, patch

import pandas as pd
import pytest

import app


@patch("app.je")
class TestSearchCollections:
    def test_keyword_search(self, mock_je):
        mock_icl = MagicMock()
        mock_je.ImageCollectionList.return_value = mock_icl
        mock_icl.filter_name.return_value = (["col1", "col2"], [["band1"], ["band2", "band3"]])

        df, status = app.search_collections("GSMaP")
        mock_icl.filter_name.assert_called_once_with(keywords=["GSMaP"])
        assert len(df) == 2

    def test_comma_separated_keywords(self, mock_je):
        mock_icl = MagicMock()
        mock_je.ImageCollectionList.return_value = mock_icl
        mock_icl.filter_name.return_value = (["col1"], [["b1"]])

        app.search_collections("GSMaP, NDVI")
        mock_icl.filter_name.assert_called_once_with(keywords=["GSMaP", "NDVI"])

    def test_empty_keyword(self, mock_je):
        mock_icl = MagicMock()
        mock_je.ImageCollectionList.return_value = mock_icl
        mock_icl.filter_name.return_value = ([], [])

        app.search_collections("")
        mock_icl.filter_name.assert_called_once_with(keywords=[])

    def test_returns_dataframe(self, mock_je):
        mock_icl = MagicMock()
        mock_je.ImageCollectionList.return_value = mock_icl
        mock_icl.filter_name.return_value = (["col1"], [["b1", "b2"]])

        df, status = app.search_collections("test")
        assert isinstance(df, pd.DataFrame)
        assert "Collection ID" in df.columns
        assert "バンド" in df.columns

    def test_status_message(self, mock_je):
        mock_icl = MagicMock()
        mock_je.ImageCollectionList.return_value = mock_icl
        mock_icl.filter_name.return_value = (["col1", "col2", "col3"], [["b1"], ["b2"], ["b3"]])

        df, status = app.search_collections("test")
        assert "3 件" in status

    def test_exception_handling(self, mock_je):
        mock_je.ImageCollectionList.side_effect = RuntimeError("API error")

        df, status = app.search_collections("test")
        assert isinstance(df, pd.DataFrame)
        assert len(df) == 0
        assert "エラー" in status
