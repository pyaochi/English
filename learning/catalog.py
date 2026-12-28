"""Navigation metadata only. Teaching content is stored in Lesson."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Skill:
    key: str
    name: str
    icon: str
    description: str


SKILLS = [
    Skill("grammar", "Grammar", "book-open-text", "Build accurate sentences"),
    Skill("vocabulary", "Vocabulary", "layers", "Expand your word bank"),
    Skill("reading", "Reading", "book-open", "Improve comprehension"),
    Skill("writing", "Writing", "pen-line", "Express ideas clearly"),
    Skill("speaking", "Speaking", "mic", "Speak with confidence"),
    Skill("listening", "Listening", "headphones", "Train your ear"),
]
BY_KEY = {s.key: s for s in SKILLS}
GROUPS = [
    ("Overview", [
        ("dashboard", "Dashboard", "layout-dashboard"),
        ("path", "Learning Path", "route"),
        ("quests", "Challenges", "target"),
        ("progress", "Progress", "chart-no-axes-column"),
    ]),
    ("Skills", [(s.key, s.name, s.icon) for s in SKILLS]),
    ("Practice & Tests", [
        ("practice", "Practice", "dumbbell"),
        ("exams", "Examinations", "clipboard-list"),
        ("ielts", "IELTS Preparation", "graduation-cap"),
    ]),
    ("Resources", [
        ("tutor", "AI Tutor", "sparkles"),
        ("library", "Knowledge Library", "library"),
        ("settings", "Settings", "settings"),
    ]),
]
PAGES = {key: name for _, group in GROUPS for key, name, icon in group}
PLANNED = {
    "exams": "Review your results and practice the skills you want to improve.",
}
