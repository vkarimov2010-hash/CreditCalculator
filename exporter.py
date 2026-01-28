from __future__ import annotations

from io import BytesIO
from typing import Dict, List

from openpyxl import Workbook
from openpyxl.utils import get_column_letter


def build_workbook(summary: Dict, schedule: List[Dict]) -> BytesIO:
    wb = Workbook()
    ws = wb.active
    ws.title = "График"

    headers = [
        "Месяц",
        "Платеж",
        "Проценты",
        "Основной долг",
        "Досрочно",
        "Остаток",
    ]
    ws.append(headers)

    for row in schedule:
        ws.append(
            [
                row.get("month"),
                row.get("payment"),
                row.get("interest"),
                row.get("principal"),
                row.get("prepayment"),
                row.get("balance"),
            ]
        )

    summary_sheet = wb.create_sheet("Итог")
    summary_sheet.append(["Показатель", "Значение"])
    summary_sheet.append(["Ежемесячный платеж", summary.get("monthly_payment")])
    summary_sheet.append(["Переплата", summary.get("overpayment")])
    summary_sheet.append(["Общая стоимость", summary.get("total_paid")])
    summary_sheet.append(["Сумма кредита", summary.get("principal")])
    summary_sheet.append(["Срок (мес.)", summary.get("months")])
    summary_sheet.append(["Ставка (%)", summary.get("rate")])
    summary_sheet.append(["Тип", summary.get("payment_type")])
    summary_sheet.append(["Стратегия досрочных", summary.get("prepayment_strategy")])

    for sheet in (ws, summary_sheet):
        for col in sheet.columns:
            max_len = max(len(str(cell.value)) if cell.value is not None else 0 for cell in col)
            sheet.column_dimensions[get_column_letter(col[0].column)].width = max_len + 2

    buffer = BytesIO()
    wb.save(buffer)
    buffer.seek(0)
    return buffer

