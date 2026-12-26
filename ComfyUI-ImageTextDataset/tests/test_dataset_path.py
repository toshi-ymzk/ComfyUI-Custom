from importlib import import_module
from pathlib import Path
from unittest.mock import patch

import pytest

extension = import_module("custom_nodes.ComfyUI-ImageTextDataset")
node = extension.LoadImageTextDatasetPath


@pytest.fixture
def dataset(tmp_path, monkeypatch):
    root = tmp_path / "Assets"
    root.mkdir()
    config = tmp_path / "roots.txt"
    config.write_text(f"{root}\n")
    monkeypatch.setattr(extension, "ROOTS_FILE", config)
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("USERPROFILE", str(tmp_path))
    for name in ("b.JPG", "a.png", "unpaired.webp"):
        (root / name).touch()
    (root / "b.txt").write_text("second")
    (root / "a.txt").write_text("\ufeffレイナ\n", encoding="utf-8")
    return root


def test_pairs_and_home_path(dataset):
    with patch.object(extension, "load_and_process_images", side_effect=lambda files, directory: files):
        images, captions = node.execute("~/Assets").result
    assert [Path(image).name for image in images] == ["a.png", "b.JPG"]
    assert captions == ["レイナ", "second"]


def test_changed_caption_or_image_invalidates_cache(dataset):
    before = node.fingerprint_inputs(str(dataset))
    (dataset / "b.txt").write_text("edited caption")
    edited = node.fingerprint_inputs(str(dataset))
    (dataset / "a.png").write_bytes(b"changed")
    assert before != edited != node.fingerprint_inputs(str(dataset))


def test_config_reread_and_path_containment(dataset):
    with pytest.raises(ValueError):
        node.execute(str(dataset / ".."))
    (dataset / "escape").symlink_to(dataset.parent, target_is_directory=True)
    with pytest.raises(ValueError):
        node.execute(str(dataset / "escape"))
    assert node.fingerprint_inputs(str(dataset))
    extension.ROOTS_FILE.write_text("")
    with pytest.raises(ValueError):
        node.execute(str(dataset))


@pytest.mark.parametrize("name", ["a.txt", "a.png"])
def test_external_file_symlinks_are_rejected(dataset, name):
    file = dataset / name
    file.unlink()
    file.symlink_to(extension.ROOTS_FILE)
    with pytest.raises(ValueError, match="symbolic links"):
        node.execute(str(dataset))


@pytest.mark.parametrize("directory", ["", "Assets", "https://example.org/dataset"])
def test_no_relative_paths_or_urls(dataset, directory):
    with pytest.raises(ValueError):
        node.execute(directory)
