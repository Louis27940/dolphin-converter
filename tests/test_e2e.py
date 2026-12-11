"""Tests de bout en bout (E2E) pour le CLI dolphin-convert."""

import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


class TestEndToEndConversion(unittest.TestCase):
    def setUp(self) -> None:
        self._tmpdir_obj = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmpdir_obj.cleanup)
        self.tmpdir = Path(self._tmpdir_obj.name)
        self.bin_path = Path(__file__).parent.parent / "bin" / "dolphin-convert"
        self.env = {**os.environ, "DOLPHIN_CONVERT_NO_NOTIFY": "1"}

    def _run_cli(self, *args: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [str(self.bin_path), "--silent", *args],
            capture_output=True,
            text=True,
            env=self.env,
            check=False,
        )

    def test_e2e_image_conversion(self) -> None:
        if not shutil.which("magick") and not shutil.which("convert"):
            self.skipTest("ImageMagick non installe")

        src = self.tmpdir / "test.png"
        tool = shutil.which("magick") or "convert"
        subprocess.run([tool, "-size", "100x100", "xc:blue", str(src)], check=True)

        res = self._run_cli("--format", "webp", str(src))
        self.assertEqual(res.returncode, 0, msg=res.stderr)

        expected = self.tmpdir / "test.webp"
        self.assertTrue(expected.exists())
        self.assertGreater(expected.stat().st_size, 0)

    def test_e2e_audio_extraction(self) -> None:
        if not shutil.which("ffmpeg"):
            self.skipTest("FFmpeg non installe")

        src = self.tmpdir / "synth.wav"
        subprocess.run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-y",
                "-f",
                "lavfi",
                "-i",
                "sine=frequency=440:duration=1",
                str(src),
            ],
            check=True,
        )

        res = self._run_cli("--format", "mp3", str(src))
        self.assertEqual(res.returncode, 0, msg=res.stderr)

        expected = self.tmpdir / "synth.mp3"
        self.assertTrue(expected.exists())
        self.assertGreater(expected.stat().st_size, 0)

    def test_e2e_pandoc_md_to_docx_and_html(self) -> None:
        if not shutil.which("pandoc"):
            self.skipTest("Pandoc non installe")

        src = self.tmpdir / "notes.md"
        src.write_text("# Titre Document\n\nCeci est un test de conversion Pandoc.")

        res_docx = self._run_cli("--format", "docx", str(src))
        self.assertEqual(res_docx.returncode, 0, msg=res_docx.stderr)
        expected_docx = self.tmpdir / "notes.docx"
        self.assertTrue(expected_docx.exists())
        self.assertGreater(expected_docx.stat().st_size, 1000)

        res_html = self._run_cli("--format", "html", str(src))
        self.assertEqual(res_html.returncode, 0, msg=res_html.stderr)
        expected_html = self.tmpdir / "notes.html"
        self.assertTrue(expected_html.exists())
        content = expected_html.read_text()
        self.assertIn("Titre Document", content)
        self.assertIn("<html", content)

    def test_e2e_pandoc_docx_to_md(self) -> None:
        if not shutil.which("pandoc"):
            self.skipTest("Pandoc non installe")

        md_src = self.tmpdir / "original.md"
        md_src.write_text("# Chapitre 1\n\nTexte du document.")
        docx_file = self.tmpdir / "original.docx"
        subprocess.run(["pandoc", str(md_src), "-o", str(docx_file)], check=True)

        out_dir = self.tmpdir / "out_md"
        out_dir.mkdir()
        res = self._run_cli("--format", "md", "-o", str(out_dir), str(docx_file))
        self.assertEqual(res.returncode, 0, msg=res.stderr)
        expected_md = out_dir / "original.md"
        self.assertTrue(expected_md.exists())
        content = expected_md.read_text()
        self.assertIn("Chapitre 1", content)

    def test_e2e_pandoc_html_to_md(self) -> None:
        if not shutil.which("pandoc"):
            self.skipTest("Pandoc non installe")

        html_src = self.tmpdir / "page.html"
        html_src.write_text("<h1>Titre HTML</h1><p>Contenu de test.</p>")

        res = self._run_cli("--format", "md", str(html_src))
        self.assertEqual(res.returncode, 0, msg=res.stderr)
        expected_md = self.tmpdir / "page.md"
        self.assertTrue(expected_md.exists())
        self.assertIn("Titre HTML", expected_md.read_text())

    def test_e2e_jxl_roundtrip(self) -> None:
        if not shutil.which("magick") and not shutil.which("cjxl"):
            self.skipTest("ImageMagick / libjxl non installe")
        if not shutil.which("cjxl"):
            self.skipTest("libjxl non installe")

        src = self.tmpdir / "sample.png"
        tool = shutil.which("magick") or "convert"
        subprocess.run([tool, "-size", "64x64", "xc:green", str(src)], check=True)

        res_jxl = self._run_cli("--format", "jxl", str(src))
        self.assertEqual(res_jxl.returncode, 0, msg=res_jxl.stderr)
        jxl_file = self.tmpdir / "sample.jxl"
        self.assertTrue(jxl_file.exists())
        self.assertGreater(jxl_file.stat().st_size, 0)

        out_dir = self.tmpdir / "decoded"
        out_dir.mkdir()
        res_png = self._run_cli("--format", "png", "-o", str(out_dir), str(jxl_file))
        self.assertEqual(res_png.returncode, 0, msg=res_png.stderr)
        decoded_png = out_dir / "sample.png"
        self.assertTrue(decoded_png.exists())
        self.assertGreater(decoded_png.stat().st_size, 0)

    def test_e2e_jpg_to_jxl_lossless_transcode(self) -> None:
        if not shutil.which("magick") or not shutil.which("cjxl"):
            self.skipTest("ImageMagick ou libjxl non installe")

        src = self.tmpdir / "photo.jpg"
        subprocess.run(["magick", "-size", "128x128", "plasma:fractal", str(src)], check=True)

        res = self._run_cli("--format", "jxl", str(src))
        self.assertEqual(res.returncode, 0, msg=res.stderr)
        jxl_file = self.tmpdir / "photo.jxl"
        self.assertTrue(jxl_file.exists())
        self.assertGreater(jxl_file.stat().st_size, 0)

    def test_e2e_video_to_gif_palette(self) -> None:
        if not shutil.which("ffmpeg"):
            self.skipTest("FFmpeg non installe")

        src = self.tmpdir / "clip.mp4"
        subprocess.run(
            [
                "ffmpeg",
                "-nostdin",
                "-v",
                "error",
                "-y",
                "-f",
                "lavfi",
                "-i",
                "testsrc=duration=1:size=160x120:rate=10",
                "-c:v",
                "libx264",
                "-pix_fmt",
                "yuv420p",
                str(src),
            ],
            check=True,
        )

        res = self._run_cli("--format", "gif", str(src))
        self.assertEqual(res.returncode, 0, msg=res.stderr)
        gif_file = self.tmpdir / "clip.gif"
        self.assertTrue(gif_file.exists())
        self.assertGreater(gif_file.stat().st_size, 0)

    def test_e2e_ico_conversion(self) -> None:
        if not shutil.which("magick") and not shutil.which("convert"):
            self.skipTest("ImageMagick non installe")

        src = self.tmpdir / "big_icon.png"
        tool = shutil.which("magick") or "convert"
        subprocess.run([tool, "-size", "512x512", "xc:purple", str(src)], check=True)

        res = self._run_cli("--format", "ico", str(src))
        self.assertEqual(res.returncode, 0, msg=res.stderr)
        ico_file = self.tmpdir / "big_icon.ico"
        self.assertTrue(ico_file.exists())
        self.assertGreater(ico_file.stat().st_size, 0)

    def test_e2e_audio_opus_and_m4a(self) -> None:
        if not shutil.which("ffmpeg"):
            self.skipTest("FFmpeg non installe")

        src = self.tmpdir / "tone.wav"
        subprocess.run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-y",
                "-f",
                "lavfi",
                "-i",
                "sine=frequency=440:duration=1",
                str(src),
            ],
            check=True,
        )

        for fmt in ("opus", "m4a"):
            res = self._run_cli("--format", fmt, str(src))
            self.assertEqual(res.returncode, 0, msg=res.stderr)
            expected = self.tmpdir / f"tone.{fmt}"
            self.assertTrue(expected.exists())
            self.assertGreater(expected.stat().st_size, 0)

    def test_e2e_pandoc_md_to_odt_and_epub(self) -> None:
        if not shutil.which("pandoc"):
            self.skipTest("Pandoc non installe")

        src = self.tmpdir / "guide.md"
        src.write_text("# Guide\n\nContenu du livre de test.\n")

        for fmt in ("odt", "epub"):
            res = self._run_cli("--format", fmt, str(src))
            self.assertEqual(res.returncode, 0, msg=res.stderr)
            out = self.tmpdir / f"guide.{fmt}"
            self.assertTrue(out.exists())
            self.assertGreater(out.stat().st_size, 0)

        out_dir = self.tmpdir / "from_epub"
        out_dir.mkdir()
        epub_path = self.tmpdir / "guide.epub"
        res_back = self._run_cli("--format", "md", "-o", str(out_dir), str(epub_path))
        self.assertEqual(res_back.returncode, 0, msg=res_back.stderr)
        self.assertIn("Guide", (out_dir / "guide.md").read_text())

    def test_e2e_cli_writes_errors_to_stderr(self) -> None:
        res = self._run_cli("--format", "png", str(self.tmpdir / "missing.jpg"))
        self.assertEqual(res.returncode, 1)
        self.assertIn("Le fichier source n'existe pas", res.stderr)


if __name__ == "__main__":
    unittest.main()
