# Leafora

Leafora is a full-stack plant leaf health prototype. A React frontend lets visitors explore the Botanical Observatory, upload a leaf image, and export a Herbarium Report. A FastAPI backend preprocesses the image, classifies it with a trained EfficientNetB0 model into one of 38 PlantVillage classes, and adds AI-generated care guidance using Gemini.

The app works in two modes:

| Mode | When it is used | Output |
| --- | --- | --- |
| Illustrative | No backend configured, or **Try a sample leaf** | Fixed demo result, clearly labelled as illustrative |
| Live | A real uploaded file with `VITE_API_BASE_URL` set | Real model prediction plus Gemini advice |

## Technology stack

| Area | Tools |
| --- | --- |
| Frontend | React, React DOM, TypeScript, React Router, Vite |
| Styling and UI | Tailwind CSS, custom botanical CSS, Ant Design, Lucide React, Motion |
| Requests and state | Axios, TanStack React Query |
| PDF export | jsPDF |
| Backend | Python, FastAPI, TensorFlow / Keras, Pillow, NumPy |
| AI guidance | Gemini Developer API (`gemini-3.5-flash-lite`), with a built-in fallback |

## Project structure

    .
    ├── backend/
    │   ├── app/
    │   │   ├── main.py            # FastAPI endpoints, validation, CORS
    │   │   ├── model.py           # EfficientNetB0 loading and inference
    │   │   ├── preprocessing.py   # RGB conversion and 224x224 resize
    │   │   └── advice.py          # Gemini advice, fallback, and cache
    │   ├── model/
    │   │   ├── efficientnetb0_plant.keras
    │   │   └── class_labels.json  # 38 PlantVillage class labels
    │   ├── requirements.txt
    │   └── .env                   # Local Gemini key (gitignored, not committed)
    ├── public/images/             # Sample leaf, brand mark, homepage images
    ├── reference/                 # Original standalone HTML prototype
    ├── src/
    │   ├── api/                   # Axios client, endpoints, API and mock services
    │   ├── config/                # Ant Design theme and model coverage data
    │   ├── hooks/                 # Diagnosis mutation and report cache key
    │   ├── pages/                 # Homepage and Herbarium Report
    │   ├── sections/              # Homepage sections, including the Observatory
    │   ├── types/                 # Diagnosis and report TypeScript contracts
    │   ├── utils/                 # Report formatting and PDF export
    │   ├── App.tsx
    │   └── main.tsx
    ├── .env.example               # Optional frontend API configuration template
    └── package.json

## Getting started

Use Node.js 20.19+ on the Node 20 line, or Node.js 22.12+ with npm. The project was checked with Node.js 24 and npm 11. The backend was checked with Python 3.9 and the pinned TensorFlow release in `backend/requirements.txt`.

### 1. Start the backend

```sh
cd backend
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\Activate.ps1
python3 -m pip install -r requirements.txt
uvicorn app.main:app --reload
```

Check it:

```sh
curl http://127.0.0.1:8000/health
# {"status":"healthy"}
```

Interactive API docs are available at `http://127.0.0.1:8000/docs`.

### 2. Configure and start the frontend

In the project root:

```sh
cp .env.example .env.local
```

Edit `.env.local`:

```env
VITE_API_BASE_URL=http://127.0.0.1:8000
VITE_PREDICT_PATH=/predict
```

Then:

```sh
npm ci
npm run dev
```

Open the URL printed by Vite, normally `http://localhost:5173`. Restart Vite after changing environment variables.

## Configuration

### Frontend `.env.local`

| Variable | Meaning |
| --- | --- |
| `VITE_API_BASE_URL` | Backend base URL. Leave blank to use the illustrative demo. |
| `VITE_PREDICT_PATH` | Prediction route. Defaults to `/predict`. |

Vite exposes `VITE_*` values to the browser, so never put API keys here.

### Backend `backend/.env` (optional)

Create this file locally to enable real Gemini advice:

```env
GEMINI_API_KEY=your_free_gemini_api_key
```

The file is gitignored. If the key is missing, invalid, or the service is slow, the API automatically returns safe generic advice instead, so the demo never breaks.

## API contract

### `POST /predict`

Request: `multipart/form-data` with field `file`, max 10 MB, JPG/PNG/WebP.

```sh
curl -X POST "http://127.0.0.1:8000/predict" -F "file=@leaf.jpg"
```

Response:

```json
{
  "disease": "Tomato___Early_blight",
  "confidence": 87.14,
  "advice": {
    "organic": ["..."],
    "chemical": ["..."],
    "prevention": ["..."]
  },
  "fieldObservations": ["..."],
  "careRecommendations": ["..."]
}
```

`confidence` is a percentage from 0 to 100. The frontend divides it by 100 for display. The response is validated in [`src/api/plantApi.ts`](src/api/plantApi.ts) before being handed to the report.

Other endpoints:

| Endpoint | Purpose |
| --- | --- |
| `GET /` | Welcome message |
| `GET /health` | Health check |
| `GET /docs` | Interactive FastAPI documentation |

## Implemented features

- Responsive homepage with Our Story, model coverage, an animated How It Works timeline, and the Botanical Observatory.
- Coverage panel describing the 38 PlantVillage plant health classes used by the trained model.
- Leaf image selection and drag-and-drop with preview, type/size validation, replace and remove controls, and an illustrated sample.
- Inspection progress state and a Herbarium Report with specimen details, prediction, confidence, field observations, care notes, and organic, chemical and prevention advice cards.
- Gemini advice layer with per-disease caching and a safe fallback.
- Client-side PDF download and separate browser print action.

### Routes

| URL | Behavior |
| --- | --- |
| `/` | Homepage |
| `/#coverage` | Model coverage |
| `/#features` | Botanical Observatory |
| `/report` | Herbarium Report for the current session |
| Other paths | Redirect to the homepage |

## Diagnosis workflow

1. Open the Observatory and select a JPG, JPEG, PNG or WebP image up to 10 MB, or choose **Try a sample leaf**.
2. Click **Begin optical inspection**. The frontend sends a multipart POST to `/predict` for real uploads, or uses the local mock for sample/illustrative mode.
3. The backend validates the image, converts it to RGB, resizes it to 224 × 224, runs EfficientNetB0, and maps the output index to one of 38 class labels.
4. The advice module requests five short text sections from Gemini and caches them by disease name. If Gemini is unavailable, generic advice is used.
5. The frontend stores the result and preview in the in-memory React Query cache, navigates to `/report`, and renders all five sections.
6. Use **Download PDF** or **Print Report** to export. Opening `/report` after a full reload shows a link back to the Observatory because the report is session-only.

## Verification performed

- `npm run typecheck` passes.
- `python -m py_compile` passes for the backend modules.
- `/health` returns 200 OK.
- Real PlantVillage images were classified correctly, for example `Tomato___Early_blight` at 87.14% confidence.
- End-to-end latency for three fresh predictions: 3.49 s cold start, then 1.83 s and 1.78 s (1.80 s steady-state average).
- Repeated predictions for the same disease drop to about 0.1 s because advice is cached.
- Print Report and Download PDF were verified in the browser.

## Build and deployment

```sh
npm run typecheck
npm run build
npm run preview
```

The build writes a static bundle to `dist/`. Serve `index.html` for application routes such as `/report`. Set the API URL in the build environment when deploying a connected frontend. Keep the backend, model weights and credentials server-side.

Commit source files, `package-lock.json` and `.env.example`. Keep `node_modules/`, `dist/`, virtual environments, local `.env` files, model patches, and credentials out of Git.
