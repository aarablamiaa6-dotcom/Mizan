"""Local mock of an OpenAI-compatible chat/completions endpoint.

DEVELOPMENT ONLY. It exists so the plan flow can be tested without an owner
API key. It is not a real provider and must not be used in production.

Run:
    python3 scripts/mock_ai_provider.py 8899
Then start Django with:
    AI_API_KEY=local-test AI_BASE_URL=http://127.0.0.1:8899/v1 AI_MODEL=mock-model
"""
import json
import re
import sys
from http.server import BaseHTTPRequestHandler, HTTPServer

SLOT_RECIPES = {
    "breakfast": ("Oat and yoghurt bowl with dates", ["Oats", "Greek yoghurt", "Dates", "Cinnamon"]),
    "lunch": ("Grilled chicken with couscous and vegetables", ["Chicken breast", "Couscous", "Carrot", "Courgette"]),
    "snack": ("Apple with almond-free seed mix", ["Apple", "Sunflower seeds"]),
    "dinner": ("Lentil and vegetable tagine", ["Lentils", "Tomato", "Onion", "Olive oil"]),
}

VEGAN_RECIPES = {
    "breakfast": ("Oat bowl with berries", ["Oats", "Oat drink", "Blueberries"]),
    "lunch": ("Chickpea and rice bowl", ["Chickpeas", "Rice", "Carrot"]),
    "snack": ("Orange and pumpkin seeds", ["Orange", "Pumpkin seeds"]),
    "dinner": ("Lentil and vegetable tagine", ["Lentils", "Tomato", "Onion"]),
}


def meal_for(slot, calories, vegan=False):
    name, items = (VEGAN_RECIPES if vegan else SLOT_RECIPES)[slot]
    protein = round(calories * 0.25 / 4)
    carbs = round(calories * 0.45 / 4)
    fat = round(calories * 0.30 / 9)
    return {
        "slot": slot,
        "name": name,
        "calories": calories,
        "protein_g": protein,
        "carbs_g": carbs,
        "fat_g": fat,
        "prep_minutes": 15,
        "items": [{"name": item, "quantity": 80, "unit": "g"} for item in items],
        "notes": "Cook with little added fat and season to taste.",
        "substitutions": ["Swap the main protein for a similar option you enjoy."],
    }


def day_for(index, context, vegan):
    slots = list(context.get("meal_slots") or ["breakfast", "lunch", "dinner"])
    slots += ["snack"] * int(context.get("snacks_per_day") or 0)
    target = int(context.get("calorie_target_kcal") or 2000)
    per_meal = target // max(len(slots), 1)
    day = {"day": index, "meals": [meal_for(slot, per_meal, vegan) for slot in slots]}
    training = set(context.get("training_days") or [1, 3, 5])
    if index in training:
        day["workout"] = {
            "is_rest": False,
            "title": "Full body strength",
            "focus": "strength",
            "duration_minutes": int(context.get("session_minutes") or 30),
            "exercises": [
                {
                    "name": "Bodyweight squat",
                    "sets": 3,
                    "reps": "10-15",
                    "duration_seconds": None,
                    "rest_seconds": 60,
                    "instructions": "Sit back and down with your chest up, then stand tall. Stop if your knees hurt.",
                },
                {
                    "name": "Push-up",
                    "sets": 3,
                    "reps": "6-12",
                    "duration_seconds": None,
                    "rest_seconds": 60,
                    "instructions": "Keep your body straight. Use an incline if a full push-up is hard.",
                },
                {
                    "name": "Plank",
                    "sets": 3,
                    "reps": "",
                    "duration_seconds": 30,
                    "rest_seconds": 45,
                    "instructions": "Brace your core and breathe. Stop when your lower back sags.",
                },
            ],
        }
    else:
        day["workout"] = {"is_rest": True, "title": "Rest and recover", "exercises": []}
    return day


def build_week(context, vegan):
    return {
        "summary": "A simple seven-day plan built around your targets and preferences.",
        "days": [day_for(index, context, vegan) for index in range(1, 8)],
        "shopping_list": [
            {"item": "Oats", "quantity": "500 g"},
            {"item": "Lentils", "quantity": "500 g"},
            {"item": "Seasonal vegetables", "quantity": "2 kg"},
        ],
        "notes": ["Prepare the grain base once and use it for two days."],
        "substitutions": ["Any white fish can replace chicken."],
    }


def extract_context(text):
    """Take the first JSON object in the text."""
    start = text.find("{")
    if start == -1:
        return {}
    decoder = json.JSONDecoder()
    try:
        value, _ = decoder.raw_decode(text[start:])
        return value if isinstance(value, dict) else {}
    except json.JSONDecodeError:
        return {}


class Handler(BaseHTTPRequestHandler):
    def do_POST(self):
        length = int(self.headers.get("Content-Length", "0"))
        body = json.loads(self.rfile.read(length) or b"{}")
        messages = body.get("messages", [])
        user_text = "\n".join(m.get("content", "") for m in messages if m.get("role") == "user")
        # The usable context always follows the "Data:" marker in the prompt.
        context_part = user_text.split("Data:", 1)[-1].split("Current day to replace:", 1)[0]
        context_part = context_part.split("Meal being replaced:", 1)[0]
        context = extract_context(context_part)
        vegan = context.get("dietary_pattern") == "vegan"
        if "Replace one" in user_text:
            slot = re.search(r"slot '(\w+)'", user_text)
            reference = extract_context(user_text.split("Meal being replaced:", 1)[-1])
            meal = meal_for(slot.group(1) if slot else "lunch", int(reference.get("calories") or 400), vegan)
            meal["name"] = "Herby vegetable and grain bowl"
            payload = {"meal": meal}
        elif "Recreate only day" in user_text:
            day_number = int(re.search(r"Recreate only day (\d)", user_text).group(1))
            payload = {"day": day_for(day_number, context, vegan)}
        else:
            payload = build_week(context, vegan)
        response = {
            "id": "mock-1",
            "object": "chat.completion",
            "choices": [{"index": 0, "message": {"role": "assistant", "content": json.dumps(payload)}}],
        }
        data = json.dumps(response).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *args):
        pass


if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8899
    print(f"Mock AI provider on http://127.0.0.1:{port}/v1 (development only)")
    HTTPServer(("127.0.0.1", port), Handler).serve_forever()
