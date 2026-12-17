"""Prepare a separate, local Vercel Flask project. This script never deploys."""

import json
import shutil
from pathlib import Path
from tempfile import mkdtemp


ROOT = Path(__file__).resolve().parents[1]
RUNTIME_FILES = (
    "advisor_analysis.py",
    "advisor_guides.py",
    "advisor_presentation.py",
    "api.py",
    "chat_history.py",
    "chatbot_datasets.py",
    "chatbot.py",
    "data_contract.py",
    "demo_access.py",
    "gemini_service.py",
    "history_export.py",
    "model_siklus.py",
    "operations.py",
    "schemas.py",
    "dashboard/dash/config.py",
    "dashboard/dash/model_siklus.py",
    "dashboard/dash/data/dataset_dummy_harian.csv",
    "dashboard/dash/data/dataset_dummy_siklus3hari.csv",
    "dashboard/dash/data/dataset_harian_bersih.csv",
    "dashboard/dash/data/pembelian_bersih.csv",
    "dashboard/dash/models/loss_harian.joblib",
    "dashboard/dash/models/model_hari1.joblib",
    "dashboard/dash/models/model_hari2.joblib",
    "dashboard/dash/models/model_hari3.joblib",
)

# The deployed DS artifacts contain only scikit-learn estimators.
# Keep training dependencies in requirements_model.txt for the existing project.
REQUIREMENTS = """Flask==3.1.3
psycopg2-binary>=2.9,<3
pydantic>=2.10,<3
python-dotenv>=1,<2
waitress==3.0.2
openpyxl>=3.1,<4
tzdata
google-genai==2.34.0
scikit-learn==1.6.1
pandas==2.2.3
numpy==2.4.6
scipy==1.18.1
joblib==1.6.0
"""
ENTRY_POINT = """import os

# This entry point is only for the public-facing reviewer demo.
os.environ["APM_DEMO_MODE"] = "1"

from api import app
"""


def main():
    missing = [name for name in RUNTIME_FILES if not (ROOT / name).is_file()]
    if missing:
        raise SystemExit("Missing backend runtime files: " + ", ".join(missing))

    target = Path(mkdtemp(prefix="apm-vercel-backend-"))
    for name in RUNTIME_FILES:
        destination = target / name
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / name, destination)

    (target / "app.py").write_text(ENTRY_POINT, encoding="utf-8")
    (target / ".python-version").write_text("3.12\n", encoding="utf-8")
    (target / "requirements.txt").write_text(REQUIREMENTS, encoding="utf-8")
    config = {
        "$schema": "https://openapi.vercel.sh/vercel.json",
        "fluid": True,
    }
    (target / "vercel.json").write_text(json.dumps(config, indent=2) + "\n", encoding="utf-8")
    print(target)


if __name__ == "__main__":
    main()
