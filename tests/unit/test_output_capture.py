"""Rendered-log evidence checks; all mocked files stay in pytest temp folders."""
import os
from pathlib import Path
from unittest.mock import Mock
from urllib.parse import unquote

import pytest

from edenrobe_qa.output_capture import CAPTURE_LABEL, _document, _lines, capture_output_png


def fake_driver(*, fits=True, saves=True, content_height=300, frame_height=100):
    driver = Mock()
    def execute(script):
        if "readyState" in script:
            return "complete"
        if "contentHeight:" in script:
            return {"contentHeight": content_height, "frameHeight": frame_height}
        return fits
    driver.execute_script.side_effect = execute
    def save(path):
        if saves:
            Path(path).write_bytes(b"\x89PNG\r\n\x1a\nunit-test placeholder")
        return saves
    driver.save_screenshot.side_effect = save
    return driver


def test_log_markup_and_metadata_cannot_load_remote_assets_or_execute_scripts():
    document = _document(["<script>steal()</script>", '<img src="https://untrusted.invalid/pixel">'],
                         title="<b>case</b>", outcome="<PASS>", page=1)
    assert "<script>steal()" not in document
    assert "<img src=" not in document
    assert "&lt;script&gt;steal()&lt;/script&gt;" in document
    assert "&lt;b&gt;case&lt;/b&gt;" in document and "&lt;PASS&gt;" in document
    assert "default-src 'none'" in document and "script-src 'none'" in document
    assert CAPTURE_LABEL in document


def test_wrapping_keeps_blank_lines_and_all_long_line_characters():
    original = "a" * 300
    result = _lines(original + "\n\nlast")
    assert "".join(result[:-2]) == original
    assert result[-2:] == ["", "last"]
    assert max(map(len, result)) <= 110


def test_all_lines_are_paginated_and_injected_driver_is_left_open(tmp_path):
    driver = fake_driver()
    log = "\n".join(f"source-line-{index:03d}" for index in range(100))
    paths = capture_output_png(log, tmp_path / "pytest_output.png", title="TC04-I", outcome="PASS", driver=driver)
    assert [path.name for path in paths] == ["pytest_output.png", "pytest_output_02.png", "pytest_output_03.png"]
    documents = [unquote(call.args[0].split(",", 1)[1]) for call in driver.get.call_args_list]
    for index in range(100):
        assert sum(f"source-line-{index:03d}" in document for document in documents) == 1
    assert all(call.args[0].startswith("data:text/html;charset=utf-8,") for call in driver.get.call_args_list)
    driver.quit.assert_not_called()


def test_real_layout_overflow_is_split_instead_of_cropped(tmp_path):
    driver = fake_driver()
    fit_checks = iter([False, True, True])
    def execute(script):
        if "readyState" in script:
            return "complete"
        if "contentHeight:" in script:
            return {"contentHeight": 1500, "frameHeight": 100}
        return next(fit_checks)
    driver.execute_script.side_effect = execute
    paths = capture_output_png("line one\nline two", tmp_path / "pytest.png", title="TC", outcome="BLOCKED", driver=driver)
    assert len(paths) == 2
    assert driver.get.call_count == 3


def test_short_output_resizes_browser_to_content_instead_of_blank_full_height(tmp_path):
    driver = fake_driver(content_height=300, frame_height=100)
    capture_output_png("short actual output", tmp_path / "short.png", title="TC", outcome="PASS", driver=driver)
    assert driver.set_window_size.call_args.args == (1280, 402)


@pytest.mark.parametrize("content_height,expected_height", [(20, 320), (4000, 1400)])
def test_capture_window_height_stays_within_bounds(tmp_path, content_height, expected_height):
    driver = fake_driver(content_height=content_height, frame_height=100)
    capture_output_png("output", tmp_path / "bounded.png", title="TC", outcome="PASS", driver=driver)
    assert driver.set_window_size.call_args.args == (1280, expected_height)


def test_existing_evidence_is_never_overwritten(tmp_path):
    path = tmp_path / "existing.png"
    path.write_bytes(b"original evidence")
    driver = fake_driver()
    with pytest.raises(FileExistsError):
        capture_output_png("new output", path, title="TC", outcome="PASS", driver=driver)
    assert path.read_bytes() == b"original evidence"
    driver.get.assert_not_called()


def test_owned_driver_is_closed_even_when_screenshot_fails(tmp_path, monkeypatch):
    driver = fake_driver(saves=False)
    monkeypatch.setattr("edenrobe_qa.output_capture._new_driver", lambda: driver)
    with pytest.raises(RuntimeError, match="did not save"):
        capture_output_png("real captured output", tmp_path / "pytest.png", title="TC", outcome="BLOCKED")
    driver.quit.assert_called_once()


@pytest.mark.skipif(os.environ.get("SQE_LOCAL_BROWSER_TESTS") != "1", reason="Opt-in local rendered-log Chrome check; data URLs only")
def test_actual_chrome_saves_local_output_png(tmp_path):
    paths = capture_output_png("Local renderer regression only\nNo website trial was executed.",
                               tmp_path / "local_output.png", title="LOCAL RENDERER CHECK", outcome="LOCAL_CHECK")
    assert len(paths) == 1
    assert paths[0].read_bytes().startswith(b"\x89PNG\r\n\x1a\n")
    # PNG IHDR gives the actual viewport image dimensions, without re-encoding or
    # cropping the screenshot after capture.
    import struct
    width, height = struct.unpack(">II", paths[0].read_bytes()[16:24])
    assert 1000 <= width <= 1280 and 150 <= height < 600
