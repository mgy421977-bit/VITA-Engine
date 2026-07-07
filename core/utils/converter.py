# Unit Converter Utilities

def kw_to_mw(kw: float) -> float:
    return kw / 1000

def m2_to_ha(m2: float) -> float:
    return m2 / 10000

def co2_savings(kwh: float) -> float:
    """Approx 0.5 kg CO2 per kWh"""
    return kwh * 0.5 / 1000  # tons

def calculate_roi(investment: float, annual_savings: float, years: int = 10) -> dict:
    roi = (annual_savings * years / investment) * 100
    payback = investment / annual_savings
    return {"roi_percent": round(roi, 2), "payback_years": round(payback, 1)}

if __name__ == "__main__":
    print(calculate_roi(500000, 120000))