from __future__ import annotations

from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, Field


class SalaryType(str, Enum):
    ORDINARY = "ordinary"
    INTEGRAL = "integral"


class CalculationRequest(BaseModel):
    monthly_salary: int = Field(..., gt=0)
    salary_type: SalaryType
    risk_level: int = Field(..., ge=1, le=5)
    apply_transport_subsidy: bool = True
    year: int = 2026
    smmlv_override: Optional[int] = Field(default=None, gt=0)
    transport_subsidy_override: Optional[int] = Field(default=None, ge=0)


class CalculationResult(BaseModel):
    year: int
    salary_type: SalaryType
    risk_level: int
    smmlv_used: int
    transport_subsidy_used: int
    base_salary: int
    transport_subsidy: int
    social_security: dict[str, Any]
    parafiscales: dict[str, Any]
    benefits: dict[str, Any]
    monthly_total_cost: int
    annual_total_cost: int
