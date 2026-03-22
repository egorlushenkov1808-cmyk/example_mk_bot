from aiogram.filters.callback_data import CallbackData


class CategoryCb(CallbackData, prefix="cat"):
    id: int


class WorkshopCb(CallbackData, prefix="wsh"):
    id: int


class SessionCb(CallbackData, prefix="ses"):
    id: int


class BookCb(CallbackData, prefix="book"):
    session_id: int


class MyRegCb(CallbackData, prefix="mreg"):
    id: int


class CancelRegCb(CallbackData, prefix="creg"):
    id: int
    confirmed: int = 0  # 0 — ещё не подтверждено, 1 — подтверждено


class AdminSessionCb(CallbackData, prefix="adm_ses"):
    id: int
    action: str  # view | cancel | clients | confirm_cancel


class WorkshopSelectCb(CallbackData, prefix="wsh_sel"):
    id: int  # 0 = создать новый МК


class AdminCategoryCb(CallbackData, prefix="adm_cat"):
    id: int


class BroadcastTargetCb(CallbackData, prefix="bcast"):
    target: str   # all | session
    session_id: int = 0


class AttendCb(CallbackData, prefix="attend"):
    reg_id: int
    value: int  # 1 — был, 0 — не был


class CategoryMgmtCb(CallbackData, prefix="cat_mgmt"):
    id: int
    action: str  # edit | delete | confirm_delete
