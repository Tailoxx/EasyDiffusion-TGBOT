from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram import types




def main_menu():
    builder = InlineKeyboardBuilder()
    builder.button(text="🎨 Рисовать", callback_data="draw_pic")
    builder.button(text="⚙️ Настройки", callback_data="params")
    builder.adjust(2)
    return builder.as_markup()

def params_menu():
    builder = InlineKeyboardBuilder()
    builder.row(types.InlineKeyboardButton(text="📏 Разрешение", callback_data="params_res"))
    builder.row(types.InlineKeyboardButton(text="👣 Шаги (Steps)", callback_data="params_steps"))
    builder.row(types.InlineKeyboardButton(text="📊 Текущие настройки", callback_data="params_status")) # Исправлено
    builder.row(types.InlineKeyboardButton(text="⬅️ Назад в главное меню", callback_data="menu_main")) # Исправлено
    return builder.as_markup()

def res_menu():
    builder = InlineKeyboardBuilder()
    resolutions = [
        ("1:1 Малый", "448x448"), ("1:1 Стандарт", "512x512"), ("1:1 Большой", "768x768"),
        ("2:3 Портрет", "512x768"), ("9:16 iPhone", "512x912"),
        ("3:2 Альбом", "768x512"), ("16:9 Кино", "912x512"), ("21:9 Панорама", "1024x448")
    ]
    for txt, val in resolutions:
        builder.add(types.InlineKeyboardButton(text=txt, callback_data=f"set_res_{val}"))
    builder.adjust(2)
    builder.row(types.InlineKeyboardButton(text="⬅️ Назад", callback_data="params")) # Исправлено
    return builder.as_markup()

def steps_menu():
    builder = InlineKeyboardBuilder()
    for s in [15, 20, 25, 30, 40, 50]:
        builder.add(types.InlineKeyboardButton(text=str(s), callback_data=f"set_steps_{s}"))
    builder.adjust(3)
    builder.row(types.InlineKeyboardButton(text="⬅️ Назад", callback_data="params")) # Исправлено
    return builder.as_markup()