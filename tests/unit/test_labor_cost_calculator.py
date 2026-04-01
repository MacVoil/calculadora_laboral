from backend.app.schemas import CalculationRequest, SalaryType
from backend.app.services.labor_cost_calculator import compute_labor_cost


def test_ordinary_salary_applies_transport_subsidy_under_two_smmlv() -> None:
    smmlv = 1_672_500
    request = CalculationRequest(
        monthly_salary=2_000_000,
        salary_type=SalaryType.ORDINARY,
        risk_level=1,
        apply_transport_subsidy=True,
        smmlv_override=smmlv,
        transport_subsidy_override=200_000,
    )

    result = compute_labor_cost(request)

    assert result.transport_subsidy == 200_000
    assert result.monthly_total_cost > result.base_salary


def test_ordinary_salary_under_10_smmlv_exempt_from_health_sena_icbf() -> None:
    """Art. 114-1 ET: persona juridica exempt from health, SENA, ICBF for workers < 10 SMMLV."""
    request = CalculationRequest(
        monthly_salary=3_000_000,
        salary_type=SalaryType.ORDINARY,
        risk_level=1,
    )

    result = compute_labor_cost(request)

    assert result.social_security["health"] == 0
    assert result.social_security["health_exempt"] is True
    assert result.parafiscales["sena_icbf_exempt"] is True
    # Caja de compensacion still applies
    assert result.parafiscales["compensation_fund"] > 0
    # Pension and ARL still apply
    assert result.social_security["pension"] > 0
    assert result.social_security["arl"] > 0


def test_ordinary_salary_at_10_smmlv_pays_all_contributions() -> None:
    """Workers at exactly 10 SMMLV are NOT exempt (threshold is strictly less than)."""
    smmlv = 1_672_500
    request = CalculationRequest(
        monthly_salary=10 * smmlv,
        salary_type=SalaryType.ORDINARY,
        risk_level=1,
        smmlv_override=smmlv,
    )

    result = compute_labor_cost(request)

    assert result.social_security["health"] > 0
    assert result.social_security["health_exempt"] is False
    assert result.parafiscales["sena_icbf_exempt"] is False


def test_integral_salary_pays_all_contributions_on_70_percent_base() -> None:
    """Integral salary always >= 13 SMMLV > 10 SMMLV: health, SENA, ICBF all apply on 70% base."""
    smmlv = 1_672_500
    request = CalculationRequest(
        monthly_salary=22_000_000,
        salary_type=SalaryType.INTEGRAL,
        risk_level=1,
        smmlv_override=smmlv,
    )

    result = compute_labor_cost(request)

    expected_base = int(round(22_000_000 * 0.7))
    assert result.social_security["contribution_base"] == expected_base
    assert result.social_security["health"] > 0
    assert result.social_security["health_exempt"] is False
    assert result.parafiscales["sena"] > 0
    assert result.parafiscales["icbf"] > 0
    assert result.transport_subsidy == 0


def test_social_security_base_is_capped_at_25_smmlv_for_ordinary_salary() -> None:
    smmlv = 1_672_500
    salary = 80_000_000
    request = CalculationRequest(
        monthly_salary=salary,
        salary_type=SalaryType.ORDINARY,
        risk_level=1,
        smmlv_override=smmlv,
    )

    result = compute_labor_cost(request)

    cap = 25 * smmlv
    assert result.social_security["raw_contribution_base"] == salary
    assert result.social_security["contribution_cap"] == cap
    assert result.social_security["contribution_base"] == cap


def test_social_security_base_is_capped_at_25_smmlv_for_integral_salary() -> None:
    smmlv = 1_672_500
    salary = 120_000_000
    request = CalculationRequest(
        monthly_salary=salary,
        salary_type=SalaryType.INTEGRAL,
        risk_level=1,
        smmlv_override=smmlv,
    )

    result = compute_labor_cost(request)

    raw_base = int(round(salary * 0.7))
    cap = 25 * smmlv
    assert result.social_security["raw_contribution_base"] == raw_base
    assert result.social_security["contribution_cap"] == cap
    assert result.social_security["contribution_base"] == cap
