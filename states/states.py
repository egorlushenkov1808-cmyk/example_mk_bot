from aiogram.fsm.state import State, StatesGroup


class BookingStates(StatesGroup):
    waiting_name = State()
    waiting_phone = State()


class NewWorkshopStates(StatesGroup):
    waiting_title = State()
    waiting_description = State()
    waiting_category = State()
    waiting_master = State()
    waiting_price = State()
    waiting_duration = State()
    waiting_photo = State()


class AddSessionStates(StatesGroup):
    # Для существующего МК — обновление мастера и цены перед добавлением сеанса
    waiting_master_update = State()
    waiting_price_update = State()
    # Данные сеанса
    waiting_date = State()
    waiting_time = State()
    waiting_location = State()
    waiting_max_participants = State()
    confirming = State()


class BroadcastStates(StatesGroup):
    waiting_message = State()
    confirming = State()


class CategoryStates(StatesGroup):
    waiting_name = State()
    waiting_emoji = State()
    editing_name = State()
    editing_emoji = State()
