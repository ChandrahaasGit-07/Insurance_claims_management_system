# ClaimFlow Rule-Based + NLP Assistant

A lightweight insurance claims assistant that replaces RAG/LLM retrieval with deterministic business rules and lightweight NLP.

Flow: React -> FastAPI -> JWT -> input normalization -> rule-based intent detection -> TF-IDF NLP fallback -> claim ownership check -> JSON claim data -> deterministic response.

No FAISS, Sentence Transformers, Gemini, embeddings, vector DB, or external LLM is required.

## Backend
```powershell
cd backend
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```
Open http://localhost:8000/docs

## Frontend
```powershell
cd frontend
npm install
npm run dev
```
Open http://localhost:5173

Demo: demo.user / Demo@123

Example: `What is the status of my claim CLM-1001?`

## Enterprise next steps
Replace JSON with PostgreSQL, demo JWT with enterprise SSO/OAuth2, add audit logging, rule versioning, monitoring, rate limiting and human escalation.
