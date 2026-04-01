from __future__ import annotations

from backend.app.schemas import SalaryType


def validate_salary_rules(monthly_salary: int, salary_type: SalaryType, smmlv: int, integral_min_multiplier: int) -> None:
    if monthly_salary <= 0:
        raise ValueError("El salario mensual debe ser mayor que cero.")

    if salary_type == SalaryType.INTEGRAL:
        min_integral_salary = integral_min_multiplier * smmlv
        if monthly_salary < min_integral_salary:
            raise ValueError(
                f"El salario integral debe ser mayor o igual a {integral_min_multiplier} SMMLV "
                f"({min_integral_salary:,})."
            )
