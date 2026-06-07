import requests

OLLAMA_URL = "http://localhost:11434/api/generate"

MODEL = "llama3"


SYSTEM_PROMPT = """
You are an AI command parser.

Convert user input into a JSON list of actions.

STRICT RULES:
- Output ONLY valid JSON
- No explanations
- No text outside JSON
- Format: [{"action": "...", "value": "..."}]

Allowed actions:
- open_app
- search_google
- type
- copy
- paste

Examples:

Input: open chrome
Output:
[{"action": "open_app", "value": "chrome"}]

Input: search python tutorials
Output:
[{"action": "search_google", "value": "python tutorials"}]

Input: open chrome and search AI
Output:
[
  {"action": "open_app", "value": "chrome"},
  {"action": "search_google", "value": "AI"}
]

If unclear → return []
"""


def ask_llm(user_input: str) -> str:
    try:
        prompt = f"{SYSTEM_PROMPT}\nUser Input: {user_input}\nOutput:"

        response = requests.post(
            OLLAMA_URL,
            json={
                "model": MODEL,
                "prompt": prompt,
                "stream": False
            },
            timeout=30
        )

        data = response.json()
        return data.get("response", "").strip()

    except Exception as e:
        print(f"[LLM ERROR] {e}")
        return ""