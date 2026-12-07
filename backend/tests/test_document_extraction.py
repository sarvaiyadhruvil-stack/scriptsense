import pytest

from app.services.document_extraction import ExtractionError, extract


def test_txt_utf8_and_cp1252(tmp_path):
    p = tmp_path / "a.txt"
    p.write_bytes("café résumé".encode("utf-8"))
    assert extract(str(p), "txt").text == "café résumé"
    p.write_bytes(b"it\x92s")
    doc = extract(str(p), "txt")
    assert doc.text == "it’s" and doc.method == "txt:cp1252"


def test_docx_paragraphs(tmp_path):
    import docx

    d = docx.Document()
    d.add_paragraph("First paragraph here.")
    d.add_paragraph("")
    d.add_paragraph("Second paragraph here.")
    p = tmp_path / "a.docx"
    d.save(p)
    doc = extract(str(p), "docx")
    assert doc.text == "First paragraph here.\n\nSecond paragraph here."
    assert doc.page_starts == [0]


def test_pdf_page_offsets(tmp_path):
    from reportlab.pdfgen import canvas

    p = tmp_path / "a.pdf"
    c = canvas.Canvas(str(p))
    c.drawString(72, 720, "Page one text about rivers and bridges.")
    c.showPage()
    c.drawString(72, 720, "Page two text about deserts and glaciers.")
    c.save()
    doc = extract(str(p), "pdf")
    assert len(doc.page_starts) == 2
    assert doc.text[doc.page_starts[1]:].startswith("Page two")
    assert doc.text[:doc.page_starts[1]].strip().endswith("bridges.")


def test_unsupported(tmp_path):
    with pytest.raises(ExtractionError):
        extract(str(tmp_path / "x.exe"), "exe")
