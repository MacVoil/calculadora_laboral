from __future__ import annotations

import os
import sys
from typing import Any

from dash import Dash, Input, Output, State, ctx, dash_table, dcc, html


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
            ],
        ),

        # ── Main content ─────────────────────────────────────────────────────
        html.Main(
            className="fl-content",
            children=[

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
    ],
)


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


if __name__ == "__main__":
    app.run_server(debug=True, host="127.0.0.1", port=8050)
