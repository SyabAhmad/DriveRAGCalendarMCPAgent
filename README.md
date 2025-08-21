# AI Appointment Assistant — MVP

This repository is a lean Python MVP for an AI Appointment Assistant that:
- Reads documents from Google Drive (RAG)
- Answers user questions from Drive content
- Extracts potential appointments and asks for confirmation
- Creates events in Google Calendar when confirmed

Quick setup

1. Create a Python 3.10+ virtualenv and activate it.
2. Install dependencies:
   pip install -r requirements.txt

3. Create Google OAuth credentials (OAuth client ID, Desktop App) and save the JSON as `credentials.json` in the project root. See: https://developers.google.com/identity/protocols/oauth2

4. Export environment variables (or create a `.env` file):
   - OPENAI_API_KEY
   - GOOGLE_CREDENTIALS_JSON=./credentials.json

5. Run the CLI:
   - Ingest Drive files: python -m assistant.main ingest
   - Ask a question: python -m assistant.main query "Do I have upcoming meetings?"
   - Extract and create event (interactive): python -m assistant.main extract_and_schedule "Find meetings in my docs"

Notes
- This is a prototype: you'll need to install and configure Google and OpenAI credentials.
- The code uses standard patterns and helper modules in `src/assistant/`.


