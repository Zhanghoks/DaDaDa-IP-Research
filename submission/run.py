"""Rebuild the study and manuscript with the active Python environment."""

import argparse
import hashlib
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
EMPIRICAL = ROOT / "empirical"
SCRIPTS = EMPIRICAL / "scripts"
MANUSCRIPT = ROOT / "manuscript"


def verify_design():
    for line in (EMPIRICAL / "design.sha256").read_text().splitlines():
        expected, name = line.split()
        actual = hashlib.sha256((ROOT / name).read_bytes()).hexdigest()
        if actual != expected:
            raise RuntimeError(f"Analysis input changed: {name}. Review the frozen design before updating its digest.")


def run_script(name):
    subprocess.run([sys.executable, str(SCRIPTS / f"{name}.py")], cwd=ROOT, check=True)


def build_pdf():
    build = MANUSCRIPT / "build"
    build.mkdir(exist_ok=True)
    if shutil.which("latexmk"):
        command = ["latexmk", "-xelatex", "-interaction=nonstopmode", "-halt-on-error",
                   "-synctex=1", "-outdir=build", "main.tex"]
        subprocess.run(command, cwd=MANUSCRIPT, check=True)
    else:
        command = ["xelatex", "-interaction=nonstopmode", "-halt-on-error",
                   "-synctex=1", "-output-directory=build", "main.tex"]
        for _ in range(2):
            subprocess.run(command, cwd=MANUSCRIPT, check=True)
    shutil.copyfile(build / "main.pdf", MANUSCRIPT / "paper.pdf")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--analysis-only", action="store_true", help="Rebuild the empirical notebook, CSVs, figures and Markdown.")
    modes.add_argument("--render-only", action="store_true", help="Regenerate the manuscript from existing empirical results.")
    args = parser.parse_args()
    if not args.render_only:
        verify_design()
        run_script("notebook")
    if not args.analysis_only:
        run_script("compose")
        run_script("render_latex")
        run_script("render_docx")
        build_pdf()
        run_script("validate")


if __name__ == "__main__":
    main()
