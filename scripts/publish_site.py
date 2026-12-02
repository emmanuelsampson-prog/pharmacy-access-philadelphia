"""Render the Quarto research page and place it where GitHub Pages serves it.

GitHub Pages serves this repository from the root of the main branch, so the
rendered page (index.html, site_libs/ and search files) is copied there after
Quarto renders into _site/. Figures, reports and data are already in place at
the same relative paths, so they are not copied.

    python scripts/publish_site.py
    git add index.html site_libs search.json sitemap.xml robots.txt
    git commit -m "Update research website" && git push
"""
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / '_site'

subprocess.run([sys.executable, str(ROOT / 'scripts/build_quarto_page.py')], check=True, cwd=ROOT)
subprocess.run(['quarto', 'render'], check=True, cwd=ROOT)
for name in ['index.html', 'search.json', 'sitemap.xml', 'robots.txt']:
    shutil.copyfile(SITE / name, ROOT / name)
if (ROOT / 'site_libs').exists():
    shutil.rmtree(ROOT / 'site_libs')
shutil.copytree(SITE / 'site_libs', ROOT / 'site_libs')
(ROOT / '.nojekyll').touch()
print('Website ready at the repository root; commit and push to publish.')
