from services import reports


def test_export_contract_describes_only_pdf():
    operation = reports.app.openapi()["paths"]["/export.pdf"]["get"]
    assert operation["responses"]["200"]["content"] == {
        "application/pdf": {"schema": {"type": "string", "format": "binary"}}
    }
