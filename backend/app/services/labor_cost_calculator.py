from __future__ import annotations

from backend.app.config.rates import load_rates
from backend.app.schemas import CalculationRequest, CalculationResult, SalaryType
from backend.app.services.components.benefits import calculate_benefits
from backend.app.services.components.parafiscales import calculate_parafiscales
from backend.app.services.components.social_security import calculate_social_security
from backend.app.validators.salary_rules import validate_salary_rules


def _calculate_transport_subsidy(request: CalculationRequest, smmlv: int, transport_subsidy: int) -> int:
    if request.salary_type == SalaryType.INTEGRAL:
        return 0

    if not request.apply_transport_subsidy:
        return 0

    if request.monthly_salary <= (2 * smmlv):
        return transport_subsidy

    return 0


def compute_labor_cost(request: CalculationRequest) -> CalculationResult:
    rates = load_rates(request.year)
    smmlv = request.smmlv_override or int(rates["smmlv"])
    transport_subsidy_setting = request.transport_subsidy_override
    if transport_subsidy_setting is None:
        transport_subsidy_setting = int(rates["transport_subsidy"])

    integral_rules = rates["integral"]
    validate_salary_rules(
        monthly_salary=request.monthly_salary,
        salary_type=request.salary_type,
        smmlv=smmlv,
        integral_min_multiplier=int(integral_rules["min_smmlv_multiplier"]),
    )

    transport_subsidy = _calculate_transport_subsidy(request, smmlv, transport_subsidy_setting)

    social_security = calculate_social_security(
        monthly_salary=request.monthly_salary,
        salary_type=request.salary_type,
        risk_level=request.risk_level,
        smmlv=smmlv,
        rates=rates,
    )
    parafiscales = calculate_parafiscales(
        monthly_salary=request.monthly_salary,
        transport_subsidy=transport_subsidy,
        salary_type=request.salary_type,
        smmlv=smmlv,
        rates=rates,
    )
    benefits = calculate_benefits(
        monthly_salary=request.monthly_salary,
        transport_subsidy=transport_subsidy,
        salary_type=request.salary_type,
        rates=rates,
    )

    monthly_total = (
        request.monthly_salary
        + transport_subsidy
        + social_security["total"]
        + parafiscales["total"]
        + benefits["total"]
    )

    return CalculationResult(
        year=request.year,
        salary_type=request.salary_type,
        risk_level=request.risk_level,
        smmlv_used=smmlv,
        transport_subsidy_used=transport_subsidy_setting,
        base_salary=request.monthly_salary,
        transport_subsidy=transport_subsidy,
        social_security=social_security,
        parafiscales=parafiscales,
        benefits=benefits,
        monthly_total_cost=int(monthly_total),
        annual_total_cost=int(monthly_total * 12),
    )
