from backend.app.schemas import SalaryType
from backend.app.validators.salary_rules import validate_salary_rules


def test_integral_requires_minimum_13_smmlv() -> None:
    smmlv = 1_672_500
    min_integral = 13 * smmlv

    validate_salary_rules(min_integral, SalaryType.INTEGRAL, smmlv, 13)


def test_integral_below_minimum_raises_error() -> None:
    smmlv = 1_672_500
    below = (13 * smmlv) - 1

    try:
        validate_salary_rules(below, SalaryType.INTEGRAL, smmlv, 13)
        assert False, "Expected ValueError for invalid integral salary"
    except ValueError:
        assert True
