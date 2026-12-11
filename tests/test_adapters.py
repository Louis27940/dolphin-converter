"""Tests unitaires pour les adaptateurs de conversion."""

from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import MagicMock, patch

try:
    from tests.helpers import load_module
except ImportError:
    from helpers import load_module

DOLPHIN_CONVERT = load_module()


class TestAdapters(unittest.TestCase):
    def setUp(self) -> None:
        self.mod = DOLPHIN_CONVERT

    def test_image_adapter_can_handle(self) -> None:
        adapter = self.mod.ImageAdapter()
        self.assertTrue(adapter.can_handle(Path("photo.jpg"), "webp"))
        self.assertTrue(adapter.can_handle(Path("dessin.png"), "jpg"))
        self.assertTrue(adapter.can_handle(Path("photo.png"), "jxl"))
        self.assertTrue(adapter.can_handle(Path("photo.jxl"), "webp"))
        self.assertTrue(adapter.can_handle(Path("photo.heif"), "png"))
        self.assertTrue(adapter.can_handle(Path("logo.svg"), "ico"))
        self.assertTrue(adapter.can_handle(Path("asset.psd"), "qoi"))
        self.assertTrue(adapter.can_handle(Path("scan.jp2"), "gif"))
        self.assertFalse(adapter.can_handle(Path("video.mp4"), "webp"))

    def test_media_adapter_can_handle(self) -> None:
        adapter = self.mod.MediaAdapter()
        self.assertTrue(adapter.can_handle(Path("video.mp4"), "mkv"))
        self.assertTrue(adapter.can_handle(Path("video.mp4"), "mov"))
        self.assertTrue(adapter.can_handle(Path("video.mp4"), "gif"))
        self.assertTrue(adapter.can_handle(Path("video.mp4"), "mp3"))
        self.assertTrue(adapter.can_handle(Path("audio.wav"), "ogg"))
        self.assertTrue(adapter.can_handle(Path("audio.aiff"), "opus"))
        self.assertTrue(adapter.can_handle(Path("audio.flac"), "m4a"))
        self.assertFalse(adapter.can_handle(Path("audio.mp3"), "mp4"))
        self.assertFalse(adapter.can_handle(Path("audio.wav"), "webm"))
        self.assertFalse(adapter.can_handle(Path("audio.mp3"), "gif"))
        self.assertFalse(adapter.can_handle(Path("doc.pdf"), "mp3"))

    def test_document_adapter_can_handle(self) -> None:
        adapter = self.mod.DocumentAdapter()
        self.assertTrue(adapter.can_handle(Path("doc.pdf"), "png"))
        self.assertTrue(adapter.can_handle(Path("doc.pdf"), "tiff"))
        self.assertTrue(adapter.can_handle(Path("note.md"), "pdf"))
        self.assertTrue(adapter.can_handle(Path("fichier.docx"), "pdf"))
        self.assertTrue(adapter.can_handle(Path("fichier.doc"), "pdf"))
        self.assertTrue(adapter.can_handle(Path("budget.xlsx"), "pdf"))
        self.assertTrue(adapter.can_handle(Path("slides.pptx"), "pdf"))
        self.assertTrue(adapter.can_handle(Path("table.ods"), "pdf"))
        self.assertTrue(adapter.can_handle(Path("livre.epub"), "pdf"))
        self.assertTrue(adapter.can_handle(Path("livre.epub"), "md"))
        self.assertTrue(adapter.can_handle(Path("page.html"), "pdf"))
        self.assertTrue(adapter.can_handle(Path("page.html"), "md"))
        self.assertTrue(adapter.can_handle(Path("page.html"), "docx"))
        self.assertTrue(adapter.can_handle(Path("note.md"), "docx"))
        self.assertTrue(adapter.can_handle(Path("note.md"), "odt"))
        self.assertTrue(adapter.can_handle(Path("note.md"), "epub"))
        self.assertTrue(adapter.can_handle(Path("note.md"), "rtf"))
        self.assertTrue(adapter.can_handle(Path("note.md"), "txt"))
        self.assertTrue(adapter.can_handle(Path("note.md"), "html"))
        self.assertFalse(adapter.can_handle(Path("fichier.doc"), "md"))
        self.assertFalse(adapter.can_handle(Path("fichier.doc"), "docx"))
        self.assertFalse(adapter.can_handle(Path("fichier.docx"), "png"))

    @patch("subprocess.run")
    @patch("shutil.which", return_value="/usr/bin/magick")
    def test_image_convert_command(self, mock_which, mock_run) -> None:
        mock_run.return_value = MagicMock(returncode=0)
        adapter = self.mod.ImageAdapter()
        src = Path("/tmp/test.png")
        dst = Path("/tmp/test.webp")
        out = adapter.convert(src, dst, quality="80")
        self.assertEqual(out, dst)
        args = mock_run.call_args[0][0]
        self.assertEqual(args[0], "/usr/bin/magick")
        self.assertIn("-quality", args)
        self.assertIn("80", args)

    @patch("subprocess.run")
    @patch("shutil.which", return_value="/usr/bin/ffmpeg")
    def test_media_convert_audio_extraction(self, mock_which, mock_run) -> None:
        mock_run.return_value = MagicMock(returncode=0)
        adapter = self.mod.MediaAdapter()
        src = Path("/tmp/video.mp4")
        dst = Path("/tmp/video.mp3")
        out = adapter.convert(src, dst)
        self.assertEqual(out, dst)
        args = mock_run.call_args[0][0]
        self.assertEqual(args[0], "/usr/bin/ffmpeg")
        self.assertIn("-nostdin", args)
        self.assertNotIn("-stats", args)
        self.assertIn("-vn", args)
        self.assertIn("libmp3lame", args)
        self.assertIn("-q:a", args)
        self.assertIn("2", args)

    @patch("shutil.which", return_value=None)
    def test_missing_tool_error(self, mock_which) -> None:
        adapter = self.mod.ImageAdapter()
        with self.assertRaises(self.mod.MissingToolError):
            adapter.convert(Path("test.png"), Path("test.webp"))

    def test_base_adapter_is_abstract(self) -> None:
        with self.assertRaises(TypeError):
            self.mod.BaseAdapter()

    @patch("subprocess.run")
    @patch("shutil.which", return_value="/usr/bin/magick")
    def test_image_convert_default_qualities(self, mock_which, mock_run) -> None:
        mock_run.return_value = MagicMock(returncode=0)
        adapter = self.mod.ImageAdapter()

        adapter.convert(Path("/tmp/test.png"), Path("/tmp/test.jpg"))
        args = mock_run.call_args[0][0]
        self.assertIn("-quality", args)
        self.assertIn("85", args)
        self.assertIn("-sampling-factor", args)
        self.assertIn("4:2:0", args)
        self.assertIn("-interlace", args)
        self.assertIn("Plane", args)

        adapter.convert(Path("/tmp/test.png"), Path("/tmp/test.webp"))
        args = mock_run.call_args[0][0]
        self.assertIn("-quality", args)
        self.assertIn("82", args)
        self.assertIn("webp:method=6", args)

        adapter.convert(Path("/tmp/test.png"), Path("/tmp/test.avif"))
        args = mock_run.call_args[0][0]
        self.assertIn("-quality", args)
        self.assertIn("60", args)
        self.assertIn("heic:speed=4", args)

        adapter.convert(Path("/tmp/test.png"), Path("/tmp/test.heic"))
        args = mock_run.call_args[0][0]
        self.assertIn("-quality", args)
        self.assertIn("75", args)
        self.assertIn("heic:speed=5", args)

        adapter.convert(Path("/tmp/test.png"), Path("/tmp/test.jxl"))
        args = mock_run.call_args[0][0]
        self.assertIn("-quality", args)
        self.assertIn("90", args)
        self.assertIn("jxl:effort=7", args)

    @patch("subprocess.run")
    @patch("shutil.which", return_value="/usr/bin/magick")
    def test_image_convert_format_specific_presets(self, mock_which, mock_run) -> None:
        mock_run.return_value = MagicMock(returncode=0)
        adapter = self.mod.ImageAdapter()

        for preset, expected in (("high", "75"), ("medium", "60"), ("low", "45")):
            adapter.convert(Path("/tmp/a.png"), Path("/tmp/a.avif"), quality=preset)
            args = mock_run.call_args[0][0]
            self.assertEqual(args[args.index("-quality") + 1], expected)

    @patch("subprocess.run")
    @patch("shutil.which", return_value="/usr/bin/magick")
    def test_image_convert_svg_uses_density_and_background(self, mock_which, mock_run) -> None:
        mock_run.return_value = MagicMock(returncode=0)
        adapter = self.mod.ImageAdapter()

        adapter.convert(Path("/tmp/logo.svg"), Path("/tmp/logo.png"))
        args = mock_run.call_args[0][0]
        self.assertEqual(args[1:5], ["-background", "none", "-density", "300"])

        adapter.convert(Path("/tmp/logo.svg"), Path("/tmp/logo.jpg"))
        args = mock_run.call_args[0][0]
        self.assertEqual(args[1:5], ["-background", "white", "-density", "300"])

    @patch("subprocess.run")
    @patch("shutil.which", return_value="/usr/bin/magick")
    def test_image_convert_ico_uses_auto_resize(self, mock_which, mock_run) -> None:
        mock_run.return_value = MagicMock(returncode=0)
        adapter = self.mod.ImageAdapter()
        adapter.convert(Path("/tmp/logo.png"), Path("/tmp/logo.ico"))
        args = mock_run.call_args[0][0]
        self.assertIn("-define", args)
        self.assertIn("icon:auto-resize=256,128,64,48,32,16", args)

    @patch("subprocess.run")
    @patch("shutil.which")
    def test_image_convert_jpg_to_jxl_lossless_via_cjxl(self, mock_which, mock_run) -> None:
        mock_which.side_effect = lambda t: f"/usr/bin/{t}" if t in ("magick", "cjxl") else None
        mock_run.return_value = MagicMock(returncode=0, stdout="", stderr="")
        adapter = self.mod.ImageAdapter()

        out = adapter.convert(Path("/tmp/photo.jpg"), Path("/tmp/photo.jxl"))
        self.assertEqual(out, Path("/tmp/photo.jxl"))
        args = mock_run.call_args[0][0]
        self.assertEqual(args[0], "/usr/bin/cjxl")
        self.assertIn("-e", args)
        self.assertIn("7", args)
        self.assertNotIn("-q", args)

        # Explicit quality disables lossless JPEG transcode and uses ImageMagick
        adapter.convert(Path("/tmp/photo.jpg"), Path("/tmp/photo.jxl"), quality="80")
        args = mock_run.call_args[0][0]
        self.assertEqual(args[0], "/usr/bin/magick")
        self.assertEqual(args[args.index("-quality") + 1], "80")

    @patch("subprocess.run")
    @patch("shutil.which")
    def test_image_convert_jxl_fallback_to_cjxl(self, mock_which, mock_run) -> None:
        def fake_which(tool: str) -> str | None:
            if tool in ("magick", "cjxl"):
                return f"/usr/bin/{tool}"
            return None

        def fake_run(cmd, **kwargs):
            if "-list" in cmd:
                return MagicMock(returncode=0, stdout="  PNG* PNG rw- Portable Network Graphics\n")
            return MagicMock(returncode=0, stdout="", stderr="")

        mock_which.side_effect = fake_which
        mock_run.side_effect = fake_run
        adapter = self.mod.ImageAdapter()
        out = adapter.convert(Path("/tmp/photo.png"), Path("/tmp/photo.jxl"))
        self.assertEqual(out, Path("/tmp/photo.jxl"))
        args = mock_run.call_args[0][0]
        self.assertEqual(args[0], "/usr/bin/cjxl")
        self.assertIn("-e", args)
        self.assertIn("7", args)
        self.assertIn("-q", args)
        self.assertIn("90", args)

    @patch("subprocess.run")
    @patch("shutil.which")
    def test_image_convert_jxl_fallback_to_djxl(self, mock_which, mock_run) -> None:
        def fake_which(tool: str) -> str | None:
            if tool in ("magick", "djxl"):
                return f"/usr/bin/{tool}"
            return None

        def fake_run(cmd, **kwargs):
            if "-list" in cmd:
                return MagicMock(returncode=0, stdout="  PNG* PNG rw- Portable Network Graphics\n")
            return MagicMock(returncode=0, stdout="", stderr="")

        mock_which.side_effect = fake_which
        mock_run.side_effect = fake_run
        adapter = self.mod.ImageAdapter()
        out = adapter.convert(Path("/tmp/photo.jxl"), Path("/tmp/photo.png"))
        self.assertEqual(out, Path("/tmp/photo.png"))
        args = mock_run.call_args[0][0]
        self.assertEqual(args[0], "/usr/bin/djxl")

    @patch("subprocess.run")
    @patch("shutil.which")
    def test_image_convert_jxl_missing_optional_libjxl(self, mock_which, mock_run) -> None:
        mock_which.side_effect = lambda t: "/usr/bin/magick" if t == "magick" else None
        mock_run.return_value = MagicMock(
            returncode=0,
            stdout="  PNG* PNG rw- Portable Network Graphics\n",
        )
        adapter = self.mod.ImageAdapter()
        with self.assertRaises(self.mod.MissingToolError) as ctx:
            adapter.convert(Path("/tmp/photo.png"), Path("/tmp/photo.jxl"))
        self.assertEqual(ctx.exception.tool_name, "libjxl")
        self.assertIn("libjxl", ctx.exception.install_hint)

    @patch("subprocess.run")
    @patch("shutil.which", return_value="/usr/bin/magick")
    def test_image_convert_avif_missing_optional_libheif(self, mock_which, mock_run) -> None:
        mock_run.return_value = MagicMock(
            returncode=0,
            stdout="  PNG* PNG rw- Portable Network Graphics\n",
        )
        adapter = self.mod.ImageAdapter()
        with self.assertRaises(self.mod.MissingToolError) as ctx:
            adapter.convert(Path("/tmp/photo.png"), Path("/tmp/photo.avif"))
        self.assertEqual(ctx.exception.tool_name, "libheif")
        self.assertIn("libheif", ctx.exception.install_hint)

    @patch("subprocess.run")
    @patch("shutil.which", return_value="/usr/bin/magick")
    def test_image_convert_quality_presets(self, mock_which, mock_run) -> None:
        mock_run.return_value = MagicMock(returncode=0)
        adapter = self.mod.ImageAdapter()
        src = Path("/tmp/test.png")
        dst = Path("/tmp/test.jpg")

        for raw_quality, expected in (
            ("high", "95"),
            ("Medium", "80"),
            ("LOW", "60"),
            ("75", "75"),
            (55, "55"),
        ):
            adapter.convert(src, dst, quality=raw_quality)
            args = mock_run.call_args[0][0]
            idx = args.index("-quality")
            self.assertEqual(args[idx + 1], expected)

    @patch("shutil.which", return_value="/usr/bin/magick")
    def test_image_convert_invalid_quality(self, mock_which) -> None:
        adapter = self.mod.ImageAdapter()
        for bad_quality in ("abc", "0", 0, "-10", "101", 150, True):
            with self.assertRaises(self.mod.ConversionError):
                adapter.convert(Path("/tmp/a.png"), Path("/tmp/a.jpg"), quality=bad_quality)

    @patch("subprocess.run")
    @patch("shutil.which", return_value="/usr/bin/magick")
    def test_image_convert_failure_cleans_partial_output(self, mock_which, mock_run) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_path = Path(tmpdir)
            src = tmp_path / "bad.png"
            src.touch()
            dst = tmp_path / "bad.jpg"

            def fake_fail(cmd, **kwargs):
                dst.write_bytes(b"partial")
                return MagicMock(returncode=1, stderr="Corrupt image file", stdout="")

            mock_run.side_effect = fake_fail
            adapter = self.mod.ImageAdapter()
            with self.assertRaises(self.mod.ConversionError) as ctx:
                adapter.convert(src, dst)
            self.assertIn("Corrupt image file", str(ctx.exception))
            self.assertFalse(dst.exists())

    @patch("subprocess.run", side_effect=subprocess.TimeoutExpired(cmd="magick", timeout=600))
    @patch("shutil.which", return_value="/usr/bin/magick")
    def test_adapter_timeout_raises_conversion_error(self, mock_which, mock_run) -> None:
        adapter = self.mod.ImageAdapter()
        with self.assertRaises(self.mod.ConversionError) as ctx:
            adapter.convert(Path("/tmp/a.png"), Path("/tmp/a.webp"))
        self.assertIn("Delai depasse", str(ctx.exception))

    @patch("subprocess.run", side_effect=OSError("Exec format error"))
    @patch("shutil.which", return_value="/usr/bin/magick")
    def test_adapter_oserror_raises_conversion_error(self, mock_which, mock_run) -> None:
        adapter = self.mod.ImageAdapter()
        with self.assertRaises(self.mod.ConversionError) as ctx:
            adapter.convert(Path("/tmp/a.png"), Path("/tmp/a.webp"))
        self.assertIn("Impossible d'executer", str(ctx.exception))

    @patch("subprocess.run")
    @patch("shutil.which", return_value="/usr/bin/ffmpeg")
    def test_media_convert_targets(self, mock_which, mock_run) -> None:
        mock_run.return_value = MagicMock(returncode=0)
        adapter = self.mod.MediaAdapter()

        adapter.convert(Path("/tmp/input.mkv"), Path("/tmp/output.mp4"))
        args = mock_run.call_args[0][0]
        self.assertIn("libx264", args)
        self.assertIn("yuv420p", args)
        self.assertIn("+faststart", args)

        adapter.convert(Path("/tmp/input.mp4"), Path("/tmp/output.mkv"))
        args = mock_run.call_args[0][0]
        self.assertIn("libx264", args)
        self.assertIn("yuv420p", args)

        adapter.convert(Path("/tmp/input.mp4"), Path("/tmp/output.webm"))
        args = mock_run.call_args[0][0]
        self.assertIn("libvpx-vp9", args)
        self.assertIn("-row-mt", args)
        self.assertIn("yuv420p", args)
        self.assertIn("libopus", args)

        adapter.convert(Path("/tmp/input.mp4"), Path("/tmp/output.aac"))
        args = mock_run.call_args[0][0]
        self.assertIn("aac", args)
        self.assertIn("-vn", args)

        adapter.convert(Path("/tmp/input.wav"), Path("/tmp/output.flac"))
        args = mock_run.call_args[0][0]
        self.assertIn("flac", args)
        self.assertIn("-compression_level", args)
        self.assertIn("8", args)

        adapter.convert(Path("/tmp/input.mp3"), Path("/tmp/output.wav"))
        args = mock_run.call_args[0][0]
        self.assertIn("pcm_s16le", args)

        adapter.convert(Path("/tmp/input.mp3"), Path("/tmp/output.ogg"))
        args = mock_run.call_args[0][0]
        self.assertIn("libvorbis", args)

        adapter.convert(Path("/tmp/input.wav"), Path("/tmp/output.opus"))
        args = mock_run.call_args[0][0]
        self.assertIn("libopus", args)
        self.assertIn("-vbr", args)
        self.assertIn("-compression_level", args)
        self.assertIn("-vn", args)

        adapter.convert(Path("/tmp/input.wav"), Path("/tmp/output.m4a"))
        args = mock_run.call_args[0][0]
        self.assertIn("aac", args)
        self.assertIn("+faststart", args)
        self.assertIn("-vn", args)

        adapter.convert(Path("/tmp/input.mp4"), Path("/tmp/output.mov"))
        args = mock_run.call_args[0][0]
        self.assertIn("libx264", args)
        self.assertIn("yuv420p", args)
        self.assertIn("+faststart", args)

        adapter.convert(Path("/tmp/input.mp4"), Path("/tmp/output.gif"))
        args = mock_run.call_args[0][0]
        self.assertIn("-filter_complex", args)
        self.assertTrue(any("palettegen" in a and "paletteuse" in a for a in args))
        self.assertIn("-loop", args)

    @patch("shutil.which", return_value="/usr/bin/ffmpeg")
    def test_media_convert_unsupported_target(self, mock_which) -> None:
        adapter = self.mod.MediaAdapter()
        with self.assertRaises(self.mod.ConversionError):
            adapter.convert(Path("/tmp/input.mp4"), Path("/tmp/output.xyz"))

    @patch("subprocess.run")
    @patch("shutil.which", return_value="/usr/bin/ffmpeg")
    def test_media_convert_failure(self, mock_which, mock_run) -> None:
        mock_run.return_value = MagicMock(returncode=1, stderr="FFmpeg decoding error", stdout="")
        adapter = self.mod.MediaAdapter()
        with self.assertRaises(self.mod.ConversionError) as ctx:
            adapter.convert(Path("/tmp/bad.mp4"), Path("/tmp/bad.mp3"))
        self.assertIn("FFmpeg decoding error", str(ctx.exception))

    @patch("shutil.which", return_value=None)
    def test_media_convert_missing_tool(self, mock_which) -> None:
        adapter = self.mod.MediaAdapter()
        with self.assertRaises(self.mod.MissingToolError):
            adapter.convert(Path("/tmp/input.mp4"), Path("/tmp/output.mp3"))

    @patch("subprocess.run")
    @patch("shutil.which", return_value="/usr/bin/pdftoppm")
    def test_document_convert_pdf_single_page(self, mock_which, mock_run) -> None:
        adapter = self.mod.DocumentAdapter()

        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_path = Path(tmpdir)
            src = tmp_path / "document.pdf"
            src.touch()
            dst = tmp_path / "document.png"

            def fake_pdftoppm(cmd, **kwargs):
                prefix = Path(cmd[-1])
                Path(f"{prefix}-1.png").write_bytes(b"png-data")
                return MagicMock(returncode=0)

            mock_run.side_effect = fake_pdftoppm
            out = adapter.convert(src, dst)
            self.assertEqual(out, dst)
            self.assertTrue(dst.exists())
            args = mock_run.call_args[0][0]
            self.assertIn("--", args)

    @patch("subprocess.run")
    @patch("shutil.which", return_value="/usr/bin/pdftoppm")
    def test_document_convert_pdf_multipage_zero_padded_and_collision(
        self,
        mock_which,
        mock_run,
    ) -> None:
        adapter = self.mod.DocumentAdapter()

        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_path = Path(tmpdir)
            src = tmp_path / "book.pdf"
            src.touch()
            dst = tmp_path / "book.png"
            pre_existing_p1 = tmp_path / "book-01.png"
            pre_existing_p1.write_bytes(b"old-page-1")

            def fake_pdftoppm(cmd, **kwargs):
                prefix = Path(cmd[-1])
                for page in range(1, 12):
                    Path(f"{prefix}-{page:02d}.png").write_bytes(f"p{page}".encode())
                return MagicMock(returncode=0)

            mock_run.side_effect = fake_pdftoppm
            out = adapter.convert(src, dst)
            self.assertTrue(out.exists())
            self.assertEqual(out, tmp_path / "book-01_1.png")
            self.assertEqual(pre_existing_p1.read_bytes(), b"old-page-1")
            self.assertTrue((tmp_path / "book-11.png").exists())
            self.assertFalse(dst.exists())

    @patch("subprocess.run")
    @patch("shutil.which", return_value="/usr/bin/pdftoppm")
    def test_document_convert_pdf_no_pages_error(self, mock_which, mock_run) -> None:
        mock_run.return_value = MagicMock(returncode=0)
        adapter = self.mod.DocumentAdapter()
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_path = Path(tmpdir)
            with self.assertRaises(self.mod.ConversionError):
                adapter.convert(tmp_path / "empty.pdf", tmp_path / "empty.png")

    @patch("subprocess.run")
    @patch("shutil.which", return_value="/usr/bin/libreoffice")
    def test_document_convert_doc_to_pdf(self, mock_which, mock_run) -> None:
        def fake_run(cmd, **kwargs):
            outdir = Path(cmd[cmd.index("--outdir") + 1])
            (outdir / "test.pdf").touch()
            return MagicMock(returncode=0)

        mock_run.side_effect = fake_run
        adapter = self.mod.DocumentAdapter()
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_path = Path(tmpdir)
            src = tmp_path / "test.docx"
            src.touch()
            dst = tmp_path / "test.pdf"

            out = adapter.convert(src, dst)
            self.assertEqual(out, dst)
            self.assertTrue(dst.exists())
            args = mock_run.call_args[0][0]
            self.assertEqual(args[0], "/usr/bin/libreoffice")
            self.assertTrue(any(a.startswith("-env:UserInstallation=file://") for a in args))
            self.assertIn("--headless", args)
            self.assertIn("--convert-to", args)
            self.assertIn("pdf", args)

    @patch("subprocess.run")
    @patch("shutil.which", return_value="/usr/bin/pandoc")
    def test_document_convert_md_to_docx(self, mock_which, mock_run) -> None:
        mock_run.return_value = MagicMock(returncode=0)
        adapter = self.mod.DocumentAdapter()
        src = Path("/tmp/test.md")
        dst = Path("/tmp/test.docx")

        out = adapter.convert(src, dst)
        self.assertEqual(out, dst)
        args = mock_run.call_args[0][0]
        self.assertEqual(args[0], "/usr/bin/pandoc")
        self.assertIn("-o", args)
        self.assertIn("--", args)

    @patch("subprocess.run")
    @patch("shutil.which", return_value="/usr/bin/pandoc")
    def test_document_convert_html_to_md_and_docx(self, mock_which, mock_run) -> None:
        mock_run.return_value = MagicMock(returncode=0)
        adapter = self.mod.DocumentAdapter()

        out_md = adapter.convert(Path("/tmp/page.html"), Path("/tmp/page.md"))
        self.assertEqual(out_md, Path("/tmp/page.md"))
        self.assertEqual(mock_run.call_args[0][0][0], "/usr/bin/pandoc")

        out_docx = adapter.convert(Path("/tmp/page.html"), Path("/tmp/page.docx"))
        self.assertEqual(out_docx, Path("/tmp/page.docx"))
        self.assertEqual(mock_run.call_args[0][0][0], "/usr/bin/pandoc")

    @patch("shutil.which", return_value=None)
    def test_document_convert_missing_tools(self, mock_which) -> None:
        adapter = self.mod.DocumentAdapter()

        with self.assertRaises(self.mod.MissingToolError) as ctx:
            adapter.convert(Path("/tmp/test.pdf"), Path("/tmp/test.png"))
        self.assertEqual(ctx.exception.tool_name, "poppler")

        with self.assertRaises(self.mod.MissingToolError) as ctx:
            adapter.convert(Path("/tmp/test.docx"), Path("/tmp/test.pdf"))
        self.assertIn("libreoffice", ctx.exception.tool_name)

        with self.assertRaises(self.mod.MissingToolError) as ctx:
            adapter.convert(Path("/tmp/test.md"), Path("/tmp/test.docx"))
        self.assertEqual(ctx.exception.tool_name, "pandoc")

    @patch("subprocess.run")
    @patch("shutil.which", return_value="/usr/bin/libreoffice")
    def test_document_convert_failure(self, mock_which, mock_run) -> None:
        mock_run.return_value = MagicMock(returncode=1, stderr="LibreOffice crash", stdout="")
        adapter = self.mod.DocumentAdapter()
        with self.assertRaises(self.mod.ConversionError) as ctx:
            adapter.convert(Path("/tmp/test.docx"), Path("/tmp/test.pdf"))
        self.assertIn("LibreOffice crash", str(ctx.exception))

    @patch("subprocess.run")
    @patch("shutil.which", return_value="/usr/bin/pdftoppm")
    def test_document_convert_pdf_to_jpeg_extension_normalization(
        self,
        mock_which,
        mock_run,
    ) -> None:
        adapter = self.mod.DocumentAdapter()

        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_path = Path(tmpdir)
            src = tmp_path / "document.pdf"
            src.touch()
            dst = tmp_path / "document.jpeg"

            def fake_pdftoppm(cmd, **kwargs):
                prefix = Path(cmd[-1])
                Path(f"{prefix}-1.jpg").write_bytes(b"jpg-data")
                return MagicMock(returncode=0)

            mock_run.side_effect = fake_pdftoppm
            out = adapter.convert(src, dst)
            self.assertEqual(out, dst)
            self.assertTrue(dst.exists())
            args = mock_run.call_args[0][0]
            self.assertIn("-jpeg", args)
            self.assertIn("-jpegopt", args)
            self.assertIn("quality=88", args)

    @patch("subprocess.run")
    @patch("shutil.which", return_value="/usr/bin/libreoffice")
    def test_document_convert_doc_to_pdf_collision_rename(self, mock_which, mock_run) -> None:
        adapter = self.mod.DocumentAdapter()

        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_path = Path(tmpdir)
            src = tmp_path / "document.docx"
            src.touch()
            dst = tmp_path / "document_1.pdf"
            pre_existing = tmp_path / "document.pdf"
            pre_existing.touch()

            def fake_run(cmd, **kwargs):
                outdir = Path(cmd[cmd.index("--outdir") + 1])
                (outdir / "document.pdf").touch()
                return MagicMock(returncode=0)

            mock_run.side_effect = fake_run

            out = adapter.convert(src, dst)
            self.assertEqual(out, dst)
            self.assertTrue(dst.exists())
            self.assertTrue(pre_existing.exists())

    @patch("subprocess.run")
    @patch("shutil.which")
    def test_document_convert_md_to_pdf_prioritizes_pandoc(self, mock_which, mock_run) -> None:
        mock_run.return_value = MagicMock(returncode=0)
        mock_which.side_effect = lambda tool: f"/usr/bin/{tool}"
        adapter = self.mod.DocumentAdapter()
        src = Path("/tmp/test.md")
        dst = Path("/tmp/test.pdf")

        out = adapter.convert(src, dst)
        self.assertEqual(out, dst)
        args = mock_run.call_args[0][0]
        self.assertEqual(args[0], "/usr/bin/pandoc")
        self.assertIn("-o", args)
        self.assertIn("--", args)

    @patch("subprocess.run")
    @patch("shutil.which")
    def test_document_convert_md_to_pdf_propagates_pandoc_error(
        self,
        mock_which,
        mock_run,
    ) -> None:
        def fake_which(tool: str) -> str | None:
            if tool in ("pandoc", "typst"):
                return f"/usr/bin/{tool}"
            return None

        mock_which.side_effect = fake_which
        mock_run.return_value = MagicMock(returncode=1, stderr="Typst syntax error", stdout="")
        adapter = self.mod.DocumentAdapter()

        with (
            self.assertLogs(self.mod.logger, level="WARNING") as log_ctx,
            self.assertRaises(self.mod.ConversionError) as ctx,
        ):
            adapter.convert(Path("/tmp/broken.md"), Path("/tmp/broken.pdf"))
        self.assertNotIsInstance(ctx.exception, self.mod.MissingToolError)
        self.assertIn("Typst syntax error", str(ctx.exception))
        self.assertTrue(any("Pandoc a echoue" in line for line in log_ctx.output))

    @patch("subprocess.run")
    @patch("shutil.which")
    def test_document_convert_md_to_pdf_fallback_libreoffice(self, mock_which, mock_run) -> None:
        def fake_run(cmd, **kwargs):
            outdir = Path(cmd[cmd.index("--outdir") + 1])
            (outdir / "test.pdf").touch()
            return MagicMock(returncode=0)

        mock_run.side_effect = fake_run
        mock_which.side_effect = lambda t: "/usr/bin/libreoffice" if t == "libreoffice" else None
        adapter = self.mod.DocumentAdapter()

        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_path = Path(tmpdir)
            src = tmp_path / "test.md"
            src.touch()
            dst = tmp_path / "test.pdf"

            out = adapter.convert(src, dst)
            self.assertEqual(out, dst)
            self.assertTrue(dst.exists())
            args = mock_run.call_args[0][0]
            self.assertEqual(args[0], "/usr/bin/libreoffice")
            self.assertIn("--headless", args)
            self.assertIn("--convert-to", args)
            self.assertIn("pdf", args)

    @patch("shutil.which", return_value=None)
    def test_document_convert_md_to_pdf_missing_all_tools(self, mock_which) -> None:
        adapter = self.mod.DocumentAdapter()
        with self.assertRaises(self.mod.MissingToolError) as ctx:
            adapter.convert(Path("/tmp/test.md"), Path("/tmp/test.pdf"))
        self.assertIn("libreoffice", ctx.exception.tool_name)

    @patch("subprocess.run")
    @patch("shutil.which")
    def test_document_convert_doc_to_pdf_no_output_produced(self, mock_which, mock_run) -> None:
        mock_which.side_effect = lambda t: "/usr/bin/libreoffice" if t == "libreoffice" else None
        mock_run.return_value = MagicMock(returncode=0)
        adapter = self.mod.DocumentAdapter()
        src = Path("/tmp/test.docx")
        dst = Path("/tmp/test.pdf")

        with self.assertRaises(self.mod.ConversionError) as ctx:
            adapter.convert(src, dst)
        self.assertIn("n'a produit aucun fichier PDF pour test.docx", str(ctx.exception))

    @patch("subprocess.run")
    @patch("shutil.which")
    def test_document_convert_doc_to_pdf_globbed_output(self, mock_which, mock_run) -> None:
        mock_which.side_effect = lambda t: "/usr/bin/libreoffice" if t == "libreoffice" else None
        with tempfile.TemporaryDirectory() as tmpdir:
            src = Path(tmpdir) / "document.docx"
            src.touch()
            dst = Path(tmpdir) / "target.pdf"

            def fake_run(cmd, **kwargs):
                outdir = Path(cmd[cmd.index("--outdir") + 1])
                (outdir / "custom_generated.pdf").touch()
                return MagicMock(returncode=0)

            mock_run.side_effect = fake_run
            adapter = self.mod.DocumentAdapter()
            out = adapter.convert(src, dst)
            self.assertEqual(out, dst)
            self.assertTrue(dst.exists())

    @patch("subprocess.run")
    @patch("shutil.which")
    def test_document_convert_soffice_fallback(self, mock_which, mock_run) -> None:
        mock_which.side_effect = lambda t: "/usr/bin/soffice" if t == "soffice" else None
        with tempfile.TemporaryDirectory() as tmpdir:
            src = Path(tmpdir) / "test.docx"
            src.touch()
            dst = Path(tmpdir) / "test.pdf"

            def fake_run(cmd, **kwargs):
                outdir = Path(cmd[cmd.index("--outdir") + 1])
                (outdir / "test.pdf").touch()
                return MagicMock(returncode=0)

            mock_run.side_effect = fake_run
            adapter = self.mod.DocumentAdapter()
            out = adapter.convert(src, dst)
            self.assertEqual(out, dst)
            args = mock_run.call_args[0][0]
            self.assertEqual(args[0], "/usr/bin/soffice")
            self.assertIn("--headless", args)

    @patch("subprocess.run")
    @patch("shutil.which")
    def test_document_convert_openoffice_fallback(self, mock_which, mock_run) -> None:
        mock_which.side_effect = lambda t: "/usr/bin/openoffice" if t == "openoffice" else None
        with tempfile.TemporaryDirectory() as tmpdir:
            src = Path(tmpdir) / "test.odt"
            src.touch()
            dst = Path(tmpdir) / "test.pdf"

            def fake_run(cmd, **kwargs):
                outdir = Path(cmd[cmd.index("--outdir") + 1])
                (outdir / "test.pdf").touch()
                return MagicMock(returncode=0)

            mock_run.side_effect = fake_run
            adapter = self.mod.DocumentAdapter()
            out = adapter.convert(src, dst)
            self.assertEqual(out, dst)
            args = mock_run.call_args[0][0]
            self.assertEqual(args[0], "/usr/bin/openoffice")
            self.assertIn("--headless", args)

    @patch("subprocess.run")
    @patch("shutil.which")
    def test_pandoc_md_to_html(self, mock_which, mock_run) -> None:
        mock_which.side_effect = lambda t: "/usr/bin/pandoc" if t == "pandoc" else None
        mock_run.return_value = MagicMock(returncode=0)
        adapter = self.mod.DocumentAdapter()
        src = Path("/tmp/doc.md")
        dst = Path("/tmp/doc.html")
        out = adapter.convert(src, dst)
        self.assertEqual(out, dst)
        args = mock_run.call_args[0][0]
        self.assertEqual(args[0], "/usr/bin/pandoc")
        self.assertIn("-s", args)

    @patch("subprocess.run")
    @patch("shutil.which")
    def test_pandoc_docx_to_md(self, mock_which, mock_run) -> None:
        mock_which.side_effect = lambda t: "/usr/bin/pandoc" if t == "pandoc" else None
        mock_run.return_value = MagicMock(returncode=0)
        adapter = self.mod.DocumentAdapter()
        src = Path("/tmp/doc.docx")
        dst = Path("/tmp/doc.md")
        out = adapter.convert(src, dst)
        self.assertEqual(out, dst)
        args = mock_run.call_args[0][0]
        self.assertEqual(args[0], "/usr/bin/pandoc")
        self.assertNotIn("-s", args)

    @patch("subprocess.run")
    @patch("shutil.which", return_value="/usr/bin/pdftoppm")
    def test_document_convert_pdf_to_tiff(self, mock_which, mock_run) -> None:
        adapter = self.mod.DocumentAdapter()
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_path = Path(tmpdir)
            src = tmp_path / "doc.pdf"
            src.touch()
            dst = tmp_path / "doc.tiff"

            def fake_pdftoppm(cmd, **kwargs):
                prefix = Path(cmd[-1])
                Path(f"{prefix}-1.tif").write_bytes(b"tiff-data")
                return MagicMock(returncode=0)

            mock_run.side_effect = fake_pdftoppm
            out = adapter.convert(src, dst)
            self.assertEqual(out, dst)
            self.assertTrue(dst.exists())
            self.assertIn("-tiff", mock_run.call_args[0][0])

    @patch("shutil.which", return_value=None)
    def test_document_convert_epub_to_pdf_missing_pandoc(self, mock_which) -> None:
        adapter = self.mod.DocumentAdapter()
        with self.assertRaises(self.mod.MissingToolError) as ctx:
            adapter.convert(Path("/tmp/book.epub"), Path("/tmp/book.pdf"))
        self.assertIn("pandoc", ctx.exception.tool_name)


if __name__ == "__main__":
    unittest.main()
