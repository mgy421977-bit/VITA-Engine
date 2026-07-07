# Project Model

from core.utils.vita_id import generate_vita_id
from core.utils.logger import log_info

class Project:
    def __init__(self, name: str, project_type: str = "solar", location: str = "Izmir"):
        self.project_id = generate_vita_id("PROJ")
        self.name = name
        self.type = project_type
        self.location = location
        self.created_at = datetime.datetime.now().isoformat()
        log_info(f"New project created: {self.project_id} - {name}")

    def to_dict(self):
        return self.__dict__

if __name__ == "__main__":
    p = Project("Test Projesi")
    print(p.to_dict())