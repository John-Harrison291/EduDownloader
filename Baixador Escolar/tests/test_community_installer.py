import tempfile
import unittest
from pathlib import Path

from build_community_installer import SOURCE, payload_identity, prerequisites
from documents_component import ENGINE_VERSION
from libreoffice_image import prune_ui_resources, read_removal_catalog
from windows_prerequisites import MINIMUM_VC_VERSION


class CommunityInstallerTests(unittest.TestCase):
    def test_user_scope_opt_in_and_offline_choices(self):
        script = (SOURCE / "community.iss").read_text("utf-8-sig")
        self.assertIn("PrivilegesRequired=lowest", script)
        self.assertNotIn("PrivilegesRequiredOverridesAllowed=", script)
        self.assertIn("not PreviousFolder(HKLM64", script)
        self.assertIn("UsePreviousSetupType=no", script)
        self.assertIn("UsePreviousTasks=no", script)
        self.assertLess(script.index('Name: "core"'), script.index('Name: "complete"'))
        for name in ("complete", "libreoffice", "componentupdates"):
            self.assertRegex(script, f'Name: "{name}"; .*Check: OnlineInstall')
        for format_name in ("TXT", "DOCX", "ODT", "RTF", "PPTX", "ODP", "XLSX", "ODS"):
            self.assertIn(
                format_name, script.split("SelectComponentsLabel2=")[1].splitlines()[0]
            )
        vc = script.split("function PrepareVC", 1)[1].split("FetchPackage", 1)[0]
        self.assertIn("OfflineInstall or WizardSilent", vc)
        self.assertIn("MsgBox(CustomMessage('VcConsent')", vc)
        self.assertIn("MB_DEFBUTTON2", vc)

    def test_repair_preserves_foreign_targets_and_updates_owned_shortcuts(self):
        script = (SOURCE / "community.iss").read_text("utf-8-sig")
        revision = script.split("function RecognizedRevision", 1)[1].split(
            "function DestinationError", 1
        )[0]
        self.assertIn("GetSHA256OfFile(Marker)", revision)
        self.assertIn("GetFileAttributesW(Marker) and $400", revision)
        self.assertIn("else if not RecognizedRevision(", script)
        prepare = script.split("function PrepareToInstall", 1)[1].split(
            "function NeedRestart", 1
        )[0]
        self.assertLess(prepare.index("DestinationError"), prepare.index("PrepareVC"))
        self.assertGreater(
            prepare.rindex("DestinationError"), prepare.index("PrepareOffice")
        )
        self.assertIn("Check: UpdateDesktopShortcut", script)
        self.assertIn("WizardIsTaskSelected('desktopicon') or OwnedShortcut(", script)
        self.assertNotIn("Tasks: desktopicon", script)

    def test_reuse_cannot_trigger_unannounced_office_download(self):
        script = (SOURCE / "community.iss").read_text("utf-8-sig")
        prepare = script.split("procedure PrepareOffice;", 1)[1].split(
            "FetchPackage", 1
        )[0]
        self.assertIn("if SpaceOfficeReused or OfflineInstall or", prepare)
        memo = script.split("function UpdateReadyMemo", 1)[1].split(
            "procedure CheckForComponentUpdates", 1
        )[0]
        self.assertIn("if SpaceOfficeReused then", memo)
        self.assertIn("CustomMessage('ReuseSpace')", memo)
        self.assertIn("CustomMessage('OfficeReady')", memo)

    def test_native_progress_and_non_destructive_uninstall_default(self):
        script = (SOURCE / "community.iss").read_text("utf-8-sig")
        self.assertNotIn("Gauge.Visible := False", script)
        self.assertNotIn("AfterInstall: OfficeCopyDone", script)
        self.assertIn("if UninstallSilent or IsAdminInstallMode then", script)
        remove = script.split("RemoveUserSettings :=", 1)[1].split("end;", 1)[0]
        self.assertIn("MB_DEFBUTTON2", remove)
        self.assertIn("= IDYES", remove)

    def test_upgrade_checks_targets_before_previous_folder_shortcut(self):
        script = (SOURCE / "community.iss").read_text("utf-8-sig")
        check = script.split("function DestinationError: String;", 1)[1].split(
            "if PreviousFolder", 1
        )[0]
        for path in ("{#VariantDir}", "{#OfficeDir}"):
            self.assertIn(
                "SafeLocalDirectory(AddBackslash(Directory) + '" + path + "')", check
            )
            self.assertIn(
                "PhysicalTarget(AddBackslash(Directory) + '" + path + "', 0)", check
            )
        self.assertIn("Entry.Attributes and $400", script)

    def test_installation_feedback_and_limits(self):
        script = (SOURCE / "community.iss").read_text("utf-8-sig")
        check = script.split("function PrepareToInstall", 1)[1].split(
            "Result := PrepareVC", 1
        )[0]
        self.assertLess(check.index("ShowActivity"), check.index("DestinationError"))
        self.assertIn("RemainingEntries := 50000", script)
        memo = script.split("function UpdateReadyMemo", 1)[1].split(
            "procedure CheckForComponentUpdates", 1
        )[0]
        self.assertIn("if not OfflineInstall", memo)
        self.assertIn("CustomMessage('OnlineReady')", memo)
        self.assertIn("CustomMessage('UpdateRetry')", script)

    def test_component_updates_require_explicit_consent(self):
        script = (SOURCE / "community.iss").read_text("utf-8-sig")
        self.assertRegex(
            script, 'Name: "componentupdates"; .*Flags: unchecked checkedonce'
        )
        check = script.split("procedure CheckForComponentUpdates;", 1)[1].split(
            "ExecAsOriginalUser", 1
        )[0]
        self.assertIn(
            "if OfflineInstall or not WizardIsTaskSelected('componentupdates') then",
            check,
        )

    def test_installer_rejects_divergent_auxiliary_and_receipt(self):
        from unittest.mock import patch
        import build_community_installer as installer

        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            with (
                patch.object(installer, "find_edition_issues", return_value=[]),
                patch.object(installer, "_json", return_value={"distribution": {}}),
                patch.object(installer, "inventory", return_value={}),
                patch.object(installer, "payload_identity", return_value=("a", 1)),
            ):
                with self.assertRaisesRegex(
                    ValueError, "external-binary-hash-mismatch"
                ):
                    (root / "deno.exe").write_bytes(b"divergente")
                    installer.verify_payload(root)
                with (
                    patch.object(
                        installer, "inspect_external_binaries", return_value=([], [])
                    ),
                    patch.object(installer, "inventory", return_value={"files": [1]}),
                ):
                    with self.assertRaisesRegex(ValueError, "composição"):
                        installer.verify_payload(root)

    def test_prerequisite_pins_use_existing_baselines_and_official_hosts(self):
        pins = prerequisites()
        self.assertEqual(pins["VCMinimum"], ".".join(map(str, MINIMUM_VC_VERSION)))
        self.assertEqual(pins["OfficeEngine"], ENGINE_VERSION)
        self.assertTrue(
            pins["VCURL"].startswith("https://download.visualstudio.microsoft.com/")
        )
        self.assertTrue(pins["OfficeURL"].startswith("https://tdf.c3sl.ufpr.br/"))
        for field in (
            "VCSHA",
            "OfficeSHA",
            "OfficeSOFFICECOM",
            "OfficeSOFFICEEXE",
            "OfficeSOFFICEBIN",
        ):
            self.assertRegex(pins[field], r"^[0-9A-F]{64}$")
        for field in ("VCSigner", "OfficeSigner"):
            self.assertRegex(pins[field], r"^[0-9A-F]{40}$")

    def test_reinstallation_identity_is_stable_and_changes_with_program_bytes(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            program = root / "EduDownloader.exe"
            program.write_bytes(b"previous")
            first, size = payload_identity(root)
            (root / "Logs").mkdir()
            (root / "Downloads").mkdir()
            self.assertEqual(payload_identity(root), (first, size))
            program.write_bytes(b"new")
            self.assertNotEqual(payload_identity(root)[0], first)

    def test_mutable_user_files_are_rejected_even_in_ignored_portable_folders(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            downloads = root / "Downloads"
            downloads.mkdir()
            (downloads / "particular.pdf").write_bytes(b"file must not be packaged")
            with self.assertRaisesRegex(ValueError, "arquivos do usuário"):
                payload_identity(root)

    def test_office_cleanup_covers_both_owned_short_and_long_paths(self):
        script = (SOURCE / "community.iss").read_text(encoding="utf-8")
        cleanup = script.split("procedure CleanOfficeScratch", 1)[1].split(
            "function CopyPreparedOffice", 1
        )[0]
        self.assertIn("SafeLocalDirectory(PathName)", cleanup)
        self.assertIn(r"DelTree('\\?\' + PathName", cleanup)
        for owner, folder in (
            ("OfficeProbeOwned", "lo-test"),
            ("OfficeImageOwned", "lo-image"),
        ):
            self.assertIn(f"{owner} := True;", script)
            self.assertIn(
                f"if {owner} then\n    "
                rf"CleanOfficeScratch(ExpandConstant('{{tmp}}\{folder}'));",
                cleanup,
            )

    def test_office_profile_restricts_pruning_to_reviewed_user_interface_translations(
        self,
    ):
        profile, catalog = read_removal_catalog(SOURCE)
        self.assertEqual(profile["engine_version"], ENGINE_VERSION)
        self.assertEqual(
            int(prerequisites()["OfficeInstallSize"]), profile["installed_bytes"]
        )
        self.assertGreater(
            int(prerequisites()["OfficeImageSize"]), profile["installed_bytes"]
        )
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            names = (
                "program/resource/de/LC_MESSAGES/ui.mo",
                "program/resource/pt_BR/LC_MESSAGES/ui.mo",
                "share/extensions/dict-de/hyphen.txt",
                "license.txt",
            )
            for name in names:
                (root / name).parent.mkdir(parents=True, exist_ok=True)
                (root / name).write_bytes(b"content")
            prune_ui_resources(root, ((names[0], 7),))
            self.assertFalse((root / names[0]).exists())
            for name in names[1:]:
                with self.assertRaises(ValueError):
                    prune_ui_resources(root, ((name, 7),))
                self.assertEqual((root / name).read_bytes(), b"content")
        self.assertFalse(
            any("/pt_BR/" in path or "/common/" in path for path, _ in catalog)
        )
