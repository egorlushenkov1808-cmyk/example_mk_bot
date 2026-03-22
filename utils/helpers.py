from datetime import date, time

MONTHS_RU = {
    1: "января", 2: "февраля", 3: "марта", 4: "апреля",
    5: "мая", 6: "июня", 7: "июля", 8: "августа",
    9: "сентября", 10: "октября", 11: "ноября", 12: "декабря",
}

WEEKDAYS_RU = {
    0: "понедельник", 1: "вторник", 2: "среда", 3: "четверг",
    4: "пятница", 5: "суббота", 6: "воскресенье",
}


def format_date_ru(d: date) -> str:
    """12 марта 2025, воскресенье"""
    wd = WEEKDAYS_RU[d.weekday()]
    return f"{d.day} {MONTHS_RU[d.month]} {d.year}, {wd}"


def format_date_short(d: date) -> str:
    """12.03.2025"""
    return d.strftime("%d.%m.%Y")


def format_time(t: time) -> str:
    """14:30"""
    return t.strftime("%H:%M")


def format_price(price) -> str:
    if not price or float(price) == 0:
        return "Бесплатно"
    return f"{float(price):,.0f} ₽".replace(",", " ")


def format_duration(minutes: int) -> str:
    h = minutes // 60
    m = minutes % 60
    if h and m:
        return f"{h} ч {m} мин"
    if h:
        return f"{h} ч"
    return f"{m} мин"


def parse_date(text: str) -> date | None:
    """Парсит дату из формата ДД.ММ.ГГГГ или ДД.ММ.ГГ"""
    text = text.strip()
    for fmt in ("%d.%m.%Y", "%d.%m.%y", "%d/%m/%Y", "%d-%m-%Y"):
        try:
            return date(*__import__("time").strptime(text, fmt)[:3])
        except ValueError:
            continue
    return None


def parse_time(text: str) -> time | None:
    """Парсит время из формата ЧЧ:ММ"""
    text = text.strip().replace(".", ":").replace("-", ":")
    try:
        parts = text.split(":")
        return time(int(parts[0]), int(parts[1]))
    except Exception:
        return None


def normalize_phone(raw: str) -> str | None:
    """Нормализует номер телефона к формату +7XXXXXXXXXX"""
    digits = "".join(filter(str.isdigit, raw))
    if len(digits) == 11 and digits.startswith(("7", "8")):
        return "+7" + digits[1:]
    if len(digits) == 10:
        return "+7" + digits
    if len(digits) > 10:
        return "+" + digits
    return None
