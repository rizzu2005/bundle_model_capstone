"""Export cached values from the workbook's Dummy_Harian sheet to CSV."""

import argparse
import csv
from datetime import date, datetime
from pathlib import Path

from openpyxl import load_workbook


ROOT = Path(__file__).resolve().parent
DEFAULT_OUTPUT = ROOT / "data" / "dataset_dummy_harian.csv"


def export_sheet(workbook_path: Path, output_path: Path) -> int:
    if not workbook_path.is_file():
        raise FileNotFoundError(f"Workbook tidak ditemukan: {workbook_path}")

    workbook = load_workbook(workbook_path, data_only=True, read_only=True)
    if "Dummy_Harian" not in workbook.sheetnames:
        raise ValueError("Workbook tidak memiliki sheet Dummy_Harian.")

    rows = workbook["Dummy_Harian"].iter_rows(values_only=True)
    headers = next(rows, None)
    if not headers or "is_dummy" not in headers:
        raise ValueError("Header sheet Dummy_Harian tidak valid.")

    output_path.parent.mkdir(parents=True, exist_ok=True)
    exported = 0
    with output_path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(headers)
        for row in rows:
            if not row or row[0] is None:
                continue
            writer.writerow([
                value.date().isoformat() if isinstance(value, datetime)
                else value.isoformat() if isinstance(value, date)
                else value
                for value in row
            ])
            exported += 1
    workbook.close()
    return exported


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("workbook", type=Path, help="Path ke Dummy_Dataset_UMKM_Ayam.xlsx")
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    args = parser.parse_args()
    count = export_sheet(args.workbook, args.output)
    print(f"Diekspor {count} baris Dummy_Harian ke {args.output}")


if __name__ == "__main__":
    main()
