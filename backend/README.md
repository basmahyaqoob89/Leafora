# Leafora Backend

The Leafora backend receives plant leaf images from the frontend, preprocesses them, predicts one of 38 PlantVillage classes using a trained EfficientNetB0 model, and adds structured care guidance using Gemini.

Built with **Python, FastAPI, TensorFlow / Keras, Pillow and NumPy**.

## 1. Structure

```text
backend/
├── app/
│   ├── main.py            # FastAPI app, validation, CORS, endpoints
│   ├── model.py           # Model loading and prediction
│   ├── preprocessing.py   # RGB conversion and 224x224 resize
│   └── advice.py          # Gemini advice, fallback, and cache
├── model/
│   ├── efficientnetb0_plant.keras
│   └── class_labels.json
├── requirements.txt
└── README.md
```

| File | Purpose |
| --- | --- |
| `main.py` | Defines `/`, `/health` and `/predict`; validates uploads; attaches advice to the result. |
| `preprocessing.py` | Converts images to RGB, resizes to 224 × 224, adds a batch dimension. |
| `model.py` | Loads EfficientNetB0 and the 38 class labels, then returns the top prediction and confidence. |
| `advice.py` | Requests five short text sections from Gemini, caches them per disease, and falls back safely. |
| `class_labels.json` | Maps model output indices to PlantVillage class names. |

## 2. Setup

Use a Python version supported by the TensorFlow release in `requirements.txt`. A virtual environment is recommended.

```sh
cd backend
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\Activate.ps1
python3 -m pip install -r requirements.txt
uvicorn app.main:app --reload
```

The server runs at `http://127.0.0.1:8000`. Interactive docs: `http://127.0.0.1:8000/docs`.

> The `.keras` model was saved with a newer Keras than some Python 3.9 environments can load. If startup fails with `quantization_config`, either use Python 3.11+ with a matching Keras or use a model export compatible with the installed Keras version.

## 3. Gemini configuration (optional)

Create `backend/.env` with a free Gemini API key:

```env
GEMINI_API_KEY=your_key_here
```

`.env` is gitignored and must never be committed. The model used is `gemini-3.5-flash-lite`.

If the key is absent, invalid, or Gemini is slow/unavailable, `advice.py` returns generic but safe text for all five sections. The API always succeeds.

## 4. Endpoints

### `GET /health`

```sh
curl http://127.0.0.1:8000/health
```

```json
{"status":"healthy"}
```

### `POST /predict`

Request: `multipart/form-data`, field name `file`, max 10 MB.

```sh
curl -X POST "http://127.0.0.1:8000/predict" -F "file=@leaf.jpg"
```

Example response:

```json
{
  "disease": "Tomato___Early_blight",
  "confidence": 87.14,
  "advice": {
    "organic": ["...", "..."],
    "chemical": ["...", "..."],
    "prevention": ["...", "..."]
  },
  "fieldObservations": ["...", "..."],
  "careRecommendations": ["...", "..."]
}
```

| Field | Description |
| --- | --- |
| `disease` | Predicted class name, one of 38 PlantVillage labels. |
| `confidence` | Probability for the predicted class, 0–100. |
| `advice` | Organic, chemical and prevention treatment suggestions. |
| `fieldObservations` | Guidance on what to look for to confirm the condition. |
| `careRecommendations` | General care advice while the plant recovers. |

The observation and care sections are generated from the **predicted label**, not from direct visual inspection by Gemini.

### Validation

Requests are rejected when the file is missing, empty, larger than 10 MB, or cannot be opened as a supported image. Errors return HTTP 400, 413 or 422.

## 5. Frontend integration

Create `.env.local` in the project root:

```env
VITE_API_BASE_URL=http://127.0.0.1:8000
VITE_PREDICT_PATH=/predict
```

Restart Vite after changing these values. The frontend sends the image in the `file` field and reads `disease`, `confidence`, `advice`, `fieldObservations` and `careRecommendations`.

CORS in `main.py` allows `http://localhost:5173`. Update the allowed origin if the frontend uses another host or port.

## 6. Notes

- Keep the trained model and class-label map in `backend/model/`.
- Class order in `class_labels.json` must match the model's training order.
- Images are resized to 224 × 224 with the same TensorFlow resize operation used in training.
- Never commit `.env`, virtual environments, model patches or credentials.
