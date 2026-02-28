import asyncio
import asyncio
import base64
import aiohttp
import json

from environs import Env
from aiogram.fsm.state import StatesGroup, State
from aiogram.fsm.context import FSMContext
from aiogram import Router, types, F
from aiogram.filters import Command
from keyboards.keyboards import main_menu,res_menu,steps_menu, params_menu

BASE_URL = "http://127.0.0.1:9000"
user_settings = {}

router = Router()


#Все Стейты если понадобится то расставлю
class DrawState(StatesGroup):
    waiting_prompt = State()
    prompt_ready = State()
    


#конфиг в который сохраняется все параметры для каждого отдельного юзера
def get_cfg(uid):
    if uid not in user_settings:
        user_settings[uid] = {"steps": 20, "width": 512, "height": 512, 'prompt': ""}
    return user_settings[uid]


#старт команда
@router.message(Command("start"))
async def cmd_start(message: types.Message):
    await message.answer("🤖 Привет! Я бот для Easy Diffusion.\nВыбери действие:", reply_markup=main_menu())

#возврат в главное меню
@router.callback_query(F.data == "menu_main")
async def back_to_main_menu(callback: types.CallbackQuery):
    await callback.message.edit_text("🤖 Главное меню:", reply_markup=main_menu())
    await callback.answer()

#открытые параметров
@router.callback_query(F.data == "params")
async def open_settings(callback: types.CallbackQuery):
    await callback.message.edit_text("🛠 Панель управления параметрами:", reply_markup=params_menu())
    await callback.answer()

#выбор разрешения
@router.callback_query(F.data == "params_res")
async def show_res(callback: types.CallbackQuery):
    await callback.message.edit_text("Выберите разрешение:", reply_markup=res_menu())
    await callback.answer()

#выбор шагов
@router.callback_query(F.data == "params_steps")
async def show_steps(callback: types.CallbackQuery):
    await callback.message.edit_text("Выберите количество шагов:", reply_markup=steps_menu())
    await callback.answer()

#колбек на генерация пикчи
@router.callback_query(F.data == "draw_pic")
async def ask_for_prompt(callback: types.CallbackQuery, state:FSMContext):
    await state.set_state(DrawState.waiting_prompt)
    await callback.message.answer("💬 Отправь мне промпт (описание картинки):")
    await callback.answer()



#установка разрешения
@router.callback_query(F.data.startswith("set_res_"))
async def set_resolution(callback: types.CallbackQuery):
    res = callback.data.replace("set_res_", "")
    w, h = map(int, res.split('x'))
    get_cfg(callback.from_user.id).update({"width": w, "height": h})
    await callback.answer(f"✅ Установлено {res}")
    await callback.message.edit_text(f"✅ Выбрано разрешение: {res}", reply_markup=params_menu())

#установка шагов
@router.callback_query(F.data.startswith("set_steps_"))
async def set_steps_val(callback: types.CallbackQuery):
    val = int(callback.data.replace("set_steps_", ""))
    get_cfg(callback.from_user.id)["steps"] = val
    await callback.answer(f"✅ Шагов: {val}")
    await callback.message.edit_text(f"✅ Установлено шагов: {val}", reply_markup=params_menu())

#просмотр параметров
@router.callback_query(F.data == "params_status")
async def show_status(callback: types.CallbackQuery):
    cfg = get_cfg(callback.from_user.id)
    text = (f"⚙️ **Твои настройки:**\n"
            f"• Разрешение: `{cfg['width']}x{cfg['height']}`\n"
            f"• Шаги: `{cfg['steps']}`")
    await callback.message.edit_text(text, parse_mode="Markdown", reply_markup=params_menu())
    await callback.answer()


    
@router.message(F.text, DrawState.waiting_prompt)
async def get_text_prompt(message : types.Message, state :FSMContext):
    #получаем промпт
    user_cfg = get_cfg(message.from_user.id)
    user_cfg["prompt"] = message.text

    await message.answer("🚀 Начинаем делать фото!")
    await state.clear()
    prompt = user_cfg["prompt"]
    msg = await message.answer("🚀 Запрос отправлен в очередь...")

    #основные настройки
    payload = {
        "prompt": prompt,
        "seed": -1,
        "task": "text-to-image",
        "num_outputs": 1,
        "num_inference_steps": user_cfg['steps'],
        "width": user_cfg['width'],
        "height": user_cfg['height'],
        "use_stable_diffusion_model": "sd-v1-5",
        "sampler_name": "euler_a",
    }
    try:
        async with aiohttp.ClientSession() as session:
            #отправляем запрос на генерацию
            async with session.post(f"{BASE_URL}/render", json=payload) as resp:
                data = await resp.json()
                
                #получаем айди задачи
                task_id = data.get('task')
                if not task_id:
                    await msg.edit_text("❌ Сервер не выдал ID задачи. Проверь модель в браузере!")
                    return

                await msg.edit_text(f"⏳ Модель работает (ID: {task_id})...")

                #поллинг 2 минуты

                for attempt in range(60):
                    await asyncio.sleep(2)
                    

                    async with session.get(f"{BASE_URL}/image/stream/{task_id}") as img_resp:
                        # сервер прислал картинку в бинарном виде
                        if img_resp.status == 200 and "image" in img_resp.content_type:
                            image_bytes = await img_resp.read()
                            
                            photo = types.BufferedInputFile(image_bytes, filename="result.jpg")
                            #await message.send_photo(message.chat.id, photo, caption="✨ Готово!")
                            await message.answer_photo(photo=photo, caption="✨ Готово!" )
                            await msg.delete()
                            return
                        
                        # сервер прислал в джсоне
                        elif img_resp.status == 200:
                            try:
                                # читаем как текс
                                text_data = await img_resp.text()
                                #берем только первый объект
                                import json
                                img_json = json.loads(text_data.split('\n')[0])
                                
                                if img_json.get("status") == "succeeded":
                                    image_base64 = img_json["output"][0]["data"]
                                    if "," in image_base64:
                                        image_base64 = image_base64.split(",")[1]
                                    
                                    image_bytes = base64.b64decode(image_base64)
                                    photo = types.BufferedInputFile(image_bytes, filename="result.jpg")
                                    await message.answer_photo(photo=photo, caption="✨ Готово!" )
                                    #await message.send_photo(message.chat.id, photo, caption="✨ Готово!")
                                    await msg.delete()
                                    return
                                else:
                                    print(f"Статус: {img_json.get('status')}")
                            except Exception as parse_err:
                                print(f"Ошибка парсинга статуса: {parse_err}")
                                continue
                await msg.edit_text("⌛ Время ожидания вышло. Попробуй еще раз!")

    except Exception as e:
        await msg.edit_text(f"🆘 Ошибка связи: {e}")


@router.message(F.text)
async def rand_text(message: types.Message):
    await message.answer("Я не понимаю что ты хочешь")
