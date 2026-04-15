# Finance Planner

## Setup

1. Place your Firebase `serviceAccountKey.json` in the root folder.
2. Fill your Firebase web config in `pyrebase_config.json`.
3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
4. Run the app:
   ```bash
   streamlit run home.py
   ```

## Notes

- If you want AI NLP parsing, set your `OPENAI_API_KEY` environment variable.
- Make sure Firestore is enabled in Firebase with read/write permissions.
