# Calculadora Laboral Colombia (MVP)

MVP para calcular costo empresa por empleado en Colombia con:

- Seguridad social (salud, pension, ARL)
- Parafiscales (SENA, ICBF, caja de compensacion)
- Prestaciones sociales como provision mensual (prima, cesantias, intereses, vacaciones)

Soporta salario ordinario e integral.

## Requisitos

- Python 3.11+

## Instalacion

```bash
pip install -r requirements.txt
```

## Ejecutar API

```bash
uvicorn backend.app.main:app --reload
```

API en http://127.0.0.1:8000

## Ejecutar App Local (Dash)

```bash
python frontend/app.py
```

Interfaz en http://127.0.0.1:8050

## Ejecutar pruebas

```bash
pytest -q
```

## Notas del MVP

- Salario integral se valida contra umbral minimo de 13 SMMLV.
- En salario integral no se provisionan prestaciones adicionales en este MVP.
- Parametros normativos son editables por ano en `backend/app/config/rates/2026.json`.
