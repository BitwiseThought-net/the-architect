"""
Every loader in loaders/ follows the same shape: check the file exists,
check the target framework's Knowledge class exposes the expected source
type, and build a source object tagged with {"source": <filename>, "type":
<ext>}. Rather than hand-writing near-identical test functions per file, we
drive the whole set from one parametrized table.
"""
from pathlib import Path

import pytest

from loaders import (
    csv as csv_loader,
    docx as docx_loader,
    html as html_loader,
    jpg as jpg_loader,
    js as js_loader,
    json as json_loader,
    log as log_loader,
    md as md_loader,
    ods as ods_loader,
    pdf as pdf_loader,
    png as png_loader,
    pptx as pptx_loader,
    py as py_loader,
    soap as soap_loader,
    tex as tex_loader,
    tsv as tsv_loader,
    txt as txt_loader,
    xlsx as xlsx_loader,
    xml as xml_loader,
    yaml as yaml_loader,
)

# (loader module, filename to create, expected Knowledge attribute name, expected "type" tag)
LOADER_SPECS = [
    (csv_loader, "data.csv", "CSV", "csv"),
    (docx_loader, "report.docx", "Docling", "docx"),
    (html_loader, "page.html", "Docling", "html"),
    (jpg_loader, "photo.jpg", "Docling", "jpg"),
    (js_loader, "script.js", "TextFile", "js"),
    (json_loader, "data.json", "JSON", "json"),
    (log_loader, "app.log", "TextFile", "log"),
    (md_loader, "readme.md", "TextFile", "md"),
    (ods_loader, "sheet.ods", "Excel", "ods"),
    (pdf_loader, "paper.pdf", "Docling", "pdf"),
    (png_loader, "image.png", "Docling", "png"),
    (pptx_loader, "deck.pptx", "Docling", "pptx"),
    (py_loader, "script.py", "TextFile", "py"),
    (soap_loader, "request.soap", "TextFile", "soap"),
    (tex_loader, "paper.tex", "TextFile", "tex"),
    (tsv_loader, "data.tsv", "TextFile", "tsv"),
    (txt_loader, "notes.txt", "TextFile", "txt"),
    (xlsx_loader, "sheet.xlsx", "Excel", "xlsx"),
    (xml_loader, "data.xml", "TextFile", "xml"),
    (yaml_loader, "config.yaml", "TextFile", "yaml"),
]


@pytest.mark.parametrize("loader_module,filename,attr_name,type_tag", LOADER_SPECS)
def test_returns_none_when_file_missing(isolated_cwd, loader_module, filename, attr_name, type_tag):
    assert loader_module.get_source(filename) is None


@pytest.mark.parametrize("loader_module,filename,attr_name,type_tag", LOADER_SPECS)
def test_returns_source_with_correct_type_tag(isolated_cwd, loader_module, filename, attr_name, type_tag):
    f = isolated_cwd / filename
    f.write_text("content")
    source = loader_module.get_source(str(f))
    assert source is not None
    assert source.file_paths == [Path(f)]
    assert source.metadata == {"source": filename, "type": type_tag}


@pytest.mark.parametrize("loader_module,filename,attr_name,type_tag", LOADER_SPECS)
def test_returns_none_when_framework_lacks_expected_source_type(
    isolated_cwd, monkeypatch, loader_module, filename, attr_name, type_tag
):
    """
    Simulates a framework whose Knowledge factory doesn't support this
    source type (e.g. an ai_layer/*.py adapter that only implements a
    subset of source types). Patching the loader module's own imported
    `Knowledge` reference - rather than the shared fake in conftest --
    keeps each test isolated and pins down exactly which attribute each
    loader checks.
    """
    f = isolated_cwd / filename
    f.write_text("content")

    class EmptyKnowledge:
        pass  # deliberately has none of CSV/Docling/JSON/Excel/TextFile/XML

    monkeypatch.setattr(loader_module, "Knowledge", EmptyKnowledge)
    assert loader_module.get_source(str(f)) is None


@pytest.mark.parametrize("loader_module,filename,attr_name,type_tag", LOADER_SPECS)
def test_uses_the_expected_source_class(
    isolated_cwd, monkeypatch, loader_module, filename, attr_name, type_tag
):
    f = isolated_cwd / filename
    f.write_text("content")
    only_expected = type("OnlyExpected", (), {attr_name: staticmethod(lambda **kw: attr_name)})
    monkeypatch.setattr(loader_module, "Knowledge", only_expected)
    assert loader_module.get_source(str(f)) == attr_name
