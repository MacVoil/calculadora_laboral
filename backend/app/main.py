from __future__ import annotations

from fastapi import FastAPI, HTTPException

from backend.app.schemas import CalculationRequest, CalculationResult
from backend.app.services.labor_cost_calculator import compute_labor_cost

app = FastAPI(title="Calculadora Laboral Colombia", version="0.1.0")


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/calculate", response_model=CalculationResult)
def calculate(request: CalculationRequest) -> CalculationResult:
    try:
        return compute_labor_cost(request)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
