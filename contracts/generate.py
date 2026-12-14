"""Export the six live FastAPI OpenAPI contracts for review and CI diffs."""
import json
from pathlib import Path

from services import auth, bank, exam, grading, notifications, reports

destination = Path(__file__).parent
for name, module in (("auth", auth), ("bank", bank), ("exam", exam),
                     ("grading", grading), ("notifications", notifications), ("reports", reports)):
    (destination/f"{name}.openapi.json").write_text(json.dumps(module.app.openapi(), indent=2)+"\n")
    print(name, len(module.app.routes), "routes")
