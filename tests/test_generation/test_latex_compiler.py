"""Tests for the LaTeX compiler and LaTeX escaping."""

from pathlib import Path
from unittest.mock import patch

import pytest

from src.generation.latex_compiler import LatexCompilationError, LatexCompiler
from src.generation.resume_tailor import ResumeTailor


class TestLatexCompilerCompile:
    """Tests for LatexCompiler.compile()."""

    def test_compile_writes_tex_file_to_disk(self, tmp_path: Path):
        """compile() should write the .tex content to the specified output path."""
        compiler = LatexCompiler(compiler="tectonic")
        tex_content = r"\documentclass{article}\begin{document}Hello\end{document}"
        output_path = tmp_path / "resume.tex"

        # Mock subprocess so we don't need tectonic installed,
        # and also create a fake PDF so the validation passes.
        with patch("src.generation.latex_compiler.subprocess.run") as mock_run:
            mock_run.return_value.returncode = 0
            mock_run.return_value.stderr = ""
            # Create a fake PDF file so the post-compile check passes
            pdf_path = output_path.with_suffix(".pdf")
            pdf_path.write_bytes(b"%PDF-1.4 fake content")

            result = compiler.compile(tex_content, output_path)

        # The .tex file should exist with the content we provided
        assert output_path.exists()
        assert output_path.read_text(encoding="utf-8") == tex_content
        assert result == pdf_path

    def test_compile_creates_parent_directories(self, tmp_path: Path):
        """compile() should create intermediate directories if they don't exist."""
        compiler = LatexCompiler()
        tex_content = r"\documentclass{article}\begin{document}Test\end{document}"
        output_path = tmp_path / "nested" / "deep" / "resume.tex"

        with patch("src.generation.latex_compiler.subprocess.run") as mock_run:
            mock_run.return_value.returncode = 0
            pdf_path = output_path.with_suffix(".pdf")
            output_path.parent.mkdir(parents=True, exist_ok=True)
            pdf_path.write_bytes(b"%PDF-1.4 fake")

            compiler.compile(tex_content, output_path)

        assert output_path.parent.exists()
        assert output_path.exists()

    def test_compile_raises_when_tectonic_missing(self, tmp_path: Path):
        """compile() should raise LatexCompilationError when tectonic is not installed."""
        compiler = LatexCompiler(compiler="tectonic")
        tex_content = r"\documentclass{article}\begin{document}Test\end{document}"
        output_path = tmp_path / "resume.tex"

        with patch(
            "src.generation.latex_compiler.subprocess.run",
            side_effect=FileNotFoundError("tectonic not found"),
        ):
            with pytest.raises(LatexCompilationError, match="tectonic not found"):
                compiler.compile(tex_content, output_path)

    def test_compile_raises_on_nonzero_exit_code(self, tmp_path: Path):
        """compile() should raise LatexCompilationError when the compiler exits non-zero."""
        compiler = LatexCompiler(compiler="tectonic")
        tex_content = r"\documentclass{article}\begin{document}Test\end{document}"
        output_path = tmp_path / "resume.tex"

        with patch("src.generation.latex_compiler.subprocess.run") as mock_run:
            mock_run.return_value.returncode = 1
            mock_run.return_value.stderr = "! LaTeX Error: File not found."

            with pytest.raises(LatexCompilationError, match="tectonic failed"):
                compiler.compile(tex_content, output_path)

    def test_compile_raises_when_pdf_missing(self, tmp_path: Path):
        """compile() should raise LatexCompilationError if the PDF was not generated."""
        compiler = LatexCompiler(compiler="tectonic")
        tex_content = r"\documentclass{article}\begin{document}Test\end{document}"
        output_path = tmp_path / "resume.tex"

        with patch("src.generation.latex_compiler.subprocess.run") as mock_run:
            mock_run.return_value.returncode = 0
            mock_run.return_value.stderr = ""
            # Deliberately do NOT create the PDF file

            with pytest.raises(LatexCompilationError, match="PDF not generated"):
                compiler.compile(tex_content, output_path)

    def test_compile_raises_when_pdf_empty(self, tmp_path: Path):
        """compile() should raise LatexCompilationError if the PDF is zero bytes."""
        compiler = LatexCompiler(compiler="tectonic")
        tex_content = r"\documentclass{article}\begin{document}Test\end{document}"
        output_path = tmp_path / "resume.tex"

        with patch("src.generation.latex_compiler.subprocess.run") as mock_run:
            mock_run.return_value.returncode = 0
            mock_run.return_value.stderr = ""
            # Create an empty PDF
            pdf_path = output_path.with_suffix(".pdf")
            output_path.parent.mkdir(parents=True, exist_ok=True)
            pdf_path.write_bytes(b"")

            with pytest.raises(LatexCompilationError, match="PDF is empty"):
                compiler.compile(tex_content, output_path)

    def test_compile_latexmk_fallback(self, tmp_path: Path):
        """compile() should use latexmk when configured as the compiler."""
        compiler = LatexCompiler(compiler="latexmk")
        tex_content = r"\documentclass{article}\begin{document}Test\end{document}"
        output_path = tmp_path / "resume.tex"

        with patch("src.generation.latex_compiler.subprocess.run") as mock_run:
            mock_run.return_value.returncode = 0
            mock_run.return_value.stderr = ""
            pdf_path = output_path.with_suffix(".pdf")
            pdf_path.write_bytes(b"%PDF-1.4 fake")

            compiler.compile(tex_content, output_path)

        # Verify latexmk was called (not tectonic)
        call_args = mock_run.call_args[0][0]
        assert call_args[0] == "latexmk"


class TestLatexEscape:
    """Tests for ResumeTailor._latex_escape()."""

    def _escape(self, text: str) -> str:
        """Helper to call _latex_escape without full ResumeTailor initialization."""
        # _latex_escape is a pure-text method, call it on the class directly
        return ResumeTailor._latex_escape(None, text)  # type: ignore[arg-type]

    def test_em_dash_removed(self):
        """Em dashes (U+2014) should be replaced with ', '."""
        result = self._escape("first\u2014second")
        assert "\u2014" not in result
        assert "first, second" == result

    def test_en_dash_replaced(self):
        """En dashes (U+2013) should be replaced with a hyphen."""
        result = self._escape("2020\u20132025")
        assert "\u2013" not in result
        assert "2020-2025" == result

    def test_ampersand_escaped(self):
        result = self._escape("R&D")
        assert result == "R\\&D"

    def test_percent_escaped(self):
        result = self._escape("100% complete")
        assert result == "100\\% complete"

    def test_dollar_escaped(self):
        result = self._escape("costs $50")
        assert result == "costs \\$50"

    def test_hash_escaped(self):
        result = self._escape("item #1")
        assert result == "item \\#1"

    def test_underscore_escaped(self):
        result = self._escape("file_name")
        assert result == "file\\_name"

    def test_multiple_special_chars(self):
        """All special characters should be escaped in a single pass."""
        result = self._escape("R&D costs $50 \u2014 100% of budget #1_priority")
        assert "\\&" in result
        assert "\\$" in result
        assert "\\%" in result
        assert "\\#" in result
        assert "\\_" in result
        assert "\u2014" not in result
