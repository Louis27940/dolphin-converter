"""Tests unitaires pour NamingResolver."""

from pathlib import Path
import tempfile
import unittest

try:
    from tests.helpers import load_module
except ImportError:
    from helpers import load_module

DOLPHIN_CONVERT = load_module()


class TestNamingResolver(unittest.TestCase):
    def setUp(self) -> None:
        self.mod = DOLPHIN_CONVERT
        self.resolver = self.mod.NamingResolver

    def test_extension_replacement(self) -> None:
        source = Path("/tmp/photos/vacances.jpg")
        target = self.resolver.resolve_target_path(source, "png")
        self.assertEqual(target, Path("/tmp/photos/vacances.png"))

    def test_extension_replacement_lowercase(self) -> None:
        source = Path("/tmp/photos/DOC.JPG")
        target = self.resolver.resolve_target_path(source, "WEBP")
        self.assertEqual(target, Path("/tmp/photos/DOC.webp"))

    def test_custom_output_dir(self) -> None:
        source = Path("/tmp/photos/vacances.jpg")
        out_dir = Path("/tmp/converted")
        target = self.resolver.resolve_target_path(source, "png", output_dir=out_dir)
        self.assertEqual(target, Path("/tmp/converted/vacances.png"))

    def test_invalid_target_format_rejected(self) -> None:
        source = Path("/tmp/photos/vacances.jpg")
        for invalid in ("", "   ", ".", "../png", "a/b", "png;rm"):
            with self.assertRaises(self.mod.ConversionError):
                self.resolver.resolve_target_path(source, invalid)

    def test_collision_incrementation(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            base = Path(tmpdir)
            target = base / "image.png"
            target.touch()

            unique_1 = self.resolver.get_unique_path(target)
            self.assertEqual(unique_1, base / "image_1.png")
            unique_1.touch()

            unique_2 = self.resolver.get_unique_path(target)
            self.assertEqual(unique_2, base / "image_2.png")

    def test_collision_with_broken_symlink(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            base = Path(tmpdir)
            target = base / "image.png"
            target.symlink_to(base / "missing_target.png")

            unique = self.resolver.get_unique_path(target)
            self.assertEqual(unique, base / "image_1.png")

    def test_collision_with_reserved_paths(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            base = Path(tmpdir)
            target = base / "image.png"

            reserved: set[Path] = {target}
            unique_1 = self.resolver.get_unique_path(target, reserved_paths=reserved)
            self.assertEqual(unique_1, base / "image_1.png")

            reserved.add(unique_1)
            unique_2 = self.resolver.get_unique_path(target, reserved_paths=reserved)
            self.assertEqual(unique_2, base / "image_2.png")

    def test_collision_with_unnormalized_reserved_path(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            base = Path(tmpdir)
            sub = base / "sub"
            sub.mkdir()
            target = base / "image.png"
            unnormalized = sub / ".." / "image.png"

            unique = self.resolver.get_unique_path(target, reserved_paths={unnormalized})
            self.assertEqual(unique, base / "image_1.png")

    def test_unreserved_returns_original_if_not_exists(self) -> None:
        target = Path("/nonexistent_dir_xyz/test.png")
        reserved: set[Path] = set()
        unique = self.resolver.get_unique_path(target, reserved_paths=reserved)
        self.assertEqual(unique, target)


if __name__ == "__main__":
    unittest.main()
