# Water Result Model
class WaterResult:
    def __init__(self, data: dict):
        self.data = data

    def to_dict(self):
        return self.data

    def get_water_score(self):
        return self.data.get("efficiency_score", 85)