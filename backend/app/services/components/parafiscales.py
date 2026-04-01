from __future__ import annotations

from backend.app.schemas import SalaryType


def calculate_parafiscales(
    monthly_salary: int,
    transport_subsidy: int,
    salary_type: SalaryType,
    smmlv: int,
    rates: dict,
) -> dict[str, int]:
    parafiscales_rates = rates["parafiscales"]
    integral_rules = rates["integral"]
    exoneration_threshold = rates["employer"]["exoneration_threshold_smmlv"] * smmlv

    if salary_type == SalaryType.INTEGRAL:
        contribution_base = int(round(monthly_salary * integral_rules["contribution_base_factor"]))
    else:
        contribution_base = monthly_salary + transport_subsidy

    # Art. 114-1 ET: persona juridica exonerated from SENA and ICBF for workers earning < 10 SMMLV.
    # Integral salary is always >= 13 SMMLV > 10 SMMLV so exemption never applies.
    sena_icbf_exempt = salary_type == SalaryType.ORDINARY and monthly_salary < exoneration_threshold

    sena = 0 if sena_icbf_exempt else int(round(contribution_base * parafiscales_rates["sena_rate"]))
    icbf = 0 if sena_icbf_exempt else int(round(contribution_base * parafiscales_rates["icbf_rate"]))
    # Caja de compensacion is NOT covered by the exoneration
    compensation_fund = int(round(contribution_base * parafiscales_rates["compensation_fund_rate"]))
    total = sena + icbf + compensation_fund

    return {
        "contribution_base": contribution_base,
        "sena_icbf_exempt": sena_icbf_exempt,
        "sena": sena,
        "icbf": icbf,
        "compensation_fund": compensation_fund,
        "total": total,
    }
