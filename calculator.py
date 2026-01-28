from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Literal, Optional, Tuple

PaymentType = Literal["annuity", "differentiated"]
PrepaymentStrategy = Literal["reduce_payment", "reduce_term"]


@dataclass
class PaymentRow:
    month: int
    payment: float
    interest: float
    principal: float
    prepayment: float
    balance: float


class ValidationError(ValueError):
    """Raised when input data is invalid."""


def validate_inputs(
    amount: float,
    months: int,
    rate: float,
    payment_type: PaymentType,
    prepayments: Optional[List[Dict]] = None,
) -> None:
    if amount < 1000 or amount > 10_000_000:
        raise ValidationError("Сумма кредита должна быть от 1 000 до 10 000 000.")
    if months < 6 or months > 360:
        raise ValidationError("Срок кредита должен быть от 6 до 360 месяцев.")
    if rate < 0 or rate > 30:
        raise ValidationError("Ставка должна быть от 0 до 30%.")
    if payment_type not in ("annuity", "differentiated"):
        raise ValidationError("Неверный тип платежа.")
    if prepayments:
        for item in prepayments:
            month = int(item.get("month", 0))
            amount_value = float(item.get("amount", 0))
            if month < 1 or month > months:
                raise ValidationError("Месяц досрочного платежа вне диапазона срока.")
            if amount_value <= 0:
                raise ValidationError("Сумма досрочного платежа должна быть положительной.")


def _compute_annuity_payment(balance: float, months: int, monthly_rate: float) -> float:
    if months <= 0:
        return balance
    if monthly_rate == 0:
        return balance / months
    factor = (1 + monthly_rate) ** months
    return balance * (monthly_rate * factor) / (factor - 1)


def _aggregate_prepayments(prepayments: Optional[List[Dict]]) -> Dict[int, float]:
    mapping: Dict[int, float] = {}
    if not prepayments:
        return mapping
    for item in prepayments:
        month = int(item.get("month", 0))
        amount = float(item.get("amount", 0))
        mapping[month] = mapping.get(month, 0) + max(amount, 0)
    return mapping


def _calc_annuity_schedule(
    amount: float,
    months: int,
    monthly_rate: float,
    prepayments: Dict[int, float],
    strategy: PrepaymentStrategy,
) -> Tuple[List[PaymentRow], float]:
    schedule: List[PaymentRow] = []
    balance = amount
    remaining_months = months
    current_payment = _compute_annuity_payment(balance, remaining_months, monthly_rate)

    month = 1
    max_iterations = months + 120  # safeguard against infinite loops
    while balance > 0 and month <= max_iterations:
        interest = balance * monthly_rate
        principal = current_payment - interest
        if principal < 0:
            principal = 0
        if principal > balance:
            principal = balance
            current_payment = interest + principal

        balance_after_payment = balance - principal

        extra = prepayments.get(month, 0.0)
        prepayment_applied = min(extra, balance_after_payment) if extra > 0 else 0.0
        balance_after_prepay = balance_after_payment - prepayment_applied

        schedule.append(
            PaymentRow(
                month=month,
                payment=round(current_payment, 2),
                interest=round(interest, 2),
                principal=round(principal, 2),
                prepayment=round(prepayment_applied, 2),
                balance=round(balance_after_prepay, 2),
            )
        )

        remaining_months -= 1
        balance = balance_after_prepay
        month += 1

        if balance <= 0 or remaining_months <= 0:
            break

        if strategy == "reduce_payment":
            current_payment = _compute_annuity_payment(balance, remaining_months, monthly_rate)
        # reduce_term: keep current_payment to finish earlier

    return schedule, balance


def _calc_diff_schedule(
    amount: float,
    months: int,
    monthly_rate: float,
    prepayments: Dict[int, float],
    strategy: PrepaymentStrategy,
) -> Tuple[List[PaymentRow], float]:
    schedule: List[PaymentRow] = []
    balance = amount
    remaining_months = months
    fixed_principal = amount / months

    month = 1
    max_iterations = months + 120
    while balance > 0 and month <= max_iterations:
        if strategy == "reduce_payment":
            principal = balance / remaining_months
        else:  # reduce_term keeps principal part higher to close earlier
            principal = min(fixed_principal, balance)

        interest = balance * monthly_rate
        payment = principal + interest

        balance_after_payment = balance - principal

        extra = prepayments.get(month, 0.0)
        prepayment_applied = min(extra, balance_after_payment) if extra > 0 else 0.0
        balance_after_prepay = balance_after_payment - prepayment_applied

        schedule.append(
            PaymentRow(
                month=month,
                payment=round(payment, 2),
                interest=round(interest, 2),
                principal=round(principal, 2),
                prepayment=round(prepayment_applied, 2),
                balance=round(balance_after_prepay, 2),
            )
        )

        remaining_months -= 1
        balance = balance_after_prepay
        month += 1

        if balance <= 0:
            break

    return schedule, balance


def calculate_credit(
    amount: float,
    months: int,
    rate: float,
    payment_type: PaymentType,
    prepayments: Optional[List[Dict]] = None,
    strategy: PrepaymentStrategy = "reduce_payment",
) -> Dict:
    """
    Calculate payment schedule and summary.

    Returns dict with keys: summary, schedule.
    """
    validate_inputs(amount, months, rate, payment_type, prepayments)

    prepayment_map = _aggregate_prepayments(prepayments)
    monthly_rate = (rate / 100) / 12

    if payment_type == "annuity":
        schedule, leftover = _calc_annuity_schedule(
            amount, months, monthly_rate, prepayment_map, strategy
        )
    else:
        schedule, leftover = _calc_diff_schedule(
            amount, months, monthly_rate, prepayment_map, strategy
        )

    # If something remains due to rounding, settle in one extra row
    if leftover > 0 and leftover > 0.01:
        last_month = schedule[-1].month + 1 if schedule else 1
        interest = leftover * monthly_rate
        payment = leftover + interest
        schedule.append(
            PaymentRow(
                month=last_month,
                payment=round(payment, 2),
                interest=round(interest, 2),
                principal=round(leftover, 2),
                prepayment=0.0,
                balance=0.0,
            )
        )
        leftover = 0.0

    total_paid = sum(row.payment + row.prepayment for row in schedule)
    overpayment = total_paid - amount
    monthly_payment = schedule[0].payment if schedule else 0.0
    max_payment = max((row.payment for row in schedule), default=0.0)
    min_payment = min((row.payment for row in schedule), default=0.0)

    return {
        "summary": {
            "monthly_payment": round(monthly_payment, 2),
            "overpayment": round(overpayment, 2),
            "total_paid": round(total_paid, 2),
            "principal": round(amount, 2),
            "max_payment": round(max_payment, 2),
            "min_payment": round(min_payment, 2),
            "rate": rate,
            "months": months,
            "payment_type": payment_type,
            "prepayment_strategy": strategy,
        },
        "schedule": [
            {
                "month": row.month,
                "payment": row.payment,
                "interest": row.interest,
                "principal": row.principal,
                "prepayment": row.prepayment,
                "balance": row.balance,
            }
            for row in schedule
        ],
    }

