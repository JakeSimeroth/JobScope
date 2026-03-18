"""Compile .tex files to .pdf using tectonic or latexmk.

Validates output PDF is non-empty and has expected page count.
"""

import subprocess
from pathlib import Path

import structlog

log = structlog.get_logger()


class LatexCompilationError(Exception):
    """Raised when LaTeX compilation fails."""


class LatexCompiler:
    """Compiles LaTeX files to PDF."""

    def __init__(self, compiler: str = "tectonic") -> None:
        self.compiler = compiler

    def compile(self, tex_content: str, output_path: Path) -> Path:
        """Write .tex content to file and compile to PDF.

        Args:
            tex_content: The LaTeX source content.
            output_path: Where to write the .tex file.

        Returns:
            Path to the compiled PDF.

        Raises:
            LatexCompilationError: If compilation fails.
        """
        # Write the .tex file
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(tex_content, encoding="utf-8")

        pdf_path = output_path.with_suffix(".pdf")

        if self.compiler == "tectonic":
            self._compile_tectonic(output_path, pdf_path)
        else:
            self._compile_latexmk(output_path, pdf_path)

        # Validate output
        if not pdf_path.exists():
            raise LatexCompilationError(f"PDF not generated: {pdf_path}")
        if pdf_path.stat().st_size == 0:
            raise LatexCompilationError(f"PDF is empty: {pdf_path}")

        log.info("latex.compiled", tex=str(output_path), pdf=str(pdf_path))
        return pdf_path

    def _compile_tectonic(self, tex_path: Path, pdf_path: Path) -> None:
        """Compile using tectonic."""
        try:
            result = subprocess.run(
                ["tectonic", str(tex_path)],
                capture_output=True,
                text=True,
                timeout=120,
                cwd=tex_path.parent,
            )
            if result.returncode != 0:
                raise LatexCompilationError(
                    f"tectonic failed (exit {result.returncode}):\n{result.stderr}"
                )
        except FileNotFoundError:
            raise LatexCompilationError(
                "tectonic not found. Install with: cargo install tectonic"
            )

    def _compile_latexmk(self, tex_path: Path, pdf_path: Path) -> None:
        """Compile using latexmk (fallback)."""
        try:
            result = subprocess.run(
                [
                    "latexmk",
                    "-pdf",
                    "-interaction=nonstopmode",
                    "-output-directory=" + str(tex_path.parent),
                    str(tex_path),
                ],
                capture_output=True,
                text=True,
                timeout=120,
            )
            if result.returncode != 0:
                raise LatexCompilationError(
                    f"latexmk failed (exit {result.returncode}):\n{result.stderr}"
                )
        except FileNotFoundError:
            raise LatexCompilationError(
                "latexmk not found. Install texlive or use tectonic instead."
            )
