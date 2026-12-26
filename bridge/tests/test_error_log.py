import logging

import pytest

from fltune import error_log


@pytest.fixture
def log(tmp_path):
    error_log.start(tmp_path)
    yield tmp_path
    logger = logging.getLogger("fltune")
    for handler in list(logger.handlers):
        logger.removeHandler(handler)
        handler.close()


def test_the_report_has_versions_facts_and_errors(log):
    try:
        raise KeyError("slot")
    except KeyError as exc:
        error_log.failed("add_effect", {"track": 3, "plugin": "EQ", "slot": None}, exc, expected=False)
    text = error_log.report(log, [("FL Studio", "FL Studio 21 is answering")])
    assert text.startswith("FL Tune Support: ") and "FL Studio: FL Studio 21 is answering" in text
    assert "ERROR add_effect(track=3, plugin=EQ): KeyError: 'slot'" in text
    assert "Traceback" in text and "test_error_log.py" in text


def test_a_refusal_is_one_line(log):
    error_log.failed("set_track", {"track": 900}, ValueError("There is no track 900"), expected=True)
    last = error_log.path(log).read_text(encoding="utf-8").splitlines()[-1]
    assert last.endswith("WARNING set_track(track=900): ValueError: There is no track 900")


def test_names_and_long_values_stay_out(log, monkeypatch):
    monkeypatch.setenv("USERNAME", "Alice")
    monkeypatch.setenv("COMPUTERNAME", "ALICE-PC")
    error_log.failed("write_notes", {"notes": [1, 2, 3], "text": "x" * 500},
                     OSError(r"C:\Users\Alice\Music\a.flp and 'C:\\Users\\Bob Lee\\b' on alice-pc"), expected=True)
    text = error_log.report(log)
    assert "alice" not in text.lower() and "Bob" not in text and r"C:\Users\<user>\Music\a.flp" in text
    assert "notes=[3 items]" in text and "x" * 61 not in text


def test_no_folder_means_no_log_and_no_error(tmp_path):
    before = list(logging.getLogger("fltune").handlers)
    error_log.start(tmp_path / "missing")
    assert logging.getLogger("fltune").handlers == before
    assert "the log is empty" in error_log.report(tmp_path / "missing")
