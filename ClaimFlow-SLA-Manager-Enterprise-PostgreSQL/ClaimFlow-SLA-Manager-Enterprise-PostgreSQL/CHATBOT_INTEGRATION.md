# ClaimFlow Claims Assistant Integration

The existing ClaimFlow claimant dashboard logic is unchanged. The Rule + NLP chatbot has been integrated as a floating assistant on the claimant dashboard.

## What was added

- `Frontend/src/pages/Chatbot.jsx` - floating chat button and chat panel.
- `Frontend/src/pages/Chatbot.css` - chatbot UI styling.
- `Backend/app/routers/chat.py` - authenticated `/api/v1/chat` endpoint.
- `Backend/app/services/chat_service.py` - chatbot response logic integrated with ClaimFlow's real PostgreSQL claims store.
- `Backend/app/nlp/` - the original normalizer and TF-IDF/rule-based intent classifier.
- `Backend/app/schemas/chat.py` - chat request/response models.
- `Backend/data/chatbot_rules.json` - chatbot rules copied from the working bot.
- `scikit-learn` added to `Backend/requirements.txt`.

## Authentication/data integration

The standalone chatbot login was not added to the ClaimFlow UI. The chatbot uses the ClaimFlow JWT already stored as `access_token`.

The backend validates the existing claimant JWT and uses the authenticated `user_id`, so the chatbot only reads that claimant's claims.

## Run

Backend:
```powershell
cd Backend
pip install -r requirements.txt
uvicorn app.main:app --reload
```

Frontend:
```powershell
cd Frontend
npm install
npm run dev
```

After claimant login, open `/dashboard`. The 💬 button at the bottom-right opens the Claims Assistant.
