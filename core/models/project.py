# Project Model

from datetime import datetime

from core.utils.logger import log_info
from core.utils.vita_id import generate_vita_id


class Project:
    def __init__(self, name: str, project_type: str = "solar", location: str = "Izmir"):
        if not name or not name.strip():
            raise ValueError("Proje adı boş olamaz.")
        self.project_id = generate_vita_id("PROJ")
        self.name = name.strip()
        self.type = project_type
        self.location = location
        self.created_at = datetime.now().isoformat(timespec="seconds")
        log_info(f"New project created: {self.project_id} - {self.name}")

    def to_dict(self):
        return self.__dict__.copy()
