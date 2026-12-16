"""
PSP Academy — Specialty Health knowledge quiz (Streamlit)

Modes
  • Quiz        – multiple-choice, instant feedback, score + review
  • Flashcards  – term → flip to see the answer
  • Glossary    – searchable list of all terms

Question bank: data/questions.json (default). You can upload your own JSON/CSV
in the sidebar to add or replace questions (e.g., internal MSP / SOP content).
"""

from __future__ import annotations

import io
import json
import random
from pathlib import Path

import pandas as pd
import streamlit as st

APP_DIR = Path(__file__).parent
DEFAULT_BANK = APP_DIR / "data" / "questions.json"
DIFFICULTIES = ["basic", "intermediate", "advanced"]
CSV_COLUMNS = [
    "id", "category", "difficulty", "term", "question",
    "option_1", "option_2", "option_3", "option_4", "answer", "explanation",
]

st.set_page_config(page_title="PSP Academy", page_icon="💊", layout="centered")


# ───────────────────────── data loading ─────────────────────────
def _validate(q: dict) -> dict | None:
    """Return a cleaned question dict, or None if it is unusable."""
    raw_opts = ["" if o is None else str(o).strip() for o in q.get("options", [])]
    try:
        ans = int(q.get("answer"))
    except (TypeError, ValueError):
        return None
    # `ans` points into the options as written, so re-index it after dropping blanks.
    if not (0 <= ans < len(raw_opts)) or not raw_opts[ans]:
        return None
    opts = [o for o in raw_opts if o]
    ans = sum(1 for o in raw_opts[:ans] if o)
    if not str(q.get("question") or "").strip() or len(opts) < 2:
        return None
    diff = str(q.get("difficulty", "basic")).lower().strip()
    term = q.get("term")
    return {
        "id": str(q.get("id") or f"q-{abs(hash(q['question'])) % 10**8}"),
        "category": str(q.get("category") or "Uncategorized").strip(),
        "difficulty": diff if diff in DIFFICULTIES else "basic",
        "term": None if term is None or not str(term).strip() else str(term).strip(),
        "question": str(q["question"]).strip(),
        "options": opts,
        "answer": ans,
        "explanation": str(q.get("explanation") or "").strip(),
    }


@st.cache_data
def load_default_bank() -> list[dict]:
    with open(DEFAULT_BANK, encoding="utf-8") as f:
        raw = json.load(f)
    return [q for q in (_validate(r) for r in raw) if q]


def parse_upload(file) -> tuple[list[dict], int]:
    """Parse an uploaded JSON or CSV file. Returns (questions, n_skipped)."""
    name = file.name.lower()
    if name.endswith(".json"):
        raw = json.load(file)
    else:
        # Read cells as written: blanks stay "" (not NaN), and "None"/"NA" stay text.
        df = pd.read_csv(file, dtype=str, keep_default_na=False)
        raw = []
        for _, r in df.iterrows():
            opts = [r.get(f"option_{i}") for i in range(1, 7) if f"option_{i}" in df.columns]
            try:
                ans = int(r.get("answer")) - 1  # CSV uses 1-based answer
            except (TypeError, ValueError):
                ans = -1
            raw.append({**r.to_dict(), "options": opts, "answer": ans})
    good = [q for q in (_validate(r) for r in raw) if q]
    return good, len(raw) - len(good)


def csv_template() -> bytes:
    sample = pd.DataFrame([{
        "id": "msp-001",
        "category": "McKesson Internal",
        "difficulty": "basic",
        "term": "MSP",
        "question": "What does MSP stand for in our team?",
        "option_1": "Correct answer here",
        "option_2": "Distractor 1",
        "option_3": "Distractor 2",
        "option_4": "Distractor 3",
        "answer": 1,
        "explanation": "Why the answer is right (link to SOP if useful).",
    }], columns=CSV_COLUMNS)
    return sample.to_csv(index=False).encode("utf-8")


# ───────────────────────── state helpers ─────────────────────────
def init_state():
    defaults = {
        "custom_bank": [],
        "replace_default": False,
        "quiz": None,          # dict with order, idx, answers, submitted
        "fc_order": [],
        "fc_idx": 0,
        "fc_flipped": False,
        "history": [],         # list of finished-quiz summaries this session
    }
    for k, v in defaults.items():
        st.session_state.setdefault(k, v)


def get_bank() -> list[dict]:
    custom = st.session_state.custom_bank
    if st.session_state.replace_default and custom:
        return custom
    seen = {q["id"] for q in custom}
    return custom + [q for q in load_default_bank() if q["id"] not in seen]


def start_quiz(pool: list[dict], n: int):
    chosen = random.sample(pool, min(n, len(pool)))
    items = []
    for q in chosen:
        perm = list(range(len(q["options"])))
        random.shuffle(perm)
        items.append({"q": q, "perm": perm})
    st.session_state.quiz = {"items": items, "idx": 0, "answers": {}, "submitted": False}


# ───────────────────────── UI: sidebar ─────────────────────────
init_state()

with st.sidebar:
    st.title("💊 PSP Academy")
    mode = st.radio("Mode", ["Quiz", "Flashcards", "Glossary"], horizontal=True)

    bank = get_bank()
    all_cats = sorted({q["category"] for q in bank})
    st.subheader("Filters")
    cats = st.multiselect("Categories", all_cats, default=all_cats)
    diffs = st.multiselect("Difficulty", DIFFICULTIES, default=DIFFICULTIES)
    pool = [q for q in bank if q["category"] in cats and q["difficulty"] in diffs]
    st.caption(f"{len(pool)} of {len(bank)} questions match")

    with st.expander("➕ Add your own questions"):
        st.write("Upload a **CSV** (use the template) or **JSON** in the same format as `data/questions.json`.")
        st.download_button("Download CSV template", csv_template(), "question_template.csv", "text/csv")
        up = st.file_uploader("Question file", type=["csv", "json"])
        if up is not None and st.button("Load file"):
            try:
                qs, skipped = parse_upload(up)
                st.session_state.custom_bank = qs
                st.success(f"Loaded {len(qs)} questions" + (f" ({skipped} skipped — check format)" if skipped else ""))
                st.rerun()
            except Exception as e:  # noqa: BLE001
                st.error(f"Could not read file: {e}")
        if st.session_state.custom_bank:
            # key= updates the state before the rerun, so get_bank() sees it at once.
            st.checkbox("Use only my questions", key="replace_default")
            if st.button("Remove my questions"):
                st.session_state.custom_bank = []
                st.rerun()

    st.divider()
    st.caption(
        "General training content based on public information about Canadian "
        "specialty pharma. Always follow your program's SOPs and contracts. "
        "Don't put patient data in question files."
    )


# ───────────────────────── UI: Quiz ─────────────────────────
def render_quiz():
    quiz = st.session_state.quiz

    if quiz is None:
        st.header("Quiz")
        st.write("Test yourself on PSP workflows, reimbursement, Canadian payers, PV and adherence.")
        if not pool:
            st.warning("No questions match your filters.")
            return
        n = st.slider("Number of questions", 1, len(pool), min(10, len(pool)))
        if st.button("Start quiz ▶", type="primary"):
            start_quiz(pool, n)
            st.rerun()
        if st.session_state.history:
            st.subheader("This session")
            st.dataframe(pd.DataFrame(st.session_state.history), hide_index=True, width="stretch")
        return

    items, idx = quiz["items"], quiz["idx"]

    # ── results screen
    if idx >= len(items):
        render_results(quiz)
        return

    item = items[idx]
    q, perm = item["q"], item["perm"]
    shown = [q["options"][i] for i in perm]
    correct_pos = perm.index(q["answer"])

    st.progress(idx / len(items), text=f"Question {idx + 1} of {len(items)}")
    st.caption(f"{q['category']} · {q['difficulty']}")
    st.subheader(q["question"])

    picked_text = st.radio(
        "Choose one", shown, index=None, key=f"choice_{idx}",
        disabled=quiz["submitted"], label_visibility="collapsed",
    )
    choice = None if picked_text is None else shown.index(picked_text)

    if not quiz["submitted"]:
        if st.button("Check answer", type="primary", disabled=choice is None):
            quiz["answers"][idx] = choice
            quiz["submitted"] = True
            st.rerun()
    else:
        picked = quiz["answers"][idx]
        if picked == correct_pos:
            st.success("✅ Correct!")
        else:
            st.error(f"❌ Not quite. Answer: **{shown[correct_pos]}**")
        if q["explanation"]:
            st.info(q["explanation"])
        last = idx == len(items) - 1
        if st.button("See results" if last else "Next question →", type="primary"):
            quiz["idx"] += 1
            quiz["submitted"] = False
            st.rerun()

    if st.button("Quit quiz", type="tertiary"):
        st.session_state.quiz = None
        st.rerun()


def render_results(quiz):
    rows = []
    for i, item in enumerate(quiz["items"]):
        q, perm = item["q"], item["perm"]
        picked_pos = quiz["answers"].get(i)
        picked = q["options"][perm[picked_pos]] if picked_pos is not None else None
        rows.append({
            "id": q["id"], "category": q["category"], "difficulty": q["difficulty"],
            "question": q["question"], "your_answer": picked,
            "correct_answer": q["options"][q["answer"]],
            "correct": picked == q["options"][q["answer"]],
        })
    df = pd.DataFrame(rows)
    score, total = int(df["correct"].sum()), len(df)

    if not quiz.get("logged"):
        st.session_state.history.append({"quiz #": len(st.session_state.history) + 1,
                                         "score": f"{score}/{total}",
                                         "%": round(100 * score / total)})
        quiz["logged"] = True

    st.header("Results")
    c1, c2 = st.columns(2)
    c1.metric("Score", f"{score} / {total}")
    c2.metric("Accuracy", f"{100 * score / total:.0f}%")
    if score == total:
        st.balloons()

    by_cat = df.groupby("category")["correct"].agg(["sum", "count"]).reset_index()
    by_cat["accuracy %"] = (100 * by_cat["sum"] / by_cat["count"]).round(0).astype(int)
    st.subheader("By category")
    st.dataframe(by_cat.rename(columns={"sum": "correct", "count": "questions"}),
                 hide_index=True, width="stretch")

    wrong = df[~df["correct"]]
    if len(wrong):
        st.subheader("Review what you missed")
        for _, r in wrong.iterrows():
            q = next(it["q"] for it in quiz["items"] if it["q"]["id"] == r["id"])
            with st.expander(r["question"]):
                st.markdown(f"**Your answer:** {r['your_answer']}")
                st.markdown(f"**Correct:** {r['correct_answer']}")
                if q["explanation"]:
                    st.info(q["explanation"])

    c1, c2, c3 = st.columns(3)
    if c1.button("New quiz", type="primary"):
        st.session_state.quiz = None
        st.rerun()
    if len(wrong) and c2.button("Retry missed"):
        missed = [it["q"] for it in quiz["items"] if it["q"]["id"] in set(wrong["id"])]
        start_quiz(missed, len(missed))
        st.rerun()
    c3.download_button("Download CSV", df.to_csv(index=False).encode("utf-8"),
                       "quiz_results.csv", "text/csv")


# ───────────────────────── UI: Flashcards ─────────────────────────
def render_flashcards():
    st.header("Flashcards")
    cards = [q for q in pool if q["term"]]
    if not cards:
        st.warning("No flashcards match your filters (flashcards need a `term`).")
        return

    ids = [c["id"] for c in cards]
    if sorted(st.session_state.fc_order) != sorted(ids):
        st.session_state.fc_order = ids[:]
        st.session_state.fc_idx = 0
        st.session_state.fc_flipped = False

    by_id = {c["id"]: c for c in cards}
    i = st.session_state.fc_idx % len(cards)
    card = by_id[st.session_state.fc_order[i]]

    st.caption(f"Card {i + 1} of {len(cards)} · {card['category']}")
    with st.container(border=True):
        st.markdown(f"<h2 style='text-align:center'>{card['term']}</h2>", unsafe_allow_html=True)
        if st.session_state.fc_flipped:
            st.markdown(f"**{card['options'][card['answer']]}**")
            if card["explanation"]:
                st.caption(card["explanation"])
        else:
            st.markdown("<p style='text-align:center;opacity:.6'>Think of the answer, then flip.</p>",
                        unsafe_allow_html=True)

    c1, c2, c3, c4 = st.columns(4)
    if c1.button("← Prev"):
        st.session_state.fc_idx = (i - 1) % len(cards)
        st.session_state.fc_flipped = False
        st.rerun()
    if c2.button("Flip 🔄", type="primary"):
        st.session_state.fc_flipped = not st.session_state.fc_flipped
        st.rerun()
    if c3.button("Next →"):
        st.session_state.fc_idx = (i + 1) % len(cards)
        st.session_state.fc_flipped = False
        st.rerun()
    if c4.button("Shuffle"):
        random.shuffle(st.session_state.fc_order)
        st.session_state.fc_idx = 0
        st.session_state.fc_flipped = False
        st.rerun()


# ───────────────────────── UI: Glossary ─────────────────────────
def render_glossary():
    st.header("Glossary")
    search = st.text_input("Search", placeholder="e.g. bridging, EAP, PDC")
    terms = sorted((q for q in pool if q["term"]), key=lambda q: q["term"].lower())
    if search:
        s = search.lower()
        terms = [q for q in terms if s in q["term"].lower()
                 or s in q["explanation"].lower() or s in q["options"][q["answer"]].lower()]
    if not terms:
        st.info("No matching terms.")
    for q in terms:
        with st.expander(f"**{q['term']}** — {q['category']}"):
            st.markdown(q["options"][q["answer"]])
            if q["explanation"]:
                st.caption(q["explanation"])


{"Quiz": render_quiz, "Flashcards": render_flashcards, "Glossary": render_glossary}[mode]()
