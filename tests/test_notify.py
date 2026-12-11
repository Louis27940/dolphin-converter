"""Tests unitaires pour Notifier."""

import os
from pathlib import Path
import subprocess
import unittest
from unittest.mock import patch

try:
    from tests.helpers import load_module
except ImportError:
    from helpers import load_module

DOLPHIN_CONVERT = load_module()


class TestNotifier(unittest.TestCase):
    def setUp(self) -> None:
        self.mod = DOLPHIN_CONVERT
        self.notifier = self.mod.Notifier
        which_patcher = patch("shutil.which", return_value="/usr/bin/notify-send")
        self.mock_which = which_patcher.start()
        self.addCleanup(which_patcher.stop)

        env_clean = {
            k: v for k, v in os.environ.items() if k != self.notifier.DISABLE_ENV_VAR
        }
        env_patcher = patch.dict(os.environ, env_clean, clear=True)
        env_patcher.start()
        self.addCleanup(env_patcher.stop)

    @patch("subprocess.run")
    def test_send_start_non_silent(self, mock_run) -> None:
        self.notifier.send_start(count=3, target_format="webp", silent=False)
        self.assertTrue(mock_run.called)
        args = mock_run.call_args[0][0]
        self.assertEqual(args[0], "/usr/bin/notify-send")
        self.assertIn("--", args)
        self.assertIn("Dolphin Converter", args)
        self.assertTrue(any("3" in a and "webp" in a.lower() for a in args))
        self.assertEqual(
            mock_run.call_args[1]["timeout"],
            self.notifier.NOTIFY_TIMEOUT_SECONDS,
        )

    @patch("subprocess.run")
    def test_send_start_silent(self, mock_run) -> None:
        self.notifier.send_start(count=3, target_format="webp", silent=True)
        self.assertFalse(mock_run.called)

    @patch("subprocess.run")
    def test_send_start_zero_count(self, mock_run) -> None:
        self.notifier.send_start(count=0, target_format="webp", silent=False)
        self.assertFalse(mock_run.called)

    @patch("subprocess.run")
    def test_send_start_single(self, mock_run) -> None:
        self.notifier.send_start(count=1, target_format="webp", silent=False)
        self.assertTrue(mock_run.called)
        args = mock_run.call_args[0][0]
        self.assertTrue(any("1 fichier vers WEBP" in a for a in args))

    @patch("subprocess.run")
    def test_send_success_single(self, mock_run) -> None:
        sample = Path("/home/user/photo.png")
        self.notifier.send_success(success_count=1, target_format="png", sample_file=sample)
        self.assertTrue(mock_run.called)
        args = mock_run.call_args[0][0]
        self.assertEqual(args[0], "/usr/bin/notify-send")
        self.assertIn("--", args)
        self.assertTrue(any("photo.png" in a for a in args))

    @patch("subprocess.run")
    def test_send_success_multiple(self, mock_run) -> None:
        self.notifier.send_success(success_count=3, target_format="jpg")
        self.assertTrue(mock_run.called)
        args = mock_run.call_args[0][0]
        self.assertEqual(args[0], "/usr/bin/notify-send")
        self.assertTrue(any("3 fichiers convertis avec succes vers JPG." in a for a in args))

    @patch("subprocess.run")
    def test_send_success_zero_count(self, mock_run) -> None:
        self.notifier.send_success(success_count=0, target_format="png")
        self.assertFalse(mock_run.called)

    @patch("subprocess.run")
    def test_send_error_with_option_like_message(self, mock_run) -> None:
        self.notifier.send_error("-evil-file.png: Erreur critique")
        self.assertTrue(mock_run.called)
        args = mock_run.call_args[0][0]
        self.assertEqual(args[0], "/usr/bin/notify-send")
        self.assertIn("critical", args)
        sep_idx = args.index("--")
        self.assertEqual(args[sep_idx + 1], "Erreur de conversion")
        self.assertEqual(args[sep_idx + 2], "-evil-file.png: Erreur critique")

    @patch("subprocess.run")
    def test_run_notify_without_notify_send(self, mock_run) -> None:
        self.mock_which.return_value = None
        self.notifier.send_error("Test sans notify-send")
        self.assertFalse(mock_run.called)

    @patch("subprocess.run")
    def test_run_notify_disabled_via_env(self, mock_run) -> None:
        with patch.dict(os.environ, {self.notifier.DISABLE_ENV_VAR: "1"}):
            self.notifier.send_error("Test desactive")
        self.assertFalse(mock_run.called)

    @patch("subprocess.run", side_effect=OSError("Command failed"))
    def test_run_notify_oserror_handled(self, mock_run) -> None:
        self.notifier.send_error("Test oserror")
        self.assertTrue(mock_run.called)

    @patch("subprocess.run", side_effect=subprocess.TimeoutExpired(cmd="notify-send", timeout=5))
    def test_run_notify_timeout_handled(self, mock_run) -> None:
        self.notifier.send_error("Test timeout")
        self.assertTrue(mock_run.called)


if __name__ == "__main__":
    unittest.main()
