import pathlib

import rendercv


def test_fontawesome_icons_are_pdf_artifacts() -> None:
    package = (
        pathlib.Path(rendercv.__file__).parent
        / "renderer"
        / "rendercv_typst"
        / "lib.typ"
    ).read_text(encoding="utf-8")

    assert (
        'let ext-icon-content = pdf.artifact(fa-icon("external-link", size: 0.65em))'
        in package
    )
    assert (
        "#pdf.artifact(fa-icon(icon-name, size: 0.9em)) #h(0.05cm) #box[#body]"
        in package
    )
    assert package.count("pdf.artifact(fa-icon(") == 2
