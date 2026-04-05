from __future__ import annotations

import base64
import io
import os
import sys
from collections import defaultdict
from typing import Any

from dash import Dash, Input, Output, State, ctx, dash_table, dcc, html, no_update
from openpyxl import Workbook, load_workbook


CURRENT_DIR = os.path.dirname(__file__)
PROJECT_ROOT = os.path.abspath(os.path.join(CURRENT_DIR, ".."))
if PROJECT_ROOT not in sys.path:
    sys.path.append(PROJECT_ROOT)

from backend.app.config.rates import load_rates, save_rates
from backend.app.schemas import CalculationRequest, SalaryType
from backend.app.services.labor_cost_calculator import compute_labor_cost

DEFAULT_YEAR = 2026
BASELINE_DEFAULT_RATES = {
    "year": 2026,
    "smmlv": 1672500,
    "transport_subsidy": 200000,
    "security_social": {
        "health_employer_rate": 0.085,
        "pension_employer_rate": 0.12,
        "arl_rates": {
            "1": 0.00522,
            "2": 0.01044,
            "3": 0.02436,
            "4": 0.0435,
            "5": 0.0696,
        },
    },
    "parafiscales": {
        "sena_rate": 0.02,
        "icbf_rate": 0.03,
        "compensation_fund_rate": 0.04,
    },
    "benefits": {
        "prima_rate": 0.0833,
        "cesantias_rate": 0.0833,
        "cesantias_interest_rate": 0.01,
        "vacations_rate": 0.0417,
    },
    "integral": {
        "min_smmlv_multiplier": 13,
        "contribution_base_factor": 0.7,
        "additional_benefits_rate": 0.0,
    },
    "employer": {
        "exoneration_threshold_smmlv": 10,
        "security_social_ibase_cap_smmlv": 25,
    },
}


CONFIG_FIELD_IDS = [
    "cfg-smmlv",
    "cfg-transport-subsidy",
    "cfg-health-rate",
    "cfg-pension-rate",
    "cfg-arl-1",
    "cfg-arl-2",
    "cfg-arl-3",
    "cfg-arl-4",
    "cfg-arl-5",
    "cfg-sena-rate",
    "cfg-icbf-rate",
    "cfg-comp-rate",
    "cfg-prima-rate",
    "cfg-cesantias-rate",
    "cfg-ces-int-rate",
    "cfg-vac-rate",
    "cfg-integral-min-smmlv",
    "cfg-integral-base-factor",
    "cfg-integral-additional-benefits-rate",
    "cfg-exoneration-threshold",
    "cfg-security-cap",
]


def _rates_to_form_values(rates: dict[str, Any]) -> dict[str, float | int]:
    return {
        "cfg-smmlv": int(rates["smmlv"]),
        "cfg-transport-subsidy": int(rates["transport_subsidy"]),
        "cfg-health-rate": float(rates["security_social"]["health_employer_rate"]) * 100,
        "cfg-pension-rate": float(rates["security_social"]["pension_employer_rate"]) * 100,
        "cfg-arl-1": float(rates["security_social"]["arl_rates"]["1"]) * 100,
        "cfg-arl-2": float(rates["security_social"]["arl_rates"]["2"]) * 100,
        "cfg-arl-3": float(rates["security_social"]["arl_rates"]["3"]) * 100,
        "cfg-arl-4": float(rates["security_social"]["arl_rates"]["4"]) * 100,
        "cfg-arl-5": float(rates["security_social"]["arl_rates"]["5"]) * 100,
        "cfg-sena-rate": float(rates["parafiscales"]["sena_rate"]) * 100,
        "cfg-icbf-rate": float(rates["parafiscales"]["icbf_rate"]) * 100,
        "cfg-comp-rate": float(rates["parafiscales"]["compensation_fund_rate"]) * 100,
        "cfg-prima-rate": float(rates["benefits"]["prima_rate"]) * 100,
        "cfg-cesantias-rate": float(rates["benefits"]["cesantias_rate"]) * 100,
        "cfg-ces-int-rate": float(rates["benefits"]["cesantias_interest_rate"]) * 100,
        "cfg-vac-rate": float(rates["benefits"]["vacations_rate"]) * 100,
        "cfg-integral-min-smmlv": int(rates["integral"]["min_smmlv_multiplier"]),
        "cfg-integral-base-factor": float(rates["integral"]["contribution_base_factor"]),
        "cfg-integral-additional-benefits-rate": float(rates["integral"]["additional_benefits_rate"]) * 100,
        "cfg-exoneration-threshold": int(rates["employer"]["exoneration_threshold_smmlv"]),
        "cfg-security-cap": int(rates["employer"]["security_social_ibase_cap_smmlv"]),
    }


def _form_values_from_args(form_values: tuple[Any, ...]) -> dict[str, float | int]:
    values = {}
    for field_id, value in zip(CONFIG_FIELD_IDS, form_values):
        values[field_id] = value
    return values


def _build_rates_from_form_values(form_values: dict[str, float | int]) -> dict[str, Any]:
    return {
        "year": DEFAULT_YEAR,
        "smmlv": int(form_values["cfg-smmlv"]),
        "transport_subsidy": int(form_values["cfg-transport-subsidy"]),
        "security_social": {
            "health_employer_rate": float(form_values["cfg-health-rate"]) / 100,
            "pension_employer_rate": float(form_values["cfg-pension-rate"]) / 100,
            "arl_rates": {
                "1": float(form_values["cfg-arl-1"]) / 100,
                "2": float(form_values["cfg-arl-2"]) / 100,
                "3": float(form_values["cfg-arl-3"]) / 100,
                "4": float(form_values["cfg-arl-4"]) / 100,
                "5": float(form_values["cfg-arl-5"]) / 100,
            },
        },
        "parafiscales": {
            "sena_rate": float(form_values["cfg-sena-rate"]) / 100,
            "icbf_rate": float(form_values["cfg-icbf-rate"]) / 100,
            "compensation_fund_rate": float(form_values["cfg-comp-rate"]) / 100,
        },
        "benefits": {
            "prima_rate": float(form_values["cfg-prima-rate"]) / 100,
            "cesantias_rate": float(form_values["cfg-cesantias-rate"]) / 100,
            "cesantias_interest_rate": float(form_values["cfg-ces-int-rate"]) / 100,
            "vacations_rate": float(form_values["cfg-vac-rate"]) / 100,
        },
        "integral": {
            "min_smmlv_multiplier": int(form_values["cfg-integral-min-smmlv"]),
            "contribution_base_factor": float(form_values["cfg-integral-base-factor"]),
            "additional_benefits_rate": float(form_values["cfg-integral-additional-benefits-rate"]) / 100,
        },
        "employer": {
            "exoneration_threshold_smmlv": int(form_values["cfg-exoneration-threshold"]),
            "security_social_ibase_cap_smmlv": int(form_values["cfg-security-cap"]),
        },
    }


CURRENT_RATES = load_rates(DEFAULT_YEAR)
CURRENT_FORM_VALUES = _rates_to_form_values(CURRENT_RATES)
BASELINE_FORM_VALUES = _rates_to_form_values(BASELINE_DEFAULT_RATES)


def _money(value: int) -> str:
    return f"${value:,.0f}".replace(",", ".")


def _config_input(label: str, input_id: str, value: float | int, step: str = "any") -> html.Div:
    return html.Div(
        className="fl-config-field",
        children=[
            html.Label(label, className="fl-config-label"),
            dcc.Input(id=input_id, type="number", value=value, step=step, className="fl-input"),
        ],
    )


def _normalize_contract_type(raw_value: Any) -> str:
    if raw_value is None:
        raise ValueError("El campo tipo de contrato no puede estar vacio.")

    value = str(raw_value).strip().lower()
    if value in {"ordinario", "ordinary"}:
        return SalaryType.ORDINARY.value
    if value in {"integral"}:
        return SalaryType.INTEGRAL.value

    raise ValueError(
        "Tipo de contrato invalido. Usa 'ordinario' o 'integral'."
    )


def _extract_concept_rows(employee_name: str, document: str, contract_type: str, result: Any) -> list[dict[str, Any]]:
    display_contract_type = "ordinario" if contract_type == SalaryType.ORDINARY.value else "integral"

    concept_rows = [
        {
            "nombre": employee_name,
            "documento": document,
            "tipo_contrato": display_contract_type,
            "concepto": "sueldo",
            "valor": int(result.base_salary),
        },
        {
            "nombre": employee_name,
            "documento": document,
            "tipo_contrato": display_contract_type,
            "concepto": "subsidio transporte",
            "valor": int(result.transport_subsidy),
        },
        {
            "nombre": employee_name,
            "documento": document,
            "tipo_contrato": display_contract_type,
            "concepto": "salud",
            "valor": int(result.social_security.get("health", 0)),
        },
        {
            "nombre": employee_name,
            "documento": document,
            "tipo_contrato": display_contract_type,
            "concepto": "pension",
            "valor": int(result.social_security.get("pension", 0)),
        },
        {
            "nombre": employee_name,
            "documento": document,
            "tipo_contrato": display_contract_type,
            "concepto": "arl",
            "valor": int(result.social_security.get("arl", 0)),
        },
        {
            "nombre": employee_name,
            "documento": document,
            "tipo_contrato": display_contract_type,
            "concepto": "sena",
            "valor": int(result.parafiscales.get("sena", 0)),
        },
        {
            "nombre": employee_name,
            "documento": document,
            "tipo_contrato": display_contract_type,
            "concepto": "icbf",
            "valor": int(result.parafiscales.get("icbf", 0)),
        },
        {
            "nombre": employee_name,
            "documento": document,
            "tipo_contrato": display_contract_type,
            "concepto": "caja compensacion",
            "valor": int(result.parafiscales.get("compensation_fund", 0)),
        },
        {
            "nombre": employee_name,
            "documento": document,
            "tipo_contrato": display_contract_type,
            "concepto": "prima",
            "valor": int(result.benefits.get("prima", 0)),
        },
        {
            "nombre": employee_name,
            "documento": document,
            "tipo_contrato": display_contract_type,
            "concepto": "cesantias",
            "valor": int(result.benefits.get("cesantias", 0)),
        },
        {
            "nombre": employee_name,
            "documento": document,
            "tipo_contrato": display_contract_type,
            "concepto": "interes cesantias",
            "valor": int(result.benefits.get("cesantias_interest", 0)),
        },
        {
            "nombre": employee_name,
            "documento": document,
            "tipo_contrato": display_contract_type,
            "concepto": "vacaciones",
            "valor": int(result.benefits.get("vacations", 0)),
        },
    ]

    return concept_rows


def _parse_batch_excel(contents: str) -> list[dict[str, Any]]:
    if not contents:
        raise ValueError("No se recibio archivo para procesar.")

    _, content_string = contents.split(",", maxsplit=1)
    decoded = base64.b64decode(content_string)
    workbook = load_workbook(io.BytesIO(decoded), data_only=True)
    sheet = workbook.active

    headers = [
        str(cell).strip().lower() if cell is not None else ""
        for cell in next(sheet.iter_rows(min_row=1, max_row=1, values_only=True))
    ]
    required_headers = ["nombre", "documento", "salario", "tipo_contrato", "nivel_arl"]
    missing_headers = [header for header in required_headers if header not in headers]
    if missing_headers:
        missing_text = ", ".join(missing_headers)
        raise ValueError(f"El archivo no tiene las columnas requeridas: {missing_text}")

    header_positions = {name: headers.index(name) for name in required_headers}
    rows: list[dict[str, Any]] = []

    for row_number, row_values in enumerate(
        sheet.iter_rows(min_row=2, values_only=True),
        start=2,
    ):
        if row_values is None:
            continue

        row_name = row_values[header_positions["nombre"]]
        row_document = row_values[header_positions["documento"]]
        row_salary = row_values[header_positions["salario"]]
        row_contract = row_values[header_positions["tipo_contrato"]]
        row_risk_level = row_values[header_positions["nivel_arl"]]

        if row_name is None and row_document is None and row_salary is None and row_contract is None and row_risk_level is None:
            continue

        if row_name in (None, ""):
            raise ValueError(f"Fila {row_number}: falta nombre.")
        if row_document in (None, ""):
            raise ValueError(f"Fila {row_number}: falta documento.")
        if row_salary in (None, ""):
            raise ValueError(f"Fila {row_number}: falta salario.")
        if row_risk_level in (None, ""):
            raise ValueError(f"Fila {row_number}: falta nivel_arl.")

        try:
            salary_value = int(float(row_salary))
        except (TypeError, ValueError) as error:
            raise ValueError(f"Fila {row_number}: salario invalido '{row_salary}'.") from error

        try:
            risk_level_value = int(float(row_risk_level))
        except (TypeError, ValueError) as error:
            raise ValueError(f"Fila {row_number}: nivel_arl invalido '{row_risk_level}'.") from error

        if risk_level_value < 1 or risk_level_value > 5:
            raise ValueError(f"Fila {row_number}: nivel_arl debe estar entre 1 y 5.")

        rows.append(
            {
                "row_number": row_number,
                "nombre": str(row_name).strip(),
                "documento": str(row_document).strip(),
                "salario": salary_value,
                "tipo_contrato": _normalize_contract_type(row_contract),
                "nivel_arl": risk_level_value,
            }
        )

    if not rows:
        raise ValueError("El archivo no contiene filas de empleados.")

    return rows


def _batch_summary_components(
    total_rows_input: int,
    successful_employees: int,
    failed_employees: int,
    total_value: int,
) -> html.Div:
    return html.Div(
        className="fl-metrics-grid",
        children=[
            html.Div(
                className="fl-metric-card",
                children=[
                    html.Div("Registros en archivo", className="fl-metric-label"),
                    html.Div(str(total_rows_input), className="fl-metric-value"),
                ],
            ),
            html.Div(
                className="fl-metric-card",
                children=[
                    html.Div("Procesados", className="fl-metric-label"),
                    html.Div(str(successful_employees), className="fl-metric-value"),
                ],
            ),
            html.Div(
                className="fl-metric-card",
                children=[
                    html.Div("No procesados", className="fl-metric-label"),
                    html.Div(str(failed_employees), className="fl-metric-value"),
                ],
            ),
            html.Div(
                className="fl-metric-card",
                children=[
                    html.Div("Total conceptos", className="fl-metric-label"),
                    html.Div(_money(total_value), className="fl-metric-value"),
                ],
            ),
        ],
    )


def _batch_subtotals(
    long_rows: list[dict[str, Any]],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]], int]:
    concept_totals: dict[str, int] = defaultdict(int)
    contract_totals: dict[str, int] = defaultdict(int)
    total_value = 0

    for row in long_rows:
        value = int(row.get("valor", 0))
        concept = str(row.get("concepto", ""))
        contract = str(row.get("tipo_contrato", ""))
        concept_totals[concept] += value
        contract_totals[contract] += value
        total_value += value

    concept_order = [
        "sueldo",
        "subsidio transporte",
        "salud",
        "pension",
        "arl",
        "sena",
        "icbf",
        "caja compensacion",
        "prima",
        "cesantias",
        "interes cesantias",
        "vacaciones",
    ]
    concept_subtotals = [
        {"concepto": concept, "subtotal": _money(concept_totals.get(concept, 0))}
        for concept in concept_order
    ]

    contract_order = ["ordinario", "integral"]
    contract_subtotals = [
        {"tipo_contrato": contract, "subtotal": _money(contract_totals.get(contract, 0))}
        for contract in contract_order
    ]

    social_security_total = concept_totals["salud"] + concept_totals["pension"] + concept_totals["arl"]
    parafiscales_total = concept_totals["sena"] + concept_totals["icbf"] + concept_totals["caja compensacion"]
    benefits_total = (
        concept_totals["prima"]
        + concept_totals["cesantias"]
        + concept_totals["interes cesantias"]
        + concept_totals["vacaciones"]
    )
    category_subtotals = [
        {"bloque": "Seguridad Social", "subtotal": _money(social_security_total)},
        {"bloque": "Parafiscales", "subtotal": _money(parafiscales_total)},
        {"bloque": "Prestaciones Sociales", "subtotal": _money(benefits_total)},
    ]

    return concept_subtotals, contract_subtotals, category_subtotals, total_value


def _grouped_failure_message(failed_rows: list[dict[str, Any]]) -> str:
    if not failed_rows:
        return ""

    integral_min_rows = [
        row for row in failed_rows
        if "salario integral debe ser mayor o igual a" in str(row["error"]).lower()
    ]
    other_rows = [
        row for row in failed_rows
        if "salario integral debe ser mayor o igual a" not in str(row["error"]).lower()
    ]

    messages: list[str] = []
    if integral_min_rows:
        ordered = sorted(int(row["row_number"]) for row in integral_min_rows)
        rows_text = ", ".join(str(value) for value in ordered)
        messages.append(
            f"{len(integral_min_rows)} registros no cumplen con: salario integral debe ser mayor o igual a 13 SMMLV. Filas: {rows_text}."
        )

    if other_rows:
        preview = "\n".join(
            f"Fila {row['row_number']} ({row['name']}): {row['error']}"
            for row in other_rows[:8]
        )
        if len(other_rows) > 8:
            preview = f"{preview}\n... y {len(other_rows) - 8} mas"
        messages.append(preview)

    return "\n".join(messages)


def _write_batch_xlsx(output: io.BytesIO, rows: list[dict[str, Any]]) -> None:
    workbook = Workbook()
    worksheet = workbook.active
    worksheet.title = "resultado_largo"

    headers = ["nombre", "documento", "tipo_contrato", "concepto", "valor"]
    worksheet.append(headers)
    for row in rows:
        worksheet.append([
            row.get("nombre", ""),
            row.get("documento", ""),
            row.get("tipo_contrato", ""),
            row.get("concepto", ""),
            int(row.get("valor", 0)),
        ])

    worksheet.column_dimensions["A"].width = 28
    worksheet.column_dimensions["B"].width = 16
    worksheet.column_dimensions["C"].width = 16
    worksheet.column_dimensions["D"].width = 22
    worksheet.column_dimensions["E"].width = 14

    for cell in worksheet["E"][1:]:
        cell.number_format = "#,##0"

    workbook.save(output)


def _write_batch_template_xlsx(output: io.BytesIO) -> None:
    workbook = Workbook()
    worksheet = workbook.active
    worksheet.title = "plantilla"

    headers = ["nombre", "documento", "salario", "tipo_contrato", "nivel_arl"]
    worksheet.append(headers)
    worksheet.append(["Juan Perez", "1020304050", 3000000, "ordinario", 1])
    worksheet.append(["Maria Gomez", "1098765432", 24000000, "integral", 3])

    worksheet.column_dimensions["A"].width = 28
    worksheet.column_dimensions["B"].width = 18
    worksheet.column_dimensions["C"].width = 14
    worksheet.column_dimensions["D"].width = 16
    worksheet.column_dimensions["E"].width = 12

    for cell in worksheet["C"][1:]:
        cell.number_format = "#,##0"

    instructions = workbook.create_sheet("instrucciones")
    instructions.append(["Campo", "Descripcion"])
    instructions.append(["nombre", "Nombre completo del empleado"])
    instructions.append(["documento", "Documento del empleado (texto o numero)"])
    instructions.append(["salario", "Salario mensual en pesos (entero mayor que 0)"])
    instructions.append(["tipo_contrato", "Valores permitidos: ordinario o integral"])
    instructions.append(["nivel_arl", "Nivel de riesgo ARL entre 1 y 5"])

    instructions.column_dimensions["A"].width = 20
    instructions.column_dimensions["B"].width = 70

    workbook.save(output)


app = Dash(__name__)
app.title = "Calculadora Laboral Colombia"

app.layout = html.Div(
    className="fl-page",
    children=[
        dcc.Store(id="current-config-store", data=CURRENT_FORM_VALUES),
        dcc.Store(id="baseline-config-store", data=BASELINE_FORM_VALUES),

        # ── Header ──────────────────────────────────────────────────────────
        html.Header(
            className="fl-header",
            children=[
                html.Span("💼", className="fl-header-icon"),
                html.H1("Calculadora Laboral", className="fl-header-title"),
                html.Span(className="fl-header-divider"),
                html.P("Colombia · 2026", className="fl-header-subtitle"),
                html.Span("Individual activo", id="active-mode-indicator", className="fl-header-mode-pill"),
            ],
        ),

        # ── Main content ─────────────────────────────────────────────────────
        html.Main(
            className="fl-content",
            children=[
                html.Div(
                    className="fl-card",
                    children=[
                        html.H2("Navegacion", className="fl-card-title"),
                        dcc.Tabs(
                            id="calculation-mode",
                            value="individual",
                            parent_className="fl-tabs-parent",
                            className="fl-tabs",
                            children=[
                                    dcc.Tab(
                                        label="🧮 Cálculo individual",
                                    value="individual",
                                    className="fl-tab",
                                    selected_className="fl-tab-selected",
                                ),
                                dcc.Tab(
                                        label="📄 Cálculo masivo por Excel",
                                    value="batch",
                                    className="fl-tab",
                                    selected_className="fl-tab-selected",
                                ),
                            ],
                        ),
                    ],
                ),

                html.Div(
                    id="individual-section",
                    children=[

                html.Div("Seccion 1 · Calculo individual", className="fl-results-title"),

                # Input card
                html.Div(
                    className="fl-card",
                    children=[
                        html.H2("Nueva liquidación", className="fl-card-title"),
                        html.Div(
                            className="fl-form-grid",
                            children=[
                                html.Div(
                                    className="fl-field",
                                    children=[
                                        html.Label("Salario mensual", className="fl-label"),
                                        dcc.Input(
                                            id="salary",
                                            type="number",
                                            value=3000000,
                                            className="fl-input",
                                        ),
                                    ],
                                ),
                                html.Div(
                                    className="fl-field",
                                    children=[
                                        html.Label("Tipo de salario", className="fl-label"),
                                        dcc.Dropdown(
                                            id="salary-type",
                                            options=[
                                                {"label": "Ordinario", "value": SalaryType.ORDINARY.value},
                                                {"label": "Integral", "value": SalaryType.INTEGRAL.value},
                                            ],
                                            value=SalaryType.ORDINARY.value,
                                            clearable=False,
                                        ),
                                    ],
                                ),
                                html.Div(
                                    className="fl-field",
                                    children=[
                                        html.Label("Nivel de riesgo ARL", className="fl-label"),
                                        dcc.Dropdown(
                                            id="risk-level",
                                            options=[{"label": f"Nivel {i}", "value": i} for i in range(1, 6)],
                                            value=1,
                                            clearable=False,
                                        ),
                                    ],
                                ),
                            ],
                        ),
                        html.Div(
                            className="fl-btn-row",
                            children=[
                                html.Button("Calcular", id="calculate", n_clicks=0, className="fl-btn-primary"),
                                html.Button("⚙ Configuración", id="toggle-config", n_clicks=0, className="fl-btn-ghost"),
                            ],
                        ),
                    ],
                ),

                # Config panel
                html.Div(
                    id="config-panel",
                    className="fl-card",
                    style={"display": "none"},
                    children=[
                        html.H2("Configuración 2026", className="fl-card-title"),
                        html.P(
                            "Ajusta valores para simular cambios normativos en la calculadora.",
                            className="fl-card-subtitle",
                        ),
                        html.Div(id="config-dirty-indicator"),
                        html.Div(
                            className="fl-config-grid",
                            children=[
                                _config_input("SMMLV", "cfg-smmlv", CURRENT_FORM_VALUES["cfg-smmlv"], step="1"),
                                _config_input("Subsidio transporte", "cfg-transport-subsidy", CURRENT_FORM_VALUES["cfg-transport-subsidy"], step="1"),
                                _config_input("Salud empresa (%)", "cfg-health-rate", CURRENT_FORM_VALUES["cfg-health-rate"]),
                                _config_input("Pensión empresa (%)", "cfg-pension-rate", CURRENT_FORM_VALUES["cfg-pension-rate"]),
                                _config_input("ARL nivel 1 (%)", "cfg-arl-1", CURRENT_FORM_VALUES["cfg-arl-1"]),
                                _config_input("ARL nivel 2 (%)", "cfg-arl-2", CURRENT_FORM_VALUES["cfg-arl-2"]),
                                _config_input("ARL nivel 3 (%)", "cfg-arl-3", CURRENT_FORM_VALUES["cfg-arl-3"]),
                                _config_input("ARL nivel 4 (%)", "cfg-arl-4", CURRENT_FORM_VALUES["cfg-arl-4"]),
                                _config_input("ARL nivel 5 (%)", "cfg-arl-5", CURRENT_FORM_VALUES["cfg-arl-5"]),
                                _config_input("SENA (%)", "cfg-sena-rate", CURRENT_FORM_VALUES["cfg-sena-rate"]),
                                _config_input("ICBF (%)", "cfg-icbf-rate", CURRENT_FORM_VALUES["cfg-icbf-rate"]),
                                _config_input("Caja compensación (%)", "cfg-comp-rate", CURRENT_FORM_VALUES["cfg-comp-rate"]),
                                _config_input("Prima provisión (%)", "cfg-prima-rate", CURRENT_FORM_VALUES["cfg-prima-rate"]),
                                _config_input("Cesantías provisión (%)", "cfg-cesantias-rate", CURRENT_FORM_VALUES["cfg-cesantias-rate"]),
                                _config_input("Interés cesantías (%)", "cfg-ces-int-rate", CURRENT_FORM_VALUES["cfg-ces-int-rate"]),
                                _config_input("Vacaciones provisión (%)", "cfg-vac-rate", CURRENT_FORM_VALUES["cfg-vac-rate"]),
                                _config_input("Integral mínimo (SMMLV)", "cfg-integral-min-smmlv", CURRENT_FORM_VALUES["cfg-integral-min-smmlv"], step="1"),
                                _config_input("Factor base integral", "cfg-integral-base-factor", CURRENT_FORM_VALUES["cfg-integral-base-factor"]),
                                _config_input("Beneficios adicionales integral (%)", "cfg-integral-additional-benefits-rate", CURRENT_FORM_VALUES["cfg-integral-additional-benefits-rate"]),
                                _config_input("Umbral exoneración (SMMLV)", "cfg-exoneration-threshold", CURRENT_FORM_VALUES["cfg-exoneration-threshold"], step="1"),
                                _config_input("Tope IBC seg. social (SMMLV)", "cfg-security-cap", CURRENT_FORM_VALUES["cfg-security-cap"], step="1"),
                            ],
                        ),
                        html.Div(
                            className="fl-btn-row",
                            children=[
                                html.Button("Guardar configuración", id="save-config", n_clicks=0, disabled=True, className="fl-btn-primary"),
                                html.Button("Cancelar cambios", id="cancel-config-changes", n_clicks=0, disabled=True, className="fl-btn-secondary"),
                                html.Button("Restaurar valores por defecto", id="restore-default-config", n_clicks=0, className="fl-btn-ghost"),
                                html.Button(
                                    "Confirmar guardado",
                                    id="confirm-save-config",
                                    n_clicks=0,
                                    className="fl-btn-danger",
                                    style={"display": "none"},
                                ),
                                html.Div(id="save-config-status", className="fl-save-status"),
                            ],
                        ),
                    ],
                ),

                # Error area
                html.Div(id="error", className="fl-error-wrap"),

                # Results card
                html.Div(
                    className="fl-card",
                    children=[
                        html.H2("Resultado", className="fl-card-title"),
                        html.Div(id="summary"),
                        dash_table.DataTable(
                            id="table",
                            columns=[
                                {"name": "Concepto", "id": "concept"},
                                {"name": "Valor", "id": "value"},
                            ],
                            data=[],
                            style_table={
                                "borderRadius": "8px",
                                "overflow": "hidden",
                                "border": "1px solid #E0E0E0",
                            },
                            style_header={
                                "backgroundColor": "#F5F5F5",
                                "fontFamily": "'Segoe UI Variable', 'Segoe UI', sans-serif",
                                "fontWeight": "700",
                                "fontSize": "11px",
                                "textTransform": "uppercase",
                                "letterSpacing": "0.07em",
                                "color": "#616161",
                                "borderBottom": "2px solid #E0E0E0",
                                "padding": "10px 16px",
                            },
                            style_cell={
                                "textAlign": "left",
                                "padding": "10px 16px",
                                "fontSize": "14px",
                                "color": "#242424",
                                "fontFamily": "'Segoe UI Variable', 'Segoe UI', sans-serif",
                                "border": "none",
                                "borderBottom": "1px solid #F0F0F0",
                            },
                            style_data_conditional=[
                                {
                                    "if": {
                                        "filter_query": '{concept} = "Seguridad Social" || {concept} = "Parafiscales" || {concept} = "Prestaciones Sociales (Provisión)"'
                                    },
                                    "fontWeight": "700",
                                    "backgroundColor": "#EBF3FC",
                                    "color": "#0C3B5E",
                                    "fontSize": "11px",
                                    "textTransform": "uppercase",
                                    "letterSpacing": "0.05em",
                                },
                                {
                                    "if": {"filter_query": '{concept} = "TOTAL MENSUAL"'},
                                    "fontWeight": "700",
                                    "backgroundColor": "#F1FAF1",
                                    "color": "#107C10",
                                    "fontSize": "15px",
                                },
                                {
                                    "if": {"row_index": "odd"},
                                    "backgroundColor": "#FAFAFA",
                                },
                            ],
                        ),
                    ],
                ),
                    ],
                ),

                html.Div(
                    id="batch-section",
                    style={"display": "none"},
                    children=[
                        html.Div("Seccion 2 · Calculo masivo por Excel", className="fl-results-title"),
                        html.Div(
                            className="fl-card",
                            children=[
                                html.H2("Calculo masivo desde Excel", className="fl-card-title"),
                                html.P(
                                    "Carga un archivo .xlsx con columnas: nombre, documento, salario, tipo_contrato, nivel_arl.",
                                    className="fl-card-subtitle",
                                ),
                                html.Div(
                                    className="fl-btn-row",
                                    style={"marginTop": "0", "marginBottom": "12px"},
                                    children=[
                                        html.Button("Descargar plantilla", id="download-batch-template", n_clicks=0, className="fl-btn-ghost"),
                                        dcc.Download(id="batch-download-template"),
                                    ],
                                ),
                                dcc.Upload(
                                    id="batch-upload",
                                    children=html.Div([
                                        "Arrastra tu Excel aqui o ",
                                        html.Span("seleccionalo", style={"textDecoration": "underline", "fontWeight": "600"}),
                                    ]),
                                    multiple=False,
                                    accept=".xlsx",
                                    style={
                                        "width": "100%",
                                        "height": "70px",
                                        "lineHeight": "70px",
                                        "borderWidth": "1px",
                                        "borderStyle": "dashed",
                                        "borderRadius": "8px",
                                        "textAlign": "center",
                                        "marginBottom": "12px",
                                        "color": "#0C3B5E",
                                        "backgroundColor": "#F5FAFF",
                                    },
                                ),
                                html.Div(id="batch-status", className="fl-ibc-note"),
                                html.Div(id="batch-error", className="fl-error-wrap"),
                                html.Div(
                                    className="fl-btn-row",
                                    style={"marginBottom": "16px"},
                                    children=[
                                        html.Button("Descargar Resultado", id="download-batch-xlsx", n_clicks=0, className="fl-btn-primary"),
                                        dcc.Download(id="batch-download-xlsx"),
                                    ],
                                ),
                                html.Div(id="batch-summary"),
                                html.Div("DETALLE", className="fl-results-title"),
                                dash_table.DataTable(
                                    id="batch-table",
                                    columns=[
                                        {"name": "Nombre", "id": "nombre"},
                                        {"name": "Documento", "id": "documento"},
                                        {"name": "Tipo Contrato", "id": "tipo_contrato"},
                                        {"name": "Concepto", "id": "concepto"},
                                        {"name": "Valor", "id": "valor"},
                                    ],
                                    data=[],
                                    page_size=20,
                                    style_table={
                                        "borderRadius": "8px",
                                        "overflow": "auto",
                                        "border": "1px solid #E0E0E0",
                                        "maxHeight": "500px",
                                        "marginBottom": "16px",
                                    },
                                    style_header={
                                        "backgroundColor": "#F5F5F5",
                                        "fontFamily": "'Segoe UI Variable', 'Segoe UI', sans-serif",
                                        "fontWeight": "700",
                                        "fontSize": "11px",
                                        "textTransform": "uppercase",
                                        "letterSpacing": "0.07em",
                                        "color": "#616161",
                                        "borderBottom": "2px solid #E0E0E0",
                                        "padding": "10px 16px",
                                    },
                                    style_cell={
                                        "textAlign": "left",
                                        "padding": "10px 16px",
                                        "fontSize": "13px",
                                        "color": "#242424",
                                        "fontFamily": "'Segoe UI Variable', 'Segoe UI', sans-serif",
                                        "border": "none",
                                        "borderBottom": "1px solid #F0F0F0",
                                        "whiteSpace": "normal",
                                        "height": "auto",
                                    },
                                    style_data_conditional=[
                                        {
                                            "if": {"row_index": "odd"},
                                            "backgroundColor": "#FAFAFA",
                                        }
                                    ],
                                ),
                                html.Div("Subtotales por tipo de contrato", className="fl-results-title"),
                                dash_table.DataTable(
                                    id="batch-subtotal-contract-table",
                                    columns=[
                                        {"name": "Tipo Contrato", "id": "tipo_contrato"},
                                        {"name": "Subtotal", "id": "subtotal"},
                                    ],
                                    data=[],
                                    style_table={
                                        "borderRadius": "8px",
                                        "overflow": "hidden",
                                        "border": "1px solid #E0E0E0",
                                        "marginBottom": "16px",
                                    },
                                    style_header={
                                        "backgroundColor": "#F5F5F5",
                                        "fontFamily": "'Segoe UI Variable', 'Segoe UI', sans-serif",
                                        "fontWeight": "700",
                                        "fontSize": "11px",
                                        "textTransform": "uppercase",
                                        "letterSpacing": "0.07em",
                                        "color": "#616161",
                                        "borderBottom": "2px solid #E0E0E0",
                                        "padding": "10px 16px",
                                    },
                                    style_cell={
                                        "textAlign": "left",
                                        "padding": "10px 16px",
                                        "fontSize": "13px",
                                        "color": "#242424",
                                        "fontFamily": "'Segoe UI Variable', 'Segoe UI', sans-serif",
                                        "border": "none",
                                        "borderBottom": "1px solid #F0F0F0",
                                    },
                                ),
                                html.Div("Subtotales por bloque", className="fl-results-title"),
                                dash_table.DataTable(
                                    id="batch-subtotal-category-table",
                                    columns=[
                                        {"name": "Bloque", "id": "bloque"},
                                        {"name": "Subtotal", "id": "subtotal"},
                                    ],
                                    data=[],
                                    style_table={
                                        "borderRadius": "8px",
                                        "overflow": "hidden",
                                        "border": "1px solid #E0E0E0",
                                        "marginBottom": "16px",
                                    },
                                    style_header={
                                        "backgroundColor": "#F5F5F5",
                                        "fontFamily": "'Segoe UI Variable', 'Segoe UI', sans-serif",
                                        "fontWeight": "700",
                                        "fontSize": "11px",
                                        "textTransform": "uppercase",
                                        "letterSpacing": "0.07em",
                                        "color": "#616161",
                                        "borderBottom": "2px solid #E0E0E0",
                                        "padding": "10px 16px",
                                    },
                                    style_cell={
                                        "textAlign": "left",
                                        "padding": "10px 16px",
                                        "fontSize": "13px",
                                        "color": "#242424",
                                        "fontFamily": "'Segoe UI Variable', 'Segoe UI', sans-serif",
                                        "border": "none",
                                        "borderBottom": "1px solid #F0F0F0",
                                    },
                                ),
                            ],
                        ),
                    ],
                ),
            ],
        ),
    ],
)


@app.callback(
    Output("individual-section", "style"),
    Output("batch-section", "style"),
    Output("active-mode-indicator", "children"),
    Input("calculation-mode", "value"),
)
def toggle_calculation_mode(mode: str):
    if mode == "batch":
        return {"display": "none"}, {"display": "block"}, "Masivo Excel activo"
    return {"display": "block"}, {"display": "none"}, "Individual activo"


@app.callback(
    Output("config-panel", "style"),
    Input("toggle-config", "n_clicks"),
)
def toggle_config_panel(n_clicks: int):
    if n_clicks and n_clicks % 2 == 1:
        return {"display": "block"}
    return {"display": "none"}


@app.callback(
    Output("config-dirty-indicator", "children"),
    Output("config-dirty-indicator", "style"),
    Output("save-config", "disabled"),
    Output("cancel-config-changes", "disabled"),
    Input("current-config-store", "data"),
    *[Input(field_id, "value") for field_id in CONFIG_FIELD_IDS],
)
def toggle_config_actions(current_config: dict[str, float | int], *form_values):
    current_form_values = _form_values_from_args(form_values)
    has_changes = current_form_values != current_config
    if has_changes:
        return (
            "⚠ Tienes cambios sin guardar",
            {
                "fontWeight": "600", "fontSize": "12px", "color": "#BC4B09",
                "background": "#FFF4CE", "border": "1px solid #F9C97C",
                "padding": "3px 10px", "borderRadius": "99px",
                "display": "inline-flex", "alignItems": "center", "marginBottom": "16px",
            },
            False,
            False,
        )
    return (
        "✓ Configuración al día",
        {
            "fontWeight": "600", "fontSize": "12px", "color": "#107C10",
            "background": "#F1FAF1", "border": "1px solid #A7D7A8",
            "padding": "3px 10px", "borderRadius": "99px",
            "display": "inline-flex", "alignItems": "center", "marginBottom": "16px",
        },
        True,
        True,
    )


@app.callback(
    [Output(field_id, "value") for field_id in CONFIG_FIELD_IDS]
    + [
        Output("save-config-status", "children", allow_duplicate=True),
        Output("confirm-save-config", "style", allow_duplicate=True),
    ],
    Input("cancel-config-changes", "n_clicks"),
    Input("restore-default-config", "n_clicks"),
    State("current-config-store", "data"),
    State("baseline-config-store", "data"),
    prevent_initial_call=True,
)
def reset_config_form(
    cancel_clicks: int,
    restore_clicks: int,
    current_config: dict[str, float | int],
    baseline_config: dict[str, float | int],
):
    del cancel_clicks, restore_clicks
    hidden_confirm_style = {"display": "none"}
    trigger_id = ctx.triggered_id

    if trigger_id == "cancel-config-changes":
        values = [current_config[field_id] for field_id in CONFIG_FIELD_IDS]
        return values + ["Cambios descartados", hidden_confirm_style]

    values = [baseline_config[field_id] for field_id in CONFIG_FIELD_IDS]
    return values + ["Valores por defecto cargados. Guarda para aplicar.", hidden_confirm_style]


@app.callback(
    Output("save-config-status", "children"),
    Output("confirm-save-config", "style"),
    Output("current-config-store", "data"),
    Input("save-config", "n_clicks"),
    Input("confirm-save-config", "n_clicks"),
    State("current-config-store", "data"),
    *[State(field_id, "value") for field_id in CONFIG_FIELD_IDS],
)
def save_config(
    save_clicks: int,
    confirm_clicks: int,
    current_config: dict[str, float | int],
    *form_values,
):
    hidden_confirm_style = {"display": "none"}
    visible_confirm_style = {}
    form_values_dict = _form_values_from_args(form_values)
    has_changes = form_values_dict != current_config

    if (save_clicks or 0) == 0 and (confirm_clicks or 0) == 0:
        return "", hidden_confirm_style, current_config

    trigger_id = ctx.triggered_id
    if trigger_id == "save-config":
        if not has_changes:
            return "No hay cambios para guardar", hidden_confirm_style, current_config
        return (
            "Presiona 'Confirmar guardado' para aplicar estos cambios en la configuracion de calculos.",
            visible_confirm_style,
            current_config,
        )

    if not has_changes:
        return "No hay cambios para guardar", hidden_confirm_style, current_config

    try:
        updated_rates = _build_rates_from_form_values(form_values_dict)
        save_rates(DEFAULT_YEAR, updated_rates)
        return "Configuracion de calculos guardada correctamente", hidden_confirm_style, form_values_dict
    except Exception as error:  # pylint: disable=broad-except
        return f"Error guardando configuracion: {error}", hidden_confirm_style, current_config


@app.callback(
    Output("error", "children"),
    Output("summary", "children"),
    Output("table", "data"),
    Input("calculate", "n_clicks"),
    State("salary", "value"),
    State("salary-type", "value"),
    State("risk-level", "value"),
)
def on_calculate(n_clicks: int, salary: int, salary_type: str, risk_level: int):
    if n_clicks == 0:
        return "", "", []

    try:
        request = CalculationRequest(
            monthly_salary=int(salary),
            salary_type=salary_type,
            risk_level=int(risk_level),
            year=DEFAULT_YEAR,
            apply_transport_subsidy=True,
        )
        result = compute_labor_cost(request)
    except Exception as error:  # pylint: disable=broad-except
        return str(error), "", []

    ibc_text = (
        f"⚡ IBC topado a 25 SMMLV ({_money(result.social_security['contribution_cap'])})"
        if result.social_security.get("raw_contribution_base", 0)
        > result.social_security.get("contribution_base", 0)
        else f"ℹ IBC utilizado: {_money(result.social_security['contribution_base'])}"
    )

    summary = html.Div([
        html.Div(
            className="fl-metrics-grid",
            children=[
                html.Div(
                    className="fl-metric-card",
                    children=[
                        html.Div("Costo Mensual", className="fl-metric-label"),
                        html.Div(_money(result.monthly_total_cost), className="fl-metric-value"),
                        html.Div("Costo total para el empleador", className="fl-metric-note"),
                    ],
                ),
                html.Div(
                    className="fl-metric-card",
                    children=[
                        html.Div("Costo Anual", className="fl-metric-label"),
                        html.Div(_money(result.annual_total_cost), className="fl-metric-value"),
                        html.Div("Proyección estimada a 12 meses", className="fl-metric-note"),
                    ],
                ),
            ],
        ),
        html.Div(ibc_text, className="fl-ibc-note"),
        html.Div("Detalle de costos", className="fl-results-title"),
    ])

    def _row(concept: str, amount: int | float) -> dict | None:
        return {"concept": concept, "value": _money(amount)} if amount else None

    security_items = [
        _row("Salud empresa" + (" (EXENTO Art.114-1 ET)" if result.social_security.get("health_exempt") else ""), result.social_security["health"]),
        _row("Pension empresa", result.social_security["pension"]),
        _row("ARL", result.social_security["arl"]),
    ]
    security_items = [r for r in security_items if r]

    parafiscales_items = [
        _row("SENA" + (" (EXENTO Art.114-1 ET)" if result.parafiscales.get("sena_icbf_exempt") else ""), result.parafiscales["sena"]),
        _row("ICBF" + (" (EXENTO Art.114-1 ET)" if result.parafiscales.get("sena_icbf_exempt") else ""), result.parafiscales["icbf"]),
        _row("Caja compensacion", result.parafiscales["compensation_fund"]),
    ]
    parafiscales_items = [r for r in parafiscales_items if r]

    benefits_items = [
        _row("Prima", result.benefits.get("prima", 0)),
        _row("Cesantias", result.benefits.get("cesantias", 0)),
        _row("Interes cesantias", result.benefits.get("cesantias_interest", 0)),
        _row("Vacaciones", result.benefits.get("vacations", 0)),
    ]
    benefits_items = [r for r in benefits_items if r]

    rows = []
    if result.base_salary:
        rows.append({"concept": "Salario base", "value": _money(result.base_salary)})
    if result.transport_subsidy:
        rows.append({"concept": "Subsidio transporte", "value": _money(result.transport_subsidy)})
    if security_items:
        rows.append({"concept": "Seguridad Social", "value": ""})
        rows.extend(security_items)
    if parafiscales_items:
        rows.append({"concept": "Parafiscales", "value": ""})
        rows.extend(parafiscales_items)
    if benefits_items:
        rows.append({"concept": "Prestaciones Sociales (Provisión)", "value": ""})
        rows.extend(benefits_items)
    rows.append({"concept": "TOTAL MENSUAL", "value": _money(result.monthly_total_cost)})

    return "", summary, rows


@app.callback(
    Output("batch-error", "children"),
    Output("batch-status", "children"),
    Output("batch-table", "data"),
    Output("batch-summary", "children"),
    Output("batch-subtotal-contract-table", "data"),
    Output("batch-subtotal-category-table", "data"),
    Input("batch-upload", "contents"),
)
def on_batch_upload(contents: str | None):
    if not contents:
        return "", "", [], "", [], []

    try:
        employees = _parse_batch_excel(contents)
        long_rows: list[dict[str, Any]] = []
        failed_rows: list[dict[str, Any]] = []
        successful_employees = 0

        for employee in employees:
            try:
                request = CalculationRequest(
                    monthly_salary=int(employee["salario"]),
                    salary_type=employee["tipo_contrato"],
                    risk_level=int(employee["nivel_arl"]),
                    year=DEFAULT_YEAR,
                    apply_transport_subsidy=True,
                )
                result = compute_labor_cost(request)
                long_rows.extend(
                    _extract_concept_rows(
                        employee_name=employee["nombre"],
                        document=employee["documento"],
                        contract_type=employee["tipo_contrato"],
                        result=result,
                    )
                )
                successful_employees += 1
            except Exception as row_error:  # pylint: disable=broad-except
                failed_rows.append({
                    "row_number": int(employee["row_number"]),
                    "name": employee["nombre"],
                    "error": str(row_error),
                })

        _, contract_subtotals, category_subtotals, total_value = _batch_subtotals(long_rows)
        summary = _batch_summary_components(
            total_rows_input=len(employees),
            successful_employees=successful_employees,
            failed_employees=len(failed_rows),
            total_value=total_value,
        )
        status = f"Archivo procesado: {len(employees)} empleados · {len(long_rows)} filas de conceptos"
        if failed_rows:
            status = f"{status} · {len(failed_rows)} empleados omitidos por validacion"
            error_preview = _grouped_failure_message(failed_rows)
            return error_preview, status, long_rows, summary, contract_subtotals, category_subtotals

        return "", status, long_rows, summary, contract_subtotals, category_subtotals
    except Exception as error:  # pylint: disable=broad-except
        return str(error), "", [], "", [], []


@app.callback(
    Output("batch-download-template", "data"),
    Input("download-batch-template", "n_clicks"),
    prevent_initial_call=True,
)
def download_batch_template(n_clicks: int):
    if n_clicks <= 0:
        return no_update

    return dcc.send_bytes(_write_batch_template_xlsx, "plantilla_carga_empleados.xlsx")


@app.callback(
    Output("batch-download-xlsx", "data"),
    Input("download-batch-xlsx", "n_clicks"),
    State("batch-table", "data"),
    prevent_initial_call=True,
)
def download_batch_xlsx(n_clicks: int, rows: list[dict[str, Any]]):
    if n_clicks <= 0 or not rows:
        return no_update

    return dcc.send_bytes(lambda output: _write_batch_xlsx(output, rows), "resultado_conceptos_largo.xlsx")


if __name__ == "__main__":
    app.run_server(debug=True, host="127.0.0.1", port=8050)
