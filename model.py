from dataclasses import dataclass
from datetime import datetime, timedelta
@dataclass
class Forecast:
    date: datetime
    description: str
    icon: str
    temp_max_c: float
    temp_min_c: float

    def temp_range(self, unit: str) -> str:
        if unit == "F":
            high = c_to_f(self.temp_max_c)
            low = c_to_f(self.temp_min_c)
            return f"{high:.0f}° {low:.0f}°"
        return f"{self.temp_max_c:.0f}° {self.temp_min_c:.0f}°"


@dataclass
class CurrentWeather:
    city: str
    temp_c: float
    description: str
    high_c: float
    low_c: float
    updated_at: datetime
    icon: str

    def temp(self, unit: str) -> str:
        if unit == "F":
            return f"{c_to_f(self.temp_c):.0f}°F"
        return f"{self.temp_c:.0f}°C"

    def high_low(self, unit: str) -> str:
        high = c_to_f(self.high_c) if unit == "F" else self.high_c
        low = c_to_f(self.low_c) if unit == "F" else self.low_c
        suffix = "F" if unit == "F" else "C"
        return f"高温 {high:.0f}°{suffix} · 低温 {low:.0f}°{suffix}"

def c_to_f(c: float) -> float:
    return c * 9 / 5 + 32