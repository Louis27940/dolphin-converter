"""Tests unitaires pour ConversionDispatcher et cli_main."""

from pathlib import Path
import tempfile
import threading
import time
import unittest
from unittest.mock import MagicMock, patch

try:
    from tests.helpers import load_module
except ImportError:
    from helpers import load_module

DOLPHIN_CONVERT = load_module()


class TestCliAndDispatcher(unittest.TestCase):
    def setUp(self) -> None:
        self.mod = DOLPHIN_CONVERT

    def test_dispatcher_finds_adapter(self) -> None:
        dispatcher = self.mod.ConversionDispatcher()
        adapter_img = dispatcher.get_adapter(Path("photo.jpg"), "png")
        self.assertIsInstance(adapter_img, self.mod.ImageAdapter)

        adapter_media = dispatcher.get_adapter(Path("video.mp4"), "mp3")
        self.assertIsInstance(adapter_media, self.mod.MediaAdapter)

        adapter_doc = dispatcher.get_adapter(Path("doc.docx"), "pdf")
        self.assertIsInstance(adapter_doc, self.mod.DocumentAdapter)

    def test_dispatcher_unsupported_format(self) -> None:
        dispatcher = self.mod.ConversionDispatcher()
        with self.assertRaises(self.mod.ConversionError):
            dispatcher.get_adapter(Path("audio.mp3"), "docx")

    def test_dispatcher_convert_single_source_not_found(self) -> None:
        dispatcher = self.mod.ConversionDispatcher()
        with self.assertRaises(self.mod.ConversionError) as ctx:
            dispatcher.convert_single(Path("/nonexistent/file.jpg"), "png")
        self.assertIn("Le fichier source n'existe pas", str(ctx.exception))

    def test_dispatcher_convert_single_rejects_directory(self) -> None:
        dispatcher = self.mod.ConversionDispatcher()
        with tempfile.TemporaryDirectory() as tmpdir:
            dir_as_image = Path(tmpdir) / "folder.jpg"
            dir_as_image.mkdir()
            with self.assertRaises(self.mod.ConversionError) as ctx:
                dispatcher.convert_single(dir_as_image, "png")
            self.assertIn("n'est pas un fichier", str(ctx.exception))

    def test_dispatcher_convert_single_success(self) -> None:
        dispatcher = self.mod.ConversionDispatcher()
        with tempfile.TemporaryDirectory() as tmpdir:
            src = Path(tmpdir) / "test.jpg"
            src.touch()
            out_dir = Path(tmpdir) / "output"
            out_dir.mkdir()
            opts = self.mod.ConversionOptions(output_dir=out_dir, quality="80")
            expected = out_dir.resolve() / "test.png"

            with patch.object(
                self.mod.ImageAdapter,
                "convert",
                return_value=expected,
            ) as mock_convert:
                out = dispatcher.convert_single(src, "png", options=opts)
                self.assertEqual(out, expected)
                mock_convert.assert_called_once_with(src.resolve(), expected, quality="80")

    def test_dispatcher_convert_single_releases_reservation_on_failure(self) -> None:
        dispatcher = self.mod.ConversionDispatcher()
        with tempfile.TemporaryDirectory() as tmpdir:
            src = Path(tmpdir) / "test.jpg"
            src.touch()

            with patch.object(
                self.mod.ImageAdapter,
                "convert",
                side_effect=self.mod.ConversionError("fail"),
            ):
                with self.assertRaises(self.mod.ConversionError):
                    dispatcher.convert_single(src, "png")

            self.assertEqual(len(dispatcher.reserved_paths), 0)

    def test_dispatcher_run_batch_empty(self) -> None:
        dispatcher = self.mod.ConversionDispatcher()
        with patch.object(self.mod.Notifier, "send_start") as mock_start:
            ret = dispatcher.run_batch([], "png")
            self.assertEqual(ret, 0)
            mock_start.assert_not_called()

    @patch.object(DOLPHIN_CONVERT.Notifier, "send_error")
    @patch.object(DOLPHIN_CONVERT.Notifier, "send_success")
    @patch.object(DOLPHIN_CONVERT.Notifier, "send_start")
    def test_dispatcher_run_batch_all_failures(
        self,
        mock_start,
        mock_success,
        mock_error,
    ) -> None:
        dispatcher = self.mod.ConversionDispatcher()
        with tempfile.TemporaryDirectory() as tmpdir:
            f1 = Path(tmpdir) / "f1.jpg"
            f1.touch()

            with (
                patch.object(
                    self.mod.ImageAdapter,
                    "convert",
                    side_effect=self.mod.ConversionError("Boom"),
                ),
                self.assertLogs(self.mod.logger, level="ERROR") as log_ctx,
            ):
                ret = dispatcher.run_batch([f1], "png")
                self.assertEqual(ret, 1)
                self.assertTrue(mock_start.called)
                self.assertFalse(mock_success.called)
                self.assertTrue(mock_error.called)
                self.assertIn("Boom", mock_error.call_args[0][0])
                self.assertTrue(any("Boom" in line for line in log_ctx.output))

    @patch.object(DOLPHIN_CONVERT.Notifier, "send_error")
    @patch.object(DOLPHIN_CONVERT.Notifier, "send_success")
    @patch.object(DOLPHIN_CONVERT.Notifier, "send_start")
    def test_dispatcher_run_batch_partial_failure_returns_nonzero(
        self,
        mock_start,
        mock_success,
        mock_error,
    ) -> None:
        dispatcher = self.mod.ConversionDispatcher()
        with tempfile.TemporaryDirectory() as tmpdir:
            f1 = Path(tmpdir) / "f1.jpg"
            f2 = Path(tmpdir) / "f2.jpg"
            f1.touch()
            f2.touch()

            def fake_convert(src, dst, quality=None):
                if src == f1.resolve():
                    return dst
                raise self.mod.ConversionError("f2 failed")

            with (
                patch.object(self.mod.ImageAdapter, "convert", side_effect=fake_convert),
                self.assertLogs(self.mod.logger, level="ERROR"),
            ):
                ret = dispatcher.run_batch([f1, f2], "png")
                self.assertEqual(ret, 1)
                self.assertTrue(mock_start.called)
                self.assertTrue(mock_success.called)
                self.assertTrue(mock_error.called)
                self.assertIn("f2 failed", mock_error.call_args[0][0])

    @patch.object(DOLPHIN_CONVERT.Notifier, "send_error")
    @patch.object(DOLPHIN_CONVERT.Notifier, "send_start")
    def test_dispatcher_run_batch_more_than_three_errors(
        self,
        mock_start,
        mock_error,
    ) -> None:
        dispatcher = self.mod.ConversionDispatcher()
        with tempfile.TemporaryDirectory() as tmpdir:
            files = []
            for i in range(5):
                f = Path(tmpdir) / f"f{i}.jpg"
                f.touch()
                files.append(f)

            with (
                patch.object(
                    self.mod.ImageAdapter,
                    "convert",
                    side_effect=self.mod.ConversionError("Err"),
                ),
                self.assertLogs(self.mod.logger, level="ERROR"),
            ):
                ret = dispatcher.run_batch(files, "png")
                self.assertEqual(ret, 1)
                self.assertTrue(mock_error.called)
                err_text = mock_error.call_args[0][0]
                self.assertIn("autre(s) erreur(s)", err_text)

    @patch.object(DOLPHIN_CONVERT.Notifier, "send_start")
    @patch.object(DOLPHIN_CONVERT.Notifier, "send_success")
    def test_cli_execution_batch(self, mock_success, mock_start) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            f1 = Path(tmpdir) / "f1.jpg"
            f2 = Path(tmpdir) / "f2.jpg"
            f1.touch()
            f2.touch()

            with patch.object(
                self.mod.ImageAdapter,
                "convert",
                side_effect=lambda src, dst, quality=None: dst,
            ):
                ret = self.mod.cli_main(["--format", "webp", str(f1), str(f2)])
                self.assertEqual(ret, 0)
                self.assertTrue(mock_start.called)
                self.assertTrue(mock_success.called)

    @patch("sys.stderr")
    def test_cli_missing_format_argument(self, mock_stderr) -> None:
        ret = self.mod.cli_main(["photo.jpg"])
        self.assertNotEqual(ret, 0)

    @patch("sys.stderr")
    def test_cli_missing_files_argument(self, mock_stderr) -> None:
        ret = self.mod.cli_main(["-f", "png"])
        self.assertNotEqual(ret, 0)

    @patch.object(DOLPHIN_CONVERT.Notifier, "send_start")
    @patch.object(DOLPHIN_CONVERT.Notifier, "send_success")
    def test_cli_options_parsing(self, mock_success, mock_start) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            f1 = Path(tmpdir) / "f1.jpg"
            f1.touch()
            out_dir = Path(tmpdir) / "custom_out"
            out_dir.mkdir()

            with patch.object(
                self.mod.ImageAdapter,
                "convert",
                side_effect=lambda src, dst, quality=None: dst,
            ) as mock_conv:
                cli_args = ["-f", "webp", "-q", "75", "-o", str(out_dir), "--silent", str(f1)]
                ret = self.mod.cli_main(cli_args)
                self.assertEqual(ret, 0)
                mock_start.assert_called_once_with(count=1, target_format="webp", silent=True)
                self.assertTrue(mock_success.called)
                mock_conv.assert_called_once_with(
                    f1.resolve(),
                    out_dir.resolve() / "f1.webp",
                    quality="75",
                )

    def test_dispatcher_same_format_in_place_error(self) -> None:
        dispatcher = self.mod.ConversionDispatcher()
        with tempfile.TemporaryDirectory() as tmpdir:
            src = Path(tmpdir) / "image.png"
            src.touch()

            with self.assertRaises(self.mod.ConversionError) as ctx:
                dispatcher.convert_single(src, "png")
            self.assertIn(
                "Le fichier source 'image.png' est deja au format PNG.",
                str(ctx.exception),
            )

            same_dir_opts = self.mod.ConversionOptions(output_dir=src.parent)
            with self.assertRaises(self.mod.ConversionError) as ctx:
                dispatcher.convert_single(src, "PNG", options=same_dir_opts)
            self.assertIn(
                "Le fichier source 'image.png' est deja au format PNG.",
                str(ctx.exception),
            )

            out_dir = Path(tmpdir) / "other"
            out_dir.mkdir()
            other_opts = self.mod.ConversionOptions(output_dir=out_dir)
            expected = out_dir.resolve() / "image.png"
            with patch.object(self.mod.ImageAdapter, "convert", return_value=expected):
                res = dispatcher.convert_single(src, "png", options=other_opts)
                self.assertEqual(res, expected)

    @patch.object(DOLPHIN_CONVERT.Notifier, "send_error")
    @patch.object(DOLPHIN_CONVERT.Notifier, "send_success")
    @patch.object(DOLPHIN_CONVERT.Notifier, "send_start")
    def test_dispatcher_batch_concurrent_reservation(
        self,
        mock_start,
        mock_success,
        mock_error,
    ) -> None:
        dispatcher = self.mod.ConversionDispatcher()
        with tempfile.TemporaryDirectory() as tmpdir:
            dir1 = Path(tmpdir) / "dir1"
            dir2 = Path(tmpdir) / "dir2"
            dir1.mkdir()
            dir2.mkdir()
            f1 = dir1 / "photo.jpg"
            f2 = dir2 / "photo.jpg"
            f1.touch()
            f2.touch()
            out_dir = Path(tmpdir) / "out"
            out_dir.mkdir()

            allocated_targets: list[Path] = []
            list_lock = threading.Lock()

            def fake_convert(src, dst, quality=None):
                time.sleep(0.02)
                dst.touch()
                with list_lock:
                    allocated_targets.append(dst)
                return dst

            opts = self.mod.ConversionOptions(output_dir=out_dir, silent=True)
            with patch.object(self.mod.ImageAdapter, "convert", side_effect=fake_convert):
                ret = dispatcher.run_batch([f1, f2], "png", options=opts)
                self.assertEqual(ret, 0)
                self.assertEqual(len(allocated_targets), 2)
                target_names = {t.name for t in allocated_targets}
                self.assertEqual(target_names, {"photo.png", "photo_1.png"})
                mock_error.assert_not_called()

    @patch.object(DOLPHIN_CONVERT.Notifier, "send_error")
    @patch.object(DOLPHIN_CONVERT.Notifier, "send_success")
    @patch.object(DOLPHIN_CONVERT.Notifier, "send_start")
    @patch("subprocess.run")
    @patch("shutil.which", return_value="/usr/bin/libreoffice")
    def test_dispatcher_batch_libreoffice_isolated_profiles(
        self,
        mock_which,
        mock_run,
        mock_start,
        mock_success,
        mock_error,
    ) -> None:
        dispatcher = self.mod.ConversionDispatcher()
        profiles_seen: list[str] = []
        lock = threading.Lock()

        def fake_office(cmd, **kwargs):
            profile_arg = next(a for a in cmd if a.startswith("-env:UserInstallation="))
            with lock:
                profiles_seen.append(profile_arg)
            outdir = Path(cmd[cmd.index("--outdir") + 1])
            (outdir / "doc.pdf").touch()
            return MagicMock(returncode=0)

        mock_run.side_effect = fake_office

        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_path = Path(tmpdir)
            files = []
            for idx in range(3):
                src = tmp_path / f"doc{idx}.docx"
                src.touch()
                files.append(src)

            opts = self.mod.ConversionOptions(silent=True)
            ret = dispatcher.run_batch(files, "pdf", options=opts)
            self.assertEqual(ret, 0)
            self.assertEqual(len(profiles_seen), 3)
            self.assertEqual(len(set(profiles_seen)), 3)


if __name__ == "__main__":
    unittest.main()
