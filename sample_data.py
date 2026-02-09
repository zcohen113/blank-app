"""
Generate realistic sample survey response data with known quality issues
for testing the Survey Quality Review tool.
"""

import random
import hashlib
from datetime import datetime, timedelta

# Survey metadata
SURVEY_INFO = {
    "survey_id": "SRV-2026-0042",
    "survey_name": "Consumer Electronics Purchase Intent Q1 2026",
    "client": "TechRetail Corp",
    "total_questions": 15,
    "median_completion_time_seconds": 480,  # 8 minutes
    "launched": "2026-01-15",
    "closed": "2026-02-01",
}

# Grid questions (used for straightlining detection)
GRID_QUESTIONS = {
    "Q7": {
        "text": "How satisfied are you with the following features?",
        "items": ["Battery life", "Screen quality", "Sound", "Camera", "Performance"],
        "scale": [1, 2, 3, 4, 5],
    },
    "Q12": {
        "text": "How likely are you to recommend these brands?",
        "items": ["Brand A", "Brand B", "Brand C", "Brand D", "Brand E", "Brand F"],
        "scale": [1, 2, 3, 4, 5, 6, 7],
    },
}

OPEN_ENDED_QUESTIONS = {
    "Q3": "What features matter most to you when purchasing a new smartphone?",
    "Q9": "Describe your most recent experience with customer support for an electronics product.",
    "Q14": "Any additional comments or feedback about your electronics purchasing habits?",
}

# Good open-ended answers
GOOD_ANSWERS_Q3 = [
    "Battery life is the most important to me. I travel a lot for work and need my phone to last all day without charging. Camera quality is second.",
    "I look for a combination of processing speed and storage capacity. I use my phone for work apps and need it to run smoothly.",
    "Price and durability matter most. I don't need the latest features, just something reliable that won't break after a year.",
    "The camera system is everything for me. I'm a hobbyist photographer and want the best possible lens and sensor technology.",
    "Screen quality and size. I watch a lot of video content on my phone so a good display is essential.",
    "Software updates and long-term support. I want a phone that stays secure and gets new features for at least 4 years.",
    "I prioritize the ecosystem - how well the phone integrates with my laptop, tablet, and smartwatch.",
    "Honestly, brand reputation matters a lot. I want to know the company stands behind their product.",
    "5G connectivity and network performance. I live in a rural area where signal strength is a real concern.",
    "Weight and form factor. I want something that fits comfortably in my pocket and doesn't feel like a brick.",
    "Biometric security features like fingerprint and face recognition. Security is my top priority.",
    "Repairability and sustainability. I want a phone I can get fixed easily without replacing the whole unit.",
]

GOOD_ANSWERS_Q9 = [
    "I contacted Samsung support about a screen issue. They were responsive and arranged a replacement within 3 business days. Very satisfied.",
    "Had to call Apple support twice about an iCloud syncing problem. First agent couldn't help, but the second resolved it quickly.",
    "I used the online chat for a warranty claim on my headphones. It took about 20 minutes but they processed my return without issues.",
    "Terrible experience with a TV manufacturer. Waited on hold for 45 minutes and never got a resolution. Had to go to the store.",
    "Best Buy's Geek Squad was surprisingly helpful. They diagnosed my laptop issue in person and fixed it the same day.",
    "I submitted a ticket through the website and got a response within 24 hours. The fix they suggested worked perfectly.",
    "Mixed experience. The support agent was friendly but clearly reading from a script and couldn't deviate to address my specific issue.",
    "I used the self-service troubleshooting on the manufacturer's website and was able to fix the problem without contacting anyone.",
    "Support was outsourced and there was a language barrier. It took much longer than it should have to explain the problem.",
    "Excellent experience. The company proactively reached out to me about a recall and sent a replacement before I even noticed the issue.",
]

GOOD_ANSWERS_Q14 = [
    "I wish there were more options in the mid-range price bracket. Everything seems to be either budget or premium.",
    "Online reviews are the biggest factor in my purchasing decisions. I spend a lot of time reading comparisons.",
    "I'd love to see more sustainable packaging and trade-in programs from electronics manufacturers.",
    "No additional comments.",
    "I think the survey covered everything well. My main frustration is planned obsolescence.",
    "Would appreciate more questions about smart home devices - that's where most of my electronics spending goes now.",
    "I tend to wait for sales events like Black Friday. Price is a major consideration for my household.",
    "",
    "The quality of mid-tier electronics has improved dramatically. I no longer feel like I need to buy premium.",
    "I wish surveys like this asked about repair experiences more. That's a huge pain point.",
]

# Bad open-ended answers - profanity
PROFANITY_ANSWERS = [
    "This damn phone is absolute shit, the company can go f*** themselves for selling this garbage",
    "What a f***ing stupid question, who the hell cares about this crap",
    "These a**hole companies just want to screw us over, bunch of greedy bastards",
]

# Bad open-ended answers - gibberish
GIBBERISH_ANSWERS = [
    "asdfghjkl qwerty zxcvbnm",
    "jjjjjjjjjjjjjjjjjjj",
    "aaa bbb ccc ddd eee fff ggg hhh",
    "skdjfhskjdfh sdkfjhsdkfj sdkjfhskdjf",
    "123 456 789 abc def ghi",
    "qqqqq wwwww eeeee rrrrr ttttt",
    "test test test test test",
    ".........",
    "n/a n/a n/a n/a n/a n/a n/a n/a n/a",
]


def _generate_respondent_id():
    return random.randint(100000, 999999)


def _generate_timestamp(base_date, offset_days_range=(0, 17)):
    base = datetime.strptime(base_date, "%Y-%m-%d")
    offset = timedelta(
        days=random.randint(*offset_days_range),
        hours=random.randint(0, 23),
        minutes=random.randint(0, 59),
    )
    return (base + offset).strftime("%Y-%m-%d %H:%M:%S")


def _generate_grid_answers(question_key, mode="normal"):
    """Generate grid answers. mode: normal, straightline, pattern"""
    grid = GRID_QUESTIONS[question_key]
    n_items = len(grid["items"])
    scale = grid["scale"]

    if mode == "straightline":
        val = random.choice(scale)
        return {item: val for item in grid["items"]}
    elif mode == "pattern":
        # Alternating pattern
        vals = [scale[0], scale[-1]]
        return {item: vals[i % 2] for i, item in enumerate(grid["items"])}
    else:
        return {item: random.choice(scale) for item in grid["items"]}


def _generate_normal_response(resp_id, timestamp):
    """Generate a normal quality response."""
    completion_time = random.randint(300, 900)  # 5 to 15 minutes
    return {
        "respondent_id": resp_id,
        "timestamp": timestamp,
        "completion_time_seconds": completion_time,
        "Q3": random.choice(GOOD_ANSWERS_Q3),
        "Q7": _generate_grid_answers("Q7", "normal"),
        "Q9": random.choice(GOOD_ANSWERS_Q9),
        "Q12": _generate_grid_answers("Q12", "normal"),
        "Q14": random.choice(GOOD_ANSWERS_Q14),
        "status": "complete",
    }


def _generate_speeder_response(resp_id, timestamp):
    """Generate a response that was completed way too fast."""
    completion_time = random.randint(30, 90)  # 30 seconds to 1.5 minutes
    return {
        "respondent_id": resp_id,
        "timestamp": timestamp,
        "completion_time_seconds": completion_time,
        "Q3": random.choice(["good", "ok", "yes", "idk", "fine"]),
        "Q7": _generate_grid_answers("Q7", "normal"),
        "Q9": random.choice(["good", "ok", "fine", "na", "none"]),
        "Q12": _generate_grid_answers("Q12", "normal"),
        "Q14": "",
        "status": "complete",
    }


def _generate_straightliner_response(resp_id, timestamp):
    """Generate a response with straightlined grid answers."""
    completion_time = random.randint(120, 300)
    mode = random.choice(["straightline", "pattern"])
    return {
        "respondent_id": resp_id,
        "timestamp": timestamp,
        "completion_time_seconds": completion_time,
        "Q3": random.choice(GOOD_ANSWERS_Q3[:3]),
        "Q7": _generate_grid_answers("Q7", mode),
        "Q9": random.choice(GOOD_ANSWERS_Q9[:3]),
        "Q12": _generate_grid_answers("Q12", mode),
        "Q14": "",
        "status": "complete",
    }


def _generate_profanity_response(resp_id, timestamp):
    """Generate a response containing profanity."""
    completion_time = random.randint(200, 600)
    return {
        "respondent_id": resp_id,
        "timestamp": timestamp,
        "completion_time_seconds": completion_time,
        "Q3": random.choice(PROFANITY_ANSWERS),
        "Q7": _generate_grid_answers("Q7", "normal"),
        "Q9": random.choice(PROFANITY_ANSWERS),
        "Q12": _generate_grid_answers("Q12", "normal"),
        "Q14": random.choice(PROFANITY_ANSWERS + [""]),
        "status": "complete",
    }


def _generate_gibberish_response(resp_id, timestamp):
    """Generate a response containing gibberish."""
    completion_time = random.randint(60, 200)
    return {
        "respondent_id": resp_id,
        "timestamp": timestamp,
        "completion_time_seconds": completion_time,
        "Q3": random.choice(GIBBERISH_ANSWERS),
        "Q7": _generate_grid_answers("Q7", "normal"),
        "Q9": random.choice(GIBBERISH_ANSWERS),
        "Q12": _generate_grid_answers("Q12", "normal"),
        "Q14": random.choice(GIBBERISH_ANSWERS + [""]),
        "status": "complete",
    }


def _generate_duplicate_response(existing_response):
    """Generate a duplicate response (same respondent_id, different timestamp)."""
    dup = existing_response.copy()
    # Slightly different timestamp
    base_ts = datetime.strptime(existing_response["timestamp"], "%Y-%m-%d %H:%M:%S")
    offset = timedelta(minutes=random.randint(5, 120))
    dup["timestamp"] = (base_ts + offset).strftime("%Y-%m-%d %H:%M:%S")
    # Might have slightly different completion time
    dup["completion_time_seconds"] = existing_response["completion_time_seconds"] + random.randint(-30, 30)
    return dup


def generate_survey_responses(
    n_total=200,
    pct_speeders=0.08,
    pct_straightliners=0.06,
    pct_profanity=0.04,
    pct_gibberish=0.05,
    n_duplicates=5,
    seed=42,
):
    """
    Generate a dataset of survey responses with controlled quality issues.

    Returns a list of response dicts.
    """
    random.seed(seed)

    n_speeders = int(n_total * pct_speeders)
    n_straightliners = int(n_total * pct_straightliners)
    n_profanity = int(n_total * pct_profanity)
    n_gibberish = int(n_total * pct_gibberish)
    n_normal = n_total - n_speeders - n_straightliners - n_profanity - n_gibberish

    used_ids = set()
    responses = []

    def _get_unique_id():
        while True:
            rid = _generate_respondent_id()
            if rid not in used_ids:
                used_ids.add(rid)
                return rid

    # Generate normal responses
    for _ in range(n_normal):
        rid = _get_unique_id()
        ts = _generate_timestamp(SURVEY_INFO["launched"])
        responses.append(_generate_normal_response(rid, ts))

    # Generate bad responses
    for _ in range(n_speeders):
        rid = _get_unique_id()
        ts = _generate_timestamp(SURVEY_INFO["launched"])
        responses.append(_generate_speeder_response(rid, ts))

    for _ in range(n_straightliners):
        rid = _get_unique_id()
        ts = _generate_timestamp(SURVEY_INFO["launched"])
        responses.append(_generate_straightliner_response(rid, ts))

    for _ in range(n_profanity):
        rid = _get_unique_id()
        ts = _generate_timestamp(SURVEY_INFO["launched"])
        responses.append(_generate_profanity_response(rid, ts))

    for _ in range(n_gibberish):
        rid = _get_unique_id()
        ts = _generate_timestamp(SURVEY_INFO["launched"])
        responses.append(_generate_gibberish_response(rid, ts))

    # Generate duplicates (pick random existing responses)
    for _ in range(n_duplicates):
        original = random.choice(responses)
        responses.append(_generate_duplicate_response(original))

    # Shuffle
    random.shuffle(responses)

    return responses
