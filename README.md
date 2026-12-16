# PSP Academy 💊

A Streamlit quiz app for learning the basics of Canadian specialty pharma and Patient Support Programs (PSPs): bridging, compassionate supply, copay, backbilling, prior authorization, public plans (EAP/Trillium, RAMQ, NIHB), market access (Health Canada → CDA-AMC → pCPA), pharmacovigilance, infusion and adherence.

## Features

- **Quiz**: random multiple-choice questions with shuffled options, instant feedback and explanations, score by category, retry of missed questions and CSV export of results
- **Flashcards**: see a term, then flip for the answer
- **Glossary**: searchable list of terms
- **Filters**: by category and difficulty
- **Your own questions**: upload a CSV or JSON file from the sidebar

## Run locally

You need Python 3.9 or later. From the project folder:

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/streamlit run app.py
```

The first two commands are one-time setup. The app usually opens at http://localhost:8501. Press `Ctrl+C` to stop it.

On Windows, use `.venv\Scripts\pip` and `.venv\Scripts\streamlit`.

If you see `The type argument to st.button must be "primary" or "secondary"`, an older Streamlit is running (for example, Anaconda's). Use the `.venv/bin/streamlit` command above.

## Project structure

```
.
├── app.py                 # the whole application
├── data/
│   └── questions.json     # default question bank
├── .streamlit/
│   └── config.toml        # theme
├── requirements.txt
└── README.md
```

## Add questions

Either edit `data/questions.json`, or upload a file under **Add your own questions** in the sidebar. Uploads last only for the current browser session. Uploaded questions are added to the default bank; tick **Use only my questions** to show just yours. A question with the same `id` as a default one replaces it.

### JSON

A list of objects. `answer` is **0-based** (0 is the first option).

```json
[
  {
    "id": "core-001",
    "category": "Core PSP Concepts",
    "difficulty": "basic",
    "term": "Bridging",
    "question": "...",
    "options": ["...", "..."],
    "answer": 0,
    "explanation": "..."
  }
]
```

### CSV

Download the template from the sidebar. `answer` is **1-based** (1 is `option_1`). Up to six options (`option_1` to `option_6`) are read.

### Rules

- `question`, at least two options and a valid `answer` are required. Other rows are skipped and counted.
- `difficulty` is `basic`, `intermediate` or `advanced`; anything else becomes `basic`.
- Only questions with a `term` appear in Flashcards and Glossary.

## Deploy

On [Streamlit Community Cloud](https://share.streamlit.io): push this folder to a GitHub repository, create a new app, and choose `app.py` as the main file.

**Internal McKesson content:** keep the repository private and deploy internally. Community Cloud apps are public by default.

## Content and privacy

The questions are general training material based on public information. Always follow your program's SOPs and contracts. **Never put patient data in question files.**
