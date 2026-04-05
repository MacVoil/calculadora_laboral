from pathlib import Path
import random

from openpyxl import Workbook
from openpyxl.worksheet.table import Table, TableStyleInfo


def build_dummy_rows() -> list[list[str | int]]:
    rows: list[list[str | int]] = []
    document = 1_000_000_000
    random_gen = random.Random(2026)

    # Ordinario: 2M a 44M, incremento de 1M.
    for salary in range(2_000_000, 44_000_000 + 1, 1_000_000):
        document += 1
        rows.append(
            [
                f"Empleado Ordinario {salary // 1_000_000:02d}",
                str(document),
                salary,
                "ordinario",
                random_gen.randint(1, 5),
            ]
        )

    # Integral: 18M a 44M, incremento de 1M.
    for salary in range(18_000_000, 44_000_000 + 1, 1_000_000):
        document += 1
        rows.append(
            [
                f"Empleado Integral {salary // 1_000_000:02d}",
                str(document),
                salary,
                "integral",
                random_gen.randint(1, 5),
            ]
        )

    return rows


def create_excel(output_file: Path) -> int:
    workbook = Workbook()
    worksheet = workbook.active
    worksheet.title = "empleados"

    headers = ["nombre", "documento", "salario", "tipo_contrato", "nivel_arl"]
    worksheet.append(headers)

    rows = build_dummy_rows()
    for row in rows:
        worksheet.append(row)

    worksheet.column_dimensions["A"].width = 30
    worksheet.column_dimensions["B"].width = 16
    worksheet.column_dimensions["C"].width = 14
    worksheet.column_dimensions["D"].width = 16
    worksheet.column_dimensions["E"].width = 12

    for cell in worksheet["C"][1:]:
        cell.number_format = "#,##0"

    table = Table(displayName="TablaEmpleados", ref=f"A1:E{worksheet.max_row}")
    table.tableStyleInfo = TableStyleInfo(
        name="TableStyleMedium2",
        showFirstColumn=False,
        showLastColumn=False,
        showRowStripes=True,
        showColumnStripes=False,
    )
    worksheet.add_table(table)

    workbook.save(output_file)
    return len(rows)


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[1]
    out = root / "empleados_dummy.xlsx"
    total = create_excel(out)
    print(f"Archivo creado: {out}")
    print(f"Total registros: {total}")
