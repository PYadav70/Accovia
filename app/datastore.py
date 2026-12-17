
import json
from pathlib import Path
from datetime import datetime
from threading import RLock


BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
ACTION_LOG = BASE_DIR / "actions_log.jsonl"
LOCK = RLock()


def load_json(filename):
    file_path = DATA_DIR / filename

    with open(file_path, "r", encoding="utf-8") as file:
        return json.load(file)


class DataStore:

    def __init__(self):
        self.reset()

    def reset(self):
        self.actions = []
        ACTION_LOG.write_text("", encoding="utf-8")
        self.students = load_json("students.json")
        self.parents = load_json("parents.json")
        self.coaches = load_json("coaches.json")
        self.roadmaps = load_json("roadmaps.json")
        self.sessions = load_json("sessions.json")
        self.progress_logs = load_json("progress_logs.json")
        self.faqs = load_json("faqs.json")
        self.meta = load_json("meta.json")

        self.now = datetime.fromisoformat(
            self.meta["now"]
        )


    def append_action(self, action):
        with ACTION_LOG.open("a", encoding="utf-8") as file:
            file.write(json.dumps(action, ensure_ascii=False) + "\n")
        self.actions.append(action)


store = DataStore()
