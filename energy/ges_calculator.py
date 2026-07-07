# GES Calculator Stub

def calculate_ges(pv_capacity_kw: float, location: str = "Izmir"):
    """Basic GES production estimation stub"""
    print(f"GES Calculator for {location} - {pv_capacity_kw} kW")
    # TODO: Implement full calculation with PVGIS, irradiation data etc.
    return {"annual_kwh": pv_capacity_kw * 1400, "roi_years": 5.5}

if __name__ == "__main__":
    result = calculate_ges(100)
    print(result)