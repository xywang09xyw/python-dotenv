from pathlib import Path
from uuid import uuid4

import pytest

from dotenv import find_dotenv


def test_find_dotenv_from_start_dir(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / ".env").touch()

    project = tmp_path / "project"
    start_dir = project / "src"
    start_dir.mkdir(parents=True)
    expected = project / ".env"
    expected.touch()

    found = find_dotenv(dir=str(start_dir))

    assert found == str(expected)
    assert Path.cwd() == tmp_path


@pytest.mark.parametrize("path_type", [str, Path], ids=["str", "Path"])
@pytest.mark.parametrize("absolute", [False, True], ids=["relative", "absolute"])
def test_explicit_dir_wins_and_finds_nearest(
    tmp_path, monkeypatch, path_type, absolute
):
    monkeypatch.chdir(tmp_path)
    relative = Path("project") / "service"
    start = tmp_path / relative
    start.mkdir(parents=True)
    filename = ".env.dev"
    (tmp_path / filename).touch()
    (start.parent / filename).touch()
    expected = start / filename
    expected.touch()

    directory = path_type(start if absolute else relative)
    assert find_dotenv(filename, usecwd=True, dir=directory) == str(expected)
    assert Path.cwd() == tmp_path


def test_explicit_dir_expands_home(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("USERPROFILE", str(tmp_path))
    start = tmp_path / "service"
    start.mkdir()
    expected = start / ".env"
    expected.touch()

    assert find_dotenv(dir="~/service") == str(expected)


def test_no_matching_file_from_explicit_dir(tmp_path):
    filename = f".env-{uuid4().hex}"

    assert find_dotenv(filename, dir=tmp_path) == ""
    with pytest.raises(OSError, match="File not found"):
        find_dotenv(filename, raise_error_if_not_found=True, dir=tmp_path)


def test_missing_start_dir(tmp_path):
    with pytest.raises(FileNotFoundError):
        find_dotenv(dir=tmp_path / "missing")


def test_regular_file_as_start_dir(tmp_path):
    (tmp_path / ".env").touch()
    regular_file = tmp_path / "settings.toml"
    regular_file.touch()

    with pytest.raises(NotADirectoryError) as error:
        find_dotenv(dir=regular_file)
    assert error.value.filename == str(regular_file)


def test_none_preserves_positional_usecwd(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    expected = tmp_path / ".env"
    expected.touch()

    assert find_dotenv(".env", False, True) == str(expected)
    assert find_dotenv(".env", False, True, dir=None) == str(expected)
