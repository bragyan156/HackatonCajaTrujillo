# Risk model API contract (model 1: climate risk)

This is what the CajaTrujillo platform sends to, and expects from, the externally deployed climate-risk model. The platform does not train or run the model: its API (`apps/api`) calls this service and shows the answer in the "Monitor de riesgos" screen.

Model 1 predicts `prob_emergencia_lluvias` per district (`ubigeo`), see `desafios/informe_datos_cliente.md`. It covers the `rainfall` hazard only for now. A second model will get its own contract.

The code that implements the client is `packages/core/src/core/modules/risk/infrastructure/adapters/http_risk_model.py`. Anything not written here is not sent or parsed.

## Endpoint

```
POST {RISK_MODEL_API_URL}/v1/forecast
Authorization: Bearer <RISK_MODEL_API_KEY>      (only when a key is configured)
Content-Type: application/json
```

### Request body

```json
{
  "ubigeos": ["130101", "130105"],
  "hazard": "rainfall",
  "horizon_days": 30,
  "as_of": "2026-12-03"
}
```

| Field | Type | Notes |
| --- | --- | --- |
| `ubigeos` | string[] | 1 to 50 distinct INEI district codes, exactly 6 digits each (leading zeros kept). |
| `hazard` | string | `rainfall`. The platform also knows `flood` and `wind`, but it only asks for hazards the model covers. |
| `horizon_days` | integer | `7`, `15` or `30`: days ahead of `as_of`. |
| `as_of` | string | ISO date (`YYYY-MM-DD`) of the reference day; the forecast starts the day after. |

### Response body (200)

```json
{
  "model_version": "lluvias-2026.12",
  "generated_at": "2026-12-03T06:00:00Z",
  "forecasts": [
    {
      "ubigeo": "130101",
      "probability": 0.42,
      "window_start": "2026-12-21",
      "window_end": "2026-12-29",
      "confidence": "medium",
      "signals": ["Accumulated rainfall above the historical 90th percentile"],
      "series": [{ "date": "2026-12-04", "probability": 0.05 }]
    }
  ]
}
```

| Field | Required | Notes |
| --- | --- | --- |
| `model_version` | yes | Non-empty. Shown in the UI as "modelo {model_version}". |
| `generated_at` | yes | ISO 8601 date-time. |
| `forecasts[].ubigeo` | yes | One entry for every requested ubigeo. Extra entries are ignored; a missing one is an error. |
| `forecasts[].probability` | yes | Number from 0 to 1: probability of the hazard affecting the district within the horizon (`prob_emergencia_lluvias`). |
| `forecasts[].window_start`, `window_end` | yes | ISO dates of the estimated window of the event. |
| `forecasts[].confidence` | yes | `high`, `medium` or `low`. |
| `forecasts[].signals` | no | Short human-readable reasons, shown in the agency detail. Spanish is what the UI shows. Default `[]`. |
| `forecasts[].series` | no | Daily probability, one point per day of the horizon, for the evolution chart. Default `[]` (the chart is hidden). |

### Errors and what the platform does

| Model answers | Platform behaviour |
| --- | --- |
| 401, 403 | `502 risk_model_failed`: "The risk model API key was rejected". |
| 404, 422 | Treated as "hazard or input not covered": `422 hazard_not_supported`; the screen says the hazard has no model yet. |
| 429 | `503 risk_model_unavailable`: rate limited, retry later. |
| Any other status 400 or higher | `502 risk_model_failed`: "The risk model failed (<status>)". |
| Network error, timeout (`RISK_MODEL_TIMEOUT_SECONDS`, default 20 s) | `503 risk_model_unavailable`. |
| 200 with a body that is not JSON, misses a field, has a probability outside 0 to 1, an unknown `confidence`, or no forecast for a requested ubigeo | `502 risk_model_failed`: "The risk model returned data in an unexpected shape". |

The platform does not retry. Successful answers are cached in memory for `RISK_FORECAST_CACHE_SECONDS` (default 300) per hazard, horizon, set of ubigeos and day; nothing is stored in a database.

### Health check (suggested)

```
GET {RISK_MODEL_API_URL}/v1/health   ->   200 {"status": "ok"}
```

The platform does not call it today; it is for the deployment's own monitoring.

## How to switch it on

1. Deploy the model behind the API above.
2. In the API's environment (`.env`, see `.env.example`), set `RISK_MODEL_API_URL` (base URL, without `/v1/forecast`) and, if the service requires it, `RISK_MODEL_API_KEY`.
3. Restart the API. It logs `Risk forecasts come from the model API at <url>`.
4. Open the Monitor de riesgos: the eyebrow now reads "modelo {model_version}" instead of "modelo simulado".

With `RISK_MODEL_API_URL` empty, the API answers with a deterministic simulated model (`source: "simulated"`) so the screens keep working.

## What the platform exposes

`GET /api/v1/risk/forecast?hazard=rainfall&horizon_days=30&ubigeo=130101&ubigeo=130105` returns `{ "data": { hazard, horizon_days, generated_at, model_version, source, forecasts } }` where `source` is `model` or `simulated`; `GET /api/v1/risk/hazards` lists the hazards the configured model covers. See `/openapi.json`.
