"""Exercise catalog used for safe, equipment-aware exercise replacement.

No network call is needed for a substitution, so the result always fits the
user's equipment and experience level.
"""

LEVEL_RANK = {"beginner": 1, "intermediate": 2, "advanced": 3}

CATALOG = [
    {
        "name": "Bodyweight squat",
        "equipment": ["none", "bodyweight"],
        "level": "beginner",
        "focus": ["legs", "strength"],
        "sets": 3, "reps": "10-15", "rest": 60,
        "instructions": "Stand with feet shoulder width. Sit back and down, keep your chest up. Stand and squeeze your glutes.",
    },
    {
        "name": "Goblet squat",
        "equipment": ["dumbbells", "full_gym"],
        "level": "beginner",
        "focus": ["legs", "strength"],
        "sets": 3, "reps": "10-12", "rest": 75,
        "instructions": "Hold one dumbbell at your chest. Squat until your thighs are near parallel. Keep your back straight.",
    },
    {
        "name": "Barbell back squat",
        "equipment": ["full_gym"],
        "level": "intermediate",
        "focus": ["legs", "strength"],
        "sets": 4, "reps": "6-10", "rest": 120,
        "instructions": "Place the bar on your upper back. Brace your core, squat with control, then stand. Use a rack and safety pins.",
    },
    {
        "name": "Romanian deadlift",
        "equipment": ["dumbbells", "full_gym"],
        "level": "intermediate",
        "focus": ["hamstrings", "glutes", "strength"],
        "sets": 3, "reps": "8-12", "rest": 90,
        "instructions": "Hold the weight in front of your thighs. Push your hips back with a flat back, then stand tall.",
    },
    {
        "name": "Glute bridge",
        "equipment": ["none", "bodyweight", "bands"],
        "level": "beginner",
        "focus": ["glutes", "mobility"],
        "sets": 3, "reps": "12-15", "rest": 45,
        "instructions": "Lie on your back, knees bent. Lift your hips until your body forms a line. Lower slowly.",
    },
    {
        "name": "Push-up",
        "equipment": ["none", "bodyweight"],
        "level": "beginner",
        "focus": ["chest", "strength"],
        "sets": 3, "reps": "6-12", "rest": 60,
        "instructions": "Keep your body straight. Lower your chest toward the floor, then push up. Use an incline if a full push-up is hard.",
    },
    {
        "name": "Dumbbell bench press",
        "equipment": ["dumbbells", "full_gym", "machines"],
        "level": "beginner",
        "focus": ["chest", "strength"],
        "sets": 3, "reps": "8-12", "rest": 90,
        "instructions": "Lie on a bench with one dumbbell in each hand. Lower to chest level, then press up without locking sharply.",
    },
    {
        "name": "Band chest press",
        "equipment": ["bands"],
        "level": "beginner",
        "focus": ["chest", "strength"],
        "sets": 3, "reps": "10-15", "rest": 60,
        "instructions": "Anchor the band behind you at chest height. Press forward and return slowly.",
    },
    {
        "name": "Bent-over row",
        "equipment": ["dumbbells", "full_gym"],
        "level": "beginner",
        "focus": ["back", "strength"],
        "sets": 3, "reps": "8-12", "rest": 90,
        "instructions": "Hinge forward with a flat back. Pull the weight to your lower ribs, then lower with control.",
    },
    {
        "name": "Band row",
        "equipment": ["bands"],
        "level": "beginner",
        "focus": ["back", "strength"],
        "sets": 3, "reps": "12-15", "rest": 60,
        "instructions": "Anchor the band in front of you. Pull the handles to your ribs and squeeze your shoulder blades.",
    },
    {
        "name": "Inverted row",
        "equipment": ["none", "bodyweight", "full_gym"],
        "level": "intermediate",
        "focus": ["back", "strength"],
        "sets": 3, "reps": "8-12", "rest": 75,
        "instructions": "Hold a low bar or sturdy table. Keep your body straight and pull your chest to the bar.",
    },
    {
        "name": "Dumbbell shoulder press",
        "equipment": ["dumbbells", "full_gym"],
        "level": "beginner",
        "focus": ["shoulders", "strength"],
        "sets": 3, "reps": "8-12", "rest": 75,
        "instructions": "Start with dumbbells at shoulder height. Press overhead without arching your lower back.",
    },
    {
        "name": "Plank",
        "equipment": ["none", "bodyweight", "bands"],
        "level": "beginner",
        "focus": ["core", "mobility"],
        "sets": 3, "reps": "", "duration": 30, "rest": 45,
        "instructions": "Set your elbows under your shoulders. Hold a straight line from head to heel and keep breathing.",
    },
    {
        "name": "Dead bug",
        "equipment": ["none", "bodyweight", "bands"],
        "level": "beginner",
        "focus": ["core", "mobility"],
        "sets": 3, "reps": "8 each side", "rest": 45,
        "instructions": "Lie on your back with arms up. Lower the opposite arm and leg slowly while your lower back stays down.",
    },
    {
        "name": "Brisk walking",
        "equipment": ["none", "bodyweight", "full_gym"],
        "level": "beginner",
        "focus": ["cardio"],
        "sets": 1, "reps": "", "duration": 1200, "rest": 0,
        "instructions": "Walk at a pace where talking is possible but singing is hard. Keep an easy posture.",
    },
    {
        "name": "Stationary bike",
        "equipment": ["machines", "full_gym"],
        "level": "beginner",
        "focus": ["cardio"],
        "sets": 1, "reps": "", "duration": 1200, "rest": 0,
        "instructions": "Set a comfortable seat height. Keep a steady pace you can hold for the full session.",
    },
    {
        "name": "Jump rope intervals",
        "equipment": ["none", "bodyweight", "full_gym"],
        "level": "intermediate",
        "focus": ["cardio"],
        "sets": 5, "reps": "", "duration": 60, "rest": 60,
        "instructions": "Jump for 60 seconds, then rest for 60 seconds. Land softly on the balls of your feet.",
    },
    {
        "name": "Outdoor run intervals",
        "equipment": ["none", "bodyweight"],
        "level": "intermediate",
        "focus": ["cardio"],
        "sets": 6, "reps": "", "duration": 90, "rest": 90,
        "instructions": "Run at a moderate effort for 90 seconds, walk for 90 seconds. Keep the effort controlled.",
    },
    {
        "name": "Hip flexor stretch",
        "equipment": ["none", "bodyweight", "bands", "full_gym"],
        "level": "beginner",
        "focus": ["mobility"],
        "sets": 2, "reps": "", "duration": 45, "rest": 15,
        "instructions": "Kneel in a half-split. Tuck your pelvis and move gently forward until you feel a stretch. Do not bounce.",
    },
    {
        "name": "Cat-cow mobility",
        "equipment": ["none", "bodyweight", "bands", "full_gym"],
        "level": "beginner",
        "focus": ["mobility"],
        "sets": 2, "reps": "10", "rest": 30,
        "instructions": "On all fours, alternate between arching and rounding your spine slowly with your breath.",
    },
    {
        "name": "Lat pulldown",
        "equipment": ["machines", "full_gym"],
        "level": "beginner",
        "focus": ["back", "strength"],
        "sets": 3, "reps": "10-12", "rest": 75,
        "instructions": "Grip the bar wide. Pull it to your upper chest without swinging, then return slowly.",
    },
    {
        "name": "Leg press",
        "equipment": ["machines", "full_gym"],
        "level": "beginner",
        "focus": ["legs", "strength"],
        "sets": 3, "reps": "10-12", "rest": 90,
        "instructions": "Place your feet on the platform. Lower until your knees are near 90 degrees and press without locking your knees.",
    },
    {
        "name": "Step-up",
        "equipment": ["none", "bodyweight", "dumbbells", "full_gym"],
        "level": "beginner",
        "focus": ["legs", "cardio", "strength"],
        "sets": 3, "reps": "10 each side", "rest": 60,
        "instructions": "Step onto a stable low box or step. Push through the top leg and lower with control.",
    },
    {
        "name": "Dumbbell curl",
        "equipment": ["dumbbells", "bands", "full_gym"],
        "level": "beginner",
        "focus": ["arms", "strength"],
        "sets": 3, "reps": "10-12", "rest": 60,
        "instructions": "Keep your elbows close to your sides. Curl up and lower slowly without swinging.",
    },
]


def allowed_equipment(context):
    equipment = set(context.get("equipment") or [])
    if not equipment:
        equipment = {"none", "bodyweight"}
    if "full_gym" in equipment:
        equipment |= {"machines", "dumbbells", "bands", "bodyweight", "none"}
    return equipment


def _focus_of(exercise_name, current_focus):
    return current_focus or ""


def replacement_for(exercise, context):
    """Return a catalog entry that fits the equipment and level, or None."""
    equipment = allowed_equipment(context)
    max_level = LEVEL_RANK.get(context.get("experience") or "beginner", 1)
    focus = (exercise.focus if hasattr(exercise, "focus") else "") or ""
    focus_tokens = {token.strip().lower() for token in focus.split(",") if token.strip()}
    if hasattr(exercise, "workout_day"):
        focus_tokens |= {token.strip().lower() for token in (exercise.workout_day.title or "").split()}

    candidates = []
    for entry in CATALOG:
        if entry["name"].lower() == exercise.name.lower():
            continue
        if not (set(entry["equipment"]) & equipment):
            continue
        if LEVEL_RANK[entry["level"]] > max_level:
            continue
        overlap = focus_tokens & {token.lower() for token in entry["focus"]}
        candidates.append((len(overlap), entry))

    if not candidates:
        return None
    best_overlap = max(score for score, _ in candidates)
    best = [entry for score, entry in candidates if score == best_overlap]
    # Deterministic rotation so repeated clicks do not return the same item.
    index = sum(ord(char) for char in exercise.name) % len(best)
    return best[index]


def catalog_size():
    return len(CATALOG)
