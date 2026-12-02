"""Write the Quarto research page (index.qmd) from the shared research narrative.

Run from the repository root, then render the site:

    python scripts/build_quarto_page.py
    quarto preview                 # local check
    quarto publish gh-pages        # publish to GitHub Pages

The narrative, figure captions and references live in scripts/report_content.py,
so the website, notebook and Word report stay consistent. The rendered site is
written to _site/ (not committed) and published from the gh-pages branch.
"""
from pathlib import Path
import json
import re
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from report_content import ROOT, OUT, TITLE, SUBTITLE, AUTHOR, REPO, SITE, get_sections, REFERENCES  # noqa: E402

sys.path.insert(0, str(ROOT))
from transfer_explorer import build_explorer  # noqa: E402
from transfer_timeline import build_timeline  # noqa: E402

INCLUDES = ROOT / '_includes'
summary = json.loads((OUT / 'before_after_summary.json').read_text())

FIGURE_IDS = {
    'closure_evidence_map.png': 'fig-evidence-map',
    'transfer_timeline.png': 'fig-timeline',
    'transfer_destination_map.png': 'fig-destinations',
    'before_after_walking_map.png': 'fig-walking-map',
    'walking_change_tract_map.png': 'fig-change-map',
    'before_after_comparison.png': 'fig-paired',
    'walking_thresholds.png': 'fig-thresholds',
    'transfer_by_location.png': 'fig-by-location',
    'before_after_equity.png': 'fig-equity',
    'before_after_emissions.png': 'fig-emissions',
}
TABLE_IDS = ['tbl-periods', 'tbl-corroboration', 'tbl-access', 'tbl-neighborhoods']


def cite(text):
    """Turn numbered citations such as [11, 19–23] into links to the reference list."""
    def link(number):
        return f'[{number}](#ref-{number}){{.cite}}'

    def replace(match):
        parts = []
        for token in match.group(1).split(','):
            token = token.strip()
            if '–' in token:
                start, end = token.split('–')
                parts.append(f'{link(start)}–{link(end)}')
            else:
                parts.append(link(token))
        return '\\[' + ', '.join(parts) + '\\]'
    return re.sub(r'\[(\d+(?:\s*[,–]\s*\d+)*)\]', replace, text)


def strip_label(caption, word):
    return re.sub(rf'^{word} \d+\.\s*', '', caption)


def raw_html(name, html, script=''):
    INCLUDES.mkdir(exist_ok=True)
    body = html + (f'\n<script>\n{script}\n</script>' if script else '')
    (INCLUDES / f'{name}.md').write_text('```{=html}\n' + body + '\n```\n')
    return '{{< include _includes/' + name + '.md >}}'


def calculator():
    km = summary['weighted_drive_delta_roundtrip_km']
    default = summary['conditional_kg_per_1000_at_half_car']
    html = (ROOT / 'scripts/calculator.html').read_text().replace('DEFAULT_CO2', f'{default:.2f}')
    script = ("(()=>{const fields=['car','additional','trips'].map(id=>document.getElementById(id));"
              "const update=()=>{const [car,additional,trips]=fields.map(e=>Number(e.value));"
              "const output=document.getElementById('co2');"
              "if(!Number.isFinite(trips)||trips<0||trips>1000000||fields[2].value===''){output.textContent='Enter 0–1,000,000 trips';return;}"
              f"const kg=trips*{km}*car*additional*400/1.609344/1000;"
              "output.textContent=kg.toLocaleString(undefined,{minimumFractionDigits:2,maximumFractionDigits:2})+' kg CO₂';};"
              "fields.forEach(e=>e.addEventListener('input',update));update();})();")
    return raw_html('emissions_calculator', html, script)


def block(b, counters):
    kind = b['type']
    if kind == 'p':
        return cite(b['text'])
    if kind == 'h3':
        return '### ' + b['text']
    if kind == 'list':
        return '\n'.join(f'{i}. {cite(x)}' for i, x in enumerate(b['items'], 1))
    if kind == 'table':
        rows = ['| ' + ' | '.join(b['headers']) + ' |', '|' + '|'.join([':---'] * len(b['headers'])) + '|']
        rows += ['| ' + ' | '.join(str(x) for x in row) + ' |' for row in b['rows']]
        identifier = TABLE_IDS[counters['table']]
        counters['table'] += 1
        rows.append('')
        rows.append(f': {strip_label(b["caption"], "Table")} {{#{identifier} .striped}}')
        return '\n'.join(rows)
    if kind == 'figure':
        caption = cite(strip_label(b['caption'], 'Figure'))
        alt = b['alt'].replace('"', "'")
        text = (f'![{caption}](outputs/public/{b["file"]}){{#{FIGURE_IDS[b["file"]]} '
                f'fig-alt="{alt}" .column-body-outset}}')
        if b['file'] == 'transfer_timeline.png':
            text += '\n\n' + raw_html('timeline_records', *build_timeline())
        return text
    raise ValueError(kind)


def yaml_block(text, indent=2):
    pad = ' ' * indent
    return '\n'.join(pad + line for line in text.splitlines())


def main():
    sections = get_sections()
    abstract = next(s for s in sections if s['id'] == 'abstract')
    abstract_text = '\n\n'.join(b['text'] for b in abstract['blocks'])
    counters = {'table': 0}
    body = []
    for sec in sections:
        if sec['id'] == 'abstract':
            continue
        parts = [f'## {sec["title"]} {{#{sec["id"]}}}']
        parts += [block(b, counters) for b in sec['blocks']]
        if sec['id'] == 'results':
            parts.append(raw_html('transfer_explorer', *build_explorer()))
        if sec['id'] == 'travel':
            parts.append(calculator())
        body.append('\n\n'.join(parts))

    references = '\n'.join(
        f'<li id="ref-{i}">{label} <a href="{url}">Source</a></li>'
        for i, (label, url) in enumerate(REFERENCES, 1))

    front = f'''---
title: "{TITLE}"
subtitle: "{SUBTITLE}"
author:
  - name:
      given: "Emmanuel Amissah"
      family: "Sampson"
    affiliations:
      - name: "Stuart Weitzman School of Design, University of Pennsylvania"
        city: Philadelphia
        state: PA
date: 2026-11-16
date-format: "D MMMM YYYY"
abstract: |
{yaml_block(abstract_text)}
keywords:
  - pharmacy access
  - retail closures
  - network accessibility
  - spatial difference in differences
  - Philadelphia
citation:
  type: report
  publisher: University of Pennsylvania
  url: {SITE}
google-scholar: true
---
'''
    highlights = f'''::: {{.highlights}}
::: {{}}
[41 locations]{{.stat}}
[Selected historical evidence across 2023–2025]{{.label}}
:::
::: {{}}
[{summary['weighted_walk_before_minutes']:.1f} → {summary['weighted_walk_after_minutes']:.1f} min]{{.stat}}
[Modeled one-way walking time before and after designated 2025 transfers]{{.label}}
:::
::: {{}}
[{summary['tracts']} tract origins]{{.stat}}
[Fixed population weights; calculated access, not observed travel behaviour]{{.label}}
:::
:::
'''
    records = f'''## References {{#references .appendix .unnumbered}}

Numbers in the text refer to these sources. Source details were checked on 16 November 2026. Additional data and software references appear in the [repository source notes]({REPO}/blob/main/docs/references.md).

```{{=html}}
<ol class="reference-list">
{references}
</ol>
```

## Research records and downloads {{#records .appendix .unnumbered}}

The website and the academic Word report present the same ten figures. Start with notebook 04 for the executed historical evidence and before-and-after route analysis. The earlier inventory-removal exercise remains a separate supplement, and the mobility notebook states which observed inputs are still needed for causal estimates.

::: {{.downloads}}
[**Word report**[Editable academic report]{{}}](outputs/public/Pharmacy_Access_Research_Report.docx)
[**PDF report**[Formatted for reading and submission]{{}}](outputs/public/Pharmacy_Access_Project_Brief.pdf)
[**Code and data**[Repository, notebooks and release]{{}}]({REPO})
:::

**Notebooks.** [Main executed notebook: historical evidence and before/after access]({REPO}/blob/main/notebooks/04_before_after_transfer_access.ipynb) · [Supplementary inventory-removal notebook]({REPO}/blob/main/notebooks/01_public_data_pilot.ipynb) · [Mobility and event-study notebook]({REPO}/blob/main/notebooks/02_mobility_event_study.ipynb) · [Court records and inventory audit]({REPO}/blob/main/notebooks/03_closure_evidence_audit.ipynb)

**Methods and data.** [Before-and-after methods]({REPO}/blob/main/docs/before_after_methods.md) · [2023–2025 evidence ledger]({REPO}/blob/main/data/processed/historical_evidence_2023_2025.csv) · [Transfer corroboration]({REPO}/blob/main/data/processed/transfer_corroboration_2025.csv) · [Research protocol]({REPO}/blob/main/docs/research_protocol.md) · [Data sources and checksums]({REPO}/blob/main/data/source_manifest.json) · [Data dictionary]({REPO}/blob/main/docs/data_dictionary.md) · [Reproducible project package]({REPO}/releases/latest)

The release package contains cached public analytical inputs and historical street graphs. Restricted mobility data are not included. Maps use Census boundaries and pharmacy coordinates; routes use © OpenStreetMap contributors, ODbL 1.0, via Geofabrik.
'''
    page = front + '\n' + highlights + '\n' + '\n\n'.join(body) + '\n\n' + records
    (ROOT / 'index.qmd').write_text(page)
    print('Wrote index.qmd and', len(list(INCLUDES.glob('*.md'))), 'interactive includes')


if __name__ == '__main__':
    main()
