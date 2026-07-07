# Product Database Loader

from core.database.manager import db

def get_panel(code: str):
    return db.get_product(code)

def get_inverter(code: str):
    return db.get_product(code)

def get_battery(code: str):
    return db.get_product(code)

if __name__ == "__main__":
    print(get_panel("PAN-ACS-620-001"))
    print(get_inverter("INV-HUA-100-001"))
    print(get_battery("BAT-FOX-10-001"))