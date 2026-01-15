import sys
from typing import List, Optional, Tuple
from dataclasses import dataclass
from datetime import datetime, timedelta
import requests
from PyQt6.QtCore import Qt
from PyQt6.QtGui import QColor, QPalette
from PyQt6.QtWidgets import (
    QApplication,
    QButtonGroup,
    QComboBox,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
    QFrame,
)
from model import CurrentWeather, Forecast







class WeatherFetcher:
    """使用Open-Meteo获取天气(无需API密钥),并提供离线备用"""

    city_coords = {
        "广州": (23.1291, 113.2644),
        "深圳": (22.5431, 114.0579),
        "北京": (39.9042, 116.4074),
        "上海": (31.2304, 121.4737),
        "杭州": (30.2741, 120.1551),
        "武汉": (30.5928, 114.3055),
    }

    weather_code_map = {
        0: ("晴朗", "☀️"),
        1: ("晴间多云", "🌤️"),
        2: ("多云", "⛅"),
        3: ("阴", "☁️"),
        45: ("有雾", "🌫️"),
        48: ("雾凇", "🌫️"),
        51: ("毛毛雨", "🌦️"),
        53: ("小雨", "🌦️"),
        55: ("中雨", "🌧️"),
        61: ("小雨", "🌧️"),
        63: ("中雨", "🌧️"),
        65: ("大雨", "🌧️"),
        71: ("小雪", "🌨️"),
        73: ("中雪", "🌨️"),
        75: ("大雪", "❄️"),
        95: ("雷阵雨", "⛈️"),
    }

    def fetch(self, city: str) -> Tuple[CurrentWeather, List[Forecast]]:
        print(f"\n===== 开始获取 [{city}] 的天气数据 =====")
        city = city.strip() or "广州"
        coords = self.city_coords.get(city)
        
        if not coords:
            print(f"未匹配到 [{city}] 精确坐标，尝试模糊匹配...")
            # 尝试部分匹配
            for name, value in self.city_coords.items():
                if city in name:
                    coords = value
                    city = name
                    print(f"模糊匹配成功：{city} - 坐标 {coords}")
                    break

        if not coords:
            print(f"未匹配到 [{city}] 坐标，使用本地备用数据")
            return self._fallback(city)

        lat, lon = coords
        print(f"匹配到 [{city}] 坐标：纬度 {lat}，经度 {lon}")
        url = (
            "https://api.open-meteo.com/v1/forecast"
            "?hourly=temperature_2m,weathercode"
            "&daily=weathercode,temperature_2m_max,temperature_2m_min"
            "&current_weather=true&timezone=auto"
            f"&latitude={lat}&longitude={lon}"
        )
        try:
            print(f"正在请求在线接口：{url[:50]}...")
            resp = requests.get(url, timeout=5)
            resp.raise_for_status()
            data = resp.json()
            print("在线接口请求成功，开始解析数据")
            return self._parse_api(city, data)
        except Exception as e:
            print(f"在线接口请求失败：{str(e)[:50]}，使用本地备用数据")
            return self._fallback(city)

    def _parse_api(self, city: str, data: dict) -> Tuple[CurrentWeather, List[Forecast]]:
        current = data.get("current_weather", {})
        daily = data.get("daily", {})
        temps_max = daily.get("temperature_2m_max", [])
        temps_min = daily.get("temperature_2m_min", [])
        codes = daily.get("weathercode", [])
        times = daily.get("time", [])

        forecasts: List[Forecast] = []
        for i in range(0, min(len(times), 7)):
            date = datetime.fromisoformat(times[i])
            code = codes[i] if i < len(codes) else 0
            desc, icon = self.weather_code_map.get(code, ("多云", "⛅"))
            forecasts.append(
                Forecast(
                    date=date,
                    description=desc,
                    icon=icon,
                    temp_max_c=float(temps_max[i]) if i < len(temps_max) else 0,
                    temp_min_c=float(temps_min[i]) if i < len(temps_min) else 0,
                )
            )

        today_high = temps_max[0] if temps_max else current.get("temperature", 0)
        today_low = temps_min[0] if temps_min else current.get("temperature", 0)
        code = int(current.get("weathercode", codes[0] if codes else 0))
        desc, icon = self.weather_code_map.get(code, ("晴朗", "☀️"))

        current_weather = CurrentWeather(
            city=city,
            temp_c=float(current.get("temperature", 0)),
            description=desc,
            high_c=float(today_high),
            low_c=float(today_low),
            updated_at=datetime.utcnow(),
            icon=icon,
        )
        
        print(f"解析完成 - 当前天气：{city} {current_weather.temp_c}°C {desc}")
        print(f"未来7天预报数量：{len(forecasts)} 条")
        return current_weather, forecasts

    def _fallback(self, city: str) -> Tuple[CurrentWeather, List[Forecast]]:
        base_date = datetime.now().date()
        sample = [
            ("晴朗", "☀️", 28, 16),
            ("多云", "⛅", 16, 11),
            ("多云", "🌤️", 15, 12),
            ("晴转多云", "🌤️", 19, 13),
            ("晴朗", "☀️", 22, 13),
            ("晴朗", "☀️", 23, 13),
        ]
        forecasts: List[Forecast] = []
        for i, (desc, icon, high, low) in enumerate(sample):
            forecasts.append(
                Forecast(
                    date=datetime.combine(base_date + timedelta(days=i), datetime.min.time()),
                    description=desc,
                    icon=icon,
                    temp_max_c=high,
                    temp_min_c=low,
                )
            )

        today = forecasts[0]
        current = CurrentWeather(
            city=city or "广州",
            temp_c=today.temp_max_c,
            description=today.description,
            high_c=today.temp_max_c,
            low_c=today.temp_min_c,
            updated_at=datetime.now(),
            icon=today.icon,
        )
        
        print(f"备用数据加载完成 - 当前天气：{city} {current.temp_c}°C {desc}")
        return current, forecasts


class ForecastCard(QWidget):
    def __init__(self, forecast: Forecast, unit: str, parent=None):
        super().__init__(parent)
        self.forecast = forecast
        self.unit = unit
        self._build()

    def _build(self):
        layout = QVBoxLayout()
        layout.setContentsMargins(12, 8, 12, 8)
        layout.setSpacing(4)

        day_label = QLabel(self.forecast.date.strftime("周%a"))
        day_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        day_label.setStyleSheet("font-size: 13px; color: #42526E;")

        icon_label = QLabel(self.forecast.icon)
        icon_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        icon_label.setStyleSheet("font-size: 22px;")

        temp_label = QLabel(self.forecast.temp_range(self.unit))
        temp_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        temp_label.setStyleSheet("font-size: 13px; color: #42526E;")

        layout.addWidget(day_label)
        layout.addWidget(icon_label)
        layout.addWidget(temp_label)

        card = QFrame()
        card.setObjectName("card")
        card.setLayout(layout)
        card.setStyleSheet(
            """
            QFrame#card {
                background: #F7F9FC;
                border-radius: 10px;
                border: 1px solid #EDF2F7;
            }
            """
        )

        outer = QVBoxLayout()
        outer.addWidget(card)
        outer.setContentsMargins(0, 0, 0, 0)
        self.setLayout(outer)

    def update_unit(self, unit: str):
        self.unit = unit
        self._build()


class WeatherWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.fetcher = WeatherFetcher()
        self.current_weather: Optional[CurrentWeather] = None
        self.forecasts: List[Forecast] = []
        self.unit = "C"
        self.cards: List[ForecastCard] = []
        self.setWindowTitle("天气预报 | PyQt6")
        self.resize(760, 520)
        self._build_ui()
        print("\n应用初始化完成，默认加载【广州】天气")
        self.load_weather("广州")

    def _build_ui(self):
        container = QWidget()
        main_layout = QVBoxLayout()
        main_layout.setContentsMargins(24, 24, 24, 16)
        main_layout.setSpacing(16)

        # Top bar
        top_row = QHBoxLayout()
        self.city_combo = QComboBox()
        self.city_combo.addItems(list(self.fetcher.city_coords.keys()))
        self.city_combo.setEditable(False)
        self.city_combo.setFixedWidth(200)
        self.city_combo.setCurrentText("广州")
        self.city_combo.currentIndexChanged.connect(
            lambda _: self.load_weather(self.city_combo.currentText())
        )

        refresh_btn = QPushButton("更新")
        refresh_btn.clicked.connect(lambda: self.load_weather(self.city_combo.currentText()))

        # Unit toggle
        self.c_btn = QPushButton("°C")
        self.f_btn = QPushButton("°F")
        self.c_btn.setCheckable(True)
        self.f_btn.setCheckable(True)
        self.c_btn.setChecked(True)
        toggle_group = QButtonGroup(self)
        toggle_group.setExclusive(True)
        toggle_group.addButton(self.c_btn)
        toggle_group.addButton(self.f_btn)
        self.c_btn.clicked.connect(lambda: self.change_unit("C"))
        self.f_btn.clicked.connect(lambda: self.change_unit("F"))

        unit_wrap = QHBoxLayout()
        unit_wrap.setSpacing(4)
        unit_wrap.addWidget(self.c_btn)
        unit_wrap.addWidget(self.f_btn)

        top_row.addWidget(self.city_combo)
        top_row.addWidget(refresh_btn)
        top_row.addStretch()
        top_row.addLayout(unit_wrap)

        # Current weather block
        current_card = QFrame()
        current_card.setObjectName("currentCard")
        current_layout = QVBoxLayout()
        current_layout.setSpacing(6)

        self.location_label = QLabel("--")
        self.location_label.setStyleSheet("font-size: 18px; color: #42526E;")

        self.time_label = QLabel("--")
        self.time_label.setStyleSheet("font-size: 12px; color: #6B778D;")

        self.temp_label = QLabel("--")
        self.temp_label.setStyleSheet("font-size: 64px; font-weight: 600; color: #222; line-height: 1;")

        self.condition_label = QLabel("--")
        self.condition_label.setStyleSheet("font-size: 18px; color: #42526E;")

        self.high_low_label = QLabel("--")
        self.high_low_label.setStyleSheet("font-size: 14px; color: #6B778D;")

        current_layout.addWidget(self.location_label)
        current_layout.addWidget(self.time_label)
        current_layout.addSpacing(4)
        current_layout.addWidget(self.temp_label)
        current_layout.addWidget(self.condition_label)
        current_layout.addWidget(self.high_low_label)

        current_card.setLayout(current_layout)
        current_card.setStyleSheet(
            """
            QFrame#currentCard {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
                    stop:0 #FFF3C4, stop:1 #FFE0A3);
                border-radius: 16px;
                padding: 18px;
                border: 1px solid #F5D29F;
            }
            """
        )

        # Forecast area
        forecast_wrap = QVBoxLayout()
        forecast_title = QLabel("未来预报")
        forecast_title.setStyleSheet("font-size: 16px; color: #42526E;")

        self.forecast_container = QWidget()
        self.forecast_layout = QHBoxLayout()
        self.forecast_layout.setSpacing(10)
        self.forecast_layout.addStretch()
        self.forecast_container.setLayout(self.forecast_layout)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setWidget(self.forecast_container)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

        forecast_wrap.addWidget(forecast_title)
        forecast_wrap.addWidget(scroll)

        main_layout.addLayout(top_row)
        main_layout.addWidget(current_card)
        main_layout.addLayout(forecast_wrap)

        container.setLayout(main_layout)
        self.setCentralWidget(container)

    def change_unit(self, unit: str):
        print(f"\n切换温度单位：{self.unit} → {unit}")
        if self.unit == unit:
            return
        self.unit = unit
        self._refresh_ui()

    def load_weather(self, city: str):
        self.location_label.setText(f"正在更新 {city}…")
        QApplication.processEvents()
        current, forecasts = self.fetcher.fetch(city)
        self.current_weather = current
        self.forecasts = forecasts
        self._refresh_ui()

    def _refresh_ui(self):
        if not self.current_weather:
            return
        c = self.current_weather
        self.location_label.setText(f"{c.city}")
        self.time_label.setText(f"更新于：{c.updated_at.strftime('%Y-%m-%d %H:%M')}")
        self.temp_label.setText(f"{c.icon}  {c.temp(self.unit)}")
        self.condition_label.setText(c.description)
        self.high_low_label.setText(c.high_low(self.unit))

        # Update buttons style
        active = "background:#2D9CDB;color:white;border:1px solid #2D9CDB;border-radius:8px;padding:6px 10px;"
        inactive = "background:white;color:#42526E;border:1px solid #DDE3EA;border-radius:8px;padding:6px 10px;"
        self.c_btn.setStyleSheet(active if self.unit == "C" else inactive)
        self.f_btn.setStyleSheet(active if self.unit == "F" else inactive)

        # Forecast cards
        # Clear previous (except trailing stretch)
        while self.forecast_layout.count() > 1:
            item = self.forecast_layout.takeAt(0)
            widget = item.widget()
            if widget:
                widget.setParent(None)

        self.cards = []
        for fc in self.forecasts:
            card = ForecastCard(fc, self.unit)
            self.cards.append(card)
            self.forecast_layout.insertWidget(self.forecast_layout.count() - 1, card)

        self.forecast_container.adjustSize()
        
        print(f"UI刷新完成-当前显示：{c.city} {c.temp(self.unit)} {c.description}")


def main():
    app = QApplication(sys.argv)

    palette = app.palette()
    palette.setColor(QPalette.ColorRole.Window, QColor("#F5F7FB"))
    app.setPalette(palette)

    window = WeatherWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()