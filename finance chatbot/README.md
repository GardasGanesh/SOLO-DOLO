# Personal Finance Chatbot (Streamlit)

An intelligent, persona-aware finance assistant website. Provides guidance on savings, taxes, and investments, generates budget summaries, and delivers spending insights. Uses IBM watsonx Granite when configured, with Hugging Face fallback.

## Features
- Persona-aware responses (Student vs Professional)
- Chat UI with context
- Budget summary and 50/30/20 allocation guidance
- Auto insights based on category spend
- Polished, responsive UI

## Setup
1. Create and activate a Python 3.10+ environment.
2. Install dependencies:
```bash
pip install -r requirements.txt
```
3. Configure environment variables. Copy `.env.example` to `.env` and fill values.
4. Run the app:
```bash
streamlit run app.py
```

### Authentication & Navigation
- Single-page wizard flow: Sign In → Sign Up → Home → Settings.
- Accounts stored locally in `auth/users.json` (salted PBKDF2).
- Open Settings from the Home page expander to sign out.

## Environment
Create `.env` with either IBM or HF settings.

IBM watsonx Granite:
```
LLM_PROVIDER=ibm
MODEL_ID=ibm/granite-13b-chat-v2
WATSONX_APIKEY=YOUR_KEY
WATSONX_URL=https://us-south.ml.cloud.ibm.com
WATSONX_PROJECT_ID=YOUR_PROJECT_ID
```

Hugging Face fallback:
```
LLM_PROVIDER=hf
MODEL_ID=mistralai/Mixtral-8x7B-Instruct-v0.1
```

## CSV Format
Expected columns: `date, description, amount, category`.
- Income amounts positive; expenses negative.

## Notes
- This is educational guidance, not legal/financial advice. Consult a professional for tax or investment decisions.

