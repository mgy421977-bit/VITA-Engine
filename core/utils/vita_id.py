# VITA ID Generator

import uuid
import datetime

def generate_vita_id(prefix: str = "VITA") -> str:
    """Generates unique VITA Project/Product ID"""
    timestamp = datetime.datetime.now().strftime("%Y%m%d")
    unique = str(uuid.uuid4())[:8].upper()
    return f"{prefix}-{timestamp}-{unique}"

if __name__ == "__main__":
    print(generate_vita_id("PROJ"))
    print(generate_vita_id("PAN"))