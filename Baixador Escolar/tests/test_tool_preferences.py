"""Persistência das pastas escolhidas em diálogos."""

from pathlib import Path
import tempfile
import unittest
from unittest.mock import Mock, patch

from settings import (
    DialogFolderPreferences,
    default_settings,
    load_settings,
    normalize_settings,
    save_settings,
)


class FolderPreferenceTests(unittest.TestCase):
    def test_allowlist_rejects_network_relative_invalid_and_unknown(self):
        invalid = {
            "unknown": "C:/private",
            "pdf.input": r"\\server\share",
            "pdf.output": "relative",
            "media.input": 4,
            "media.output": "C:/bad\0folder",
            "documents.input": "https://example.com",
        }
        self.assertNotIn(
            "dialog_folders", normalize_settings({"dialog_folders": invalid})
        )
        self.assertNotIn("dialog_folders", default_settings())

    def test_load_does_not_probe_remembered_paths(self):
        with patch.object(Path, "is_dir", side_effect=AssertionError):
            result = normalize_settings(
                {"dialog_folders": {"pdf.input": "C:/Aula João"}}
            )
        self.assertEqual(result["dialog_folders"], {"pdf.input": "C:/Aula João"})

    def test_unicode_roundtrip_categories_and_input_output_independent(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            folders = [
                root / name
                for name in ("Entrada João 你好", "Saída PDF", "Saída mídia")
            ]
            for folder in folders:
                folder.mkdir()
            settings_path = root / "settings.json"
            prefs = DialogFolderPreferences(
                persist=lambda values: save_settings(
                    {"dialog_folders": values}, settings_path
                )
            )
            for key, folder in zip(
                ("pdf.input", "pdf.output", "media.output"), folders
            ):
                prefs.remember(key, folder)
            restored = DialogFolderPreferences(
                load_settings(settings_path)["dialog_folders"]
            )
            self.assertEqual(restored.available("pdf.input"), folders[0])
            self.assertEqual(restored.available("pdf.output"), folders[1])
            self.assertEqual(restored.available("media.output"), folders[2])
            self.assertIsNone(restored.available("documents.output"))

    def test_missing_or_inaccessible_folder_falls_back_without_creation(self):
        with tempfile.TemporaryDirectory() as directory:
            missing = Path(directory) / "removed"
            prefs = DialogFolderPreferences({"pdf.output": str(missing)})
            dialog = Mock(return_value="")
            prefs.choose(dialog, "pdf.output", initialfile="aula.pdf")
            self.assertNotIn("initialdir", dialog.call_args.kwargs)
            self.assertFalse(missing.exists())
            with patch.object(Path, "is_dir", side_effect=PermissionError):
                self.assertIsNone(prefs.available("pdf.output"))

    def test_dialog_cancel_keeps_preference_and_does_not_save(self):
        persist = Mock()
        prefs = DialogFolderPreferences(persist=persist)
        self.assertEqual(prefs.choose(Mock(return_value=""), "pdf.input"), "")
        self.assertEqual(prefs.choose(Mock(return_value=()), "pdf.input"), ())
        persist.assert_not_called()

    def test_multiselection_and_directory_choices_remember_only_directory(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            persist = Mock()
            prefs = DialogFolderPreferences(persist=persist)
            selected = (str(root / "a.pdf"), str(root / "b.pdf"))
            self.assertEqual(
                prefs.choose(Mock(return_value=selected), "pdf.input"), selected
            )
            prefs.choose(Mock(return_value=str(root)), "pdf.output", directory=True)
            self.assertEqual(
                persist.call_args.args[0],
                {"pdf.input": str(root), "pdf.output": str(root)},
            )
            self.assertEqual(list(root.iterdir()), [])
