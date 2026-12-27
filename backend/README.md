# Twiggy Genie — backend starter

## 1. Create a virtual environment

Windows PowerShell:
```powershell
cd backend
py -m venv .venv
.venv\Scripts\Activate.ps1
```

macOS/Linux:
```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
```

## 2. Install packages
```bash
pip install -r requirements.txt
```

## 3. Seed the real challenge dataset
```bash
python seed.py
```

Expected message: `Seeded 120 restaurants and 3000 dishes.`

## 4. Start the API
```bash
uvicorn app.main:app --reload
```

Open http://127.0.0.1:8000/docs for interactive API documentation.

## 5. Create an evaluator token
Use the Swagger UI or run:
```bash
curl -X POST http://127.0.0.1:8000/api/eval/token ^
  -H "Content-Type: application/json" ^
  -d "{\"diet\":\"veg\",\"allergens\":[\"peanut\"],\"city\":\"Bengaluru\",\"budget\":300}"
```

Copy the returned token. In Swagger, click **Authorize** and enter:
`Bearer YOUR_TOKEN`

Then test:
- `GET /api/me`
- `GET /api/restaurants`
- `GET /api/restaurants/R001/menu`

## Important
This is Phase 1: catalogue, seed data, and evaluation-token authentication. It is not yet the full required submission. Next phases add registration/login, carts, order lifecycle, confirmation IDs, guardrails, MCP tools, Genie, and evaluation automation.

For local development this starter uses SQLite. Before deployment and multi-instance use, configure PostgreSQL with `DATABASE_URL` and a strong `JWT_SECRET`.
