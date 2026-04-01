from __future__ import annotations

from backend.app.schemas import SalaryType


def calculate_social_security(
    monthly_salary: int,
    salary_type: SalaryType,
    risk_level: int,
    smmlv: int,
    rates: dict,
) -> dict[str, int]:
    social_security_rates = rates["security_social"]
    integral_rates = rates["integral"]
    employer_rules = rates["employer"]
    exoneration_threshold = employer_rules["exoneration_threshold_smmlv"] * smmlv
    contribution_cap = employer_rules["security_social_ibase_cap_smmlv"] * smmlv

    raw_contribution_base = monthly_salary
    if salary_type == SalaryType.INTEGRAL:
        raw_contribution_base = int(round(monthly_salary * integral_rates["contribution_base_factor"]))

    # Colombian security social contribution base (IBC) is capped at 25 SMMLV.
    contribution_base = min(raw_contribution_base, contribution_cap)

    # Art. 114-1 ET: persona juridica exonerated from health for workers earning < 10 SMMLV
    health_exempt = salary_type == SalaryType.ORDINARY and monthly_salary < exoneration_threshold
    health = 0 if health_exempt else int(round(contribution_base * social_security_rates["health_employer_rate"]))

    pension = int(round(contribution_base * social_security_rates["pension_employer_rate"]))
    arl_rate = social_security_rates["arl_rates"][str(risk_level)]
    arl = int(round(contribution_base * arl_rate))

    total = health + pension + arl
    return {
        "raw_contribution_base": raw_contribution_base,
        "contribution_cap": contribution_cap,
        "contribution_base": contribution_base,
        "health": health,
        "health_exempt": health_exempt,
        "pension": pension,
        "arl": arl,
        "total": total,
    }
