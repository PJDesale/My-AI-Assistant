"""
Quick manual test of the Gemini backend.

Run from the project folder (so .streamlit/secrets.toml is found):

    python test_ai.py
"""

from ai_service import MODEL, ask_ai, stream_ai, get_model_options

print("Configured models:", get_model_options())
print("Primary model    :", MODEL)

# ---------- 1. Normal (non-streaming) answer ----------
print("\n===== TEST 1: ask_ai =====")
answer = ask_ai("Explain what a Python list is in two sentences.")
print(answer)

# ---------- 2. Streaming answer ----------
print("\n===== TEST 2: stream_ai =====")
for piece in stream_ai("Give one simple SQL SELECT example."):
    print(piece, end="", flush=True)
print()

# ---------- 3. Conversation memory ----------
print("\n===== TEST 3: conversation context =====")
history = [
    {"role": "user", "content": "My name is Asha and I am learning SQL."},
    {"role": "assistant", "content": "Nice to meet you, Asha! Let's learn SQL."},
]
print(ask_ai("What is my name and what am I learning?", history))

# ---------- 4. Web search (needs internet) ----------
print("\n===== TEST 4: web search =====")
print(ask_ai("What is the latest stable version of Python?"))

print("\nDone. Lines starting with the warning sign above are error messages.")
