from __future__ import annotations

from backend.app.schemas import SalaryType


def calculate_benefits(
    monthly_salary: int,
    transport_subsidy: int,
    salary_type: SalaryType,
    rates: dict,
) -> dict[str, int]:
    benefits_rates = rates["benefits"]
    integral_rules = rates["integral"]

    if salary_type == SalaryType.INTEGRAL:
        additional = int(round(monthly_salary * integral_rules["additional_benefits_rate"]))
        return {
            "prima": 0,
            "cesantias": 0,
            "cesantias_interest": 0,
            "vacations": 0,
            "additional_integral": additional,
            "total": additional,
        }

    base_with_transport = monthly_salary + transport_subsidy
    prima = int(round(base_with_transport * benefits_rates["prima_rate"]))
    cesantias = int(round(base_with_transport * benefits_rates["cesantias_rate"]))
    cesantias_interest = int(round(base_with_transport * benefits_rates["cesantias_interest_rate"]))
    vacations = int(round(monthly_salary * benefits_rates["vacations_rate"]))
    total = prima + cesantias + cesantias_interest + vacations

    return {
        "prima": prima,
        "cesantias": cesantias,
        "cesantias_interest": cesantias_interest,
        "vacations": vacations,
        "total": total,
    }
