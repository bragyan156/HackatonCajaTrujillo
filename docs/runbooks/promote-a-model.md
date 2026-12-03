# Promote a model

Model versions have a stage: `staging`, `production`, or `archived`. Inference uses the `production` version; its cached model is swapped when a new version is promoted. Artifacts live in the `datasets` bucket at `models/{model_id}/{version}/model.joblib`.

## From the web app

Open the model registry screen, check the version's metrics, then use **Promote** (or **Archive**).

## From the API

```bash
curl -X POST "$API/api/v1/models/<model_id>/versions/<version>/promote" \
  -H "Authorization: Bearer $TOKEN"
curl -X POST "$API/api/v1/models/<model_id>/versions/<version>/archive" \
  -H "Authorization: Bearer $TOKEN"
```

Both return the updated model version. Promotion requires an authorized role (see `docs/architecture.md`, auth flow).

## Verify

- `GET /api/v1/models` shows the new stage.
- `POST /api/v1/inference/predict` returns `model_version` equal to the promoted version.

Roll back by promoting the previous version.
