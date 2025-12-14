import asyncio
import random
import time
import os
from aiogram import Bot, Dispatcher, types, Router
# ИСПРАВЛЕНО: Явно импортируем Command из aiogram.filters
from aiogram.filters import Command 

# --- КОНФИГУРАЦИЯ ---
# !!! ВСТАВЛЕННЫЕ ЗНАЧЕНИЯ ПОЛЬЗОВАТЕЛЯ !!!
TELEGRAM_BOT_TOKEN = "8543450940:AAFWctYg8BbJN1X_Tcp9c8ta0AbZEHk5rmg" 
TELEGRAM_CHAT_ID = -1003368784678  # ID чата (канала), куда отправлять сообщения
SEND_INTERVAL_SECONDS = 300       # Интервал отправки (5 минут)
COUNTER_FILE = "counter.txt"      # Имя файла для сохранения счетчика
# ---------------------

# РАБОЧИЕ FILE ID СТИКЕРОВ
STICKER_FILE_IDS = [
    "CAACAgIAAxkBAAPxaT6jyP4F8_2_Wa3_YuyFayEcQ-YAAneJAAJn_fhJ43GzZwfq4lU2BA"
]

# ГЛОБАЛЬНЫЕ ПЕРЕМЕННЫЕ
stickers_sent_count = 0  # Текущий счетчик
status_message_id = None # ID сообщения, которое мы будем обновлять
scheduled_job = None     # Ссылка на запущенную периодическую задачу

router = Router()

# =================================================================
# ФУНКЦИИ ДЛЯ РАБОТЫ С ФАЙЛОМ СЧЕТЧИКА
# =================================================================

def load_counter():
    """Загружает счетчик из файла."""
    if os.path.exists(COUNTER_FILE):
        try:
            with open(COUNTER_FILE, 'r') as f:
                return int(f.read().strip())
        except ValueError:
            print(f"[{time.strftime('%H:%M:%S')}] ⚠️ В файле {COUNTER_FILE} найдено неверное значение. Начинаем с 0.")
            return 0
    return 0

def save_counter(count):
    """Сохраняет счетчик в файл."""
    with open(COUNTER_FILE, 'w') as f:
        f.write(str(count))


# =================================================================
# 1. ФУНКЦИЯ ДЛЯ ПЕРИОДИЧЕСКОЙ ОТПРАВКИ СТИКЕРОВ
# =================================================================

async def send_periodic_sticker(bot: Bot):
    """Асинхронная задача, которая отправляет случайный стикер, увеличивает счетчик и обновляет статус."""
    
    global stickers_sent_count
    global status_message_id
    
    # Бесконечный цикл для периодической отправки
    while True:
        # 1. УВЕЛИЧЕНИЕ И СОХРАНЕНИЕ СЧЕТЧИКА
        stickers_sent_count += 1
        save_counter(stickers_sent_count) # Сохраняем новое значение
        
        sticker_to_send = random.choice(STICKER_FILE_IDS)
        
        try:
            # 2. ОТПРАВКА СТИКЕРА
            await bot.send_sticker(
                chat_id=TELEGRAM_CHAT_ID, 
                sticker=sticker_to_send
            )
            print(f"[{time.strftime('%H:%M:%S')}] ✅ Стикер ({stickers_sent_count}) отправлен успешно.")
            
            # 3. ОБНОВЛЕНИЕ СТАТУСНОГО СООБЩЕНИЯ
            if status_message_id:
                status_text = f"Всего отправлено: {stickers_sent_count} тапок."
                
                await bot.edit_message_text(
                    chat_id=TELEGRAM_CHAT_ID, 
                    message_id=status_message_id, 
                    text=status_text
                )
                print(f"[{time.strftime('%H:%M:%S')}] 🛠️ Статус обновлен. Всего отправлено: {stickers_sent_count}")

        except Exception as e:
            # Логирование ошибок
            print(f"[{time.strftime('%H:%M:%S')}] ❌ Критическая ошибка: {e}")
            
        # 4. Ожидаем следующий интервал
        await asyncio.sleep(SEND_INTERVAL_SECONDS)


# =================================================================
# 2. КОМАНДЫ ДЛЯ УПРАВЛЕНИЯ БОТОМ
# =================================================================

@router.message(Command(commands=['start', 'help']))
async def cmd_start(message: types.Message):
    """Информация о запущенном боте."""
    
    status_text = f"На данный момент отправлено: {stickers_sent_count} тапок."
    
    if scheduled_job and not scheduled_job.done():
        await message.reply(
            f"👋 **Бот запущен и рассылка активна!**\n"
            f"Интервал: {SEND_INTERVAL_SECONDS // 60} минут.\n"
            f"{status_text}\n"
            f"Используйте команду `/stop` для остановки."
        )
    else:
        await message.reply("👋 Бот запущен, но рассылка не активна. Должна была запуститься автоматически. Проверьте консоль на наличие ошибок.")


@router.message(Command(commands=['stop']))
async def cmd_stop(message: types.Message):
    """Остановка периодической рассылки."""
    global scheduled_job
    
    if scheduled_job and not scheduled_job.done():
        scheduled_job.cancel()
        scheduled_job = None
        await message.reply("🛑 Рассылка стикеров остановлена.")
    else:
        await message.reply("Рассылка стикеров не была запущена.")


# =================================================================
# 3. ЗАПУСК БОТА С АВТОМАТИЧЕСКОЙ НАСТРОЙКОЙ
# =================================================================

async def main():
    """Основная функция для инициализации, отправки статуса и автозапуска."""
    
    global status_message_id
    global scheduled_job
    global stickers_sent_count
    
    # 1. Загрузка сохраненного счетчика
    stickers_sent_count = load_counter()
    print(f"[{time.strftime('%H:%M:%S')}] 💾 Загружено начальное значение счетчика: {stickers_sent_count}")

    bot = Bot(token=TELEGRAM_BOT_TOKEN)
    dp = Dispatcher()
    dp.include_router(router)
    
    # 2. Отправка начального сообщения о статусе (с учетом загруженного счетчика)
    initial_text = f"Всего отправлено: {stickers_sent_count} тапок."
    try:
        # Отправляем сообщение и получаем его ID для последующих обновлений
        status_message = await bot.send_message(
            chat_id=TELEGRAM_CHAT_ID, 
            text=initial_text
        )
        status_message_id = status_message.message_id
        print(f"[{time.strftime('%H:%M:%S')}] 📧 Сообщение статуса отправлено. ID: {status_message_id}")
    except Exception as e:
        print(f"[{time.strftime('%H:%M:%S')}] ❌ Критическая ошибка при отправке начального сообщения (проверьте ID чата и права бота): {e}")

    # 3. Немедленный запуск периодической задачи рассылки
    scheduled_job = asyncio.create_task(send_periodic_sticker(bot))
    print(f"[{time.strftime('%H:%M:%S')}] 🚀 Рассылка стикеров запущена автоматически.")

    # 4. Запуск Polling для приема команд /start и /stop
    await dp.start_polling(bot)

if __name__ == '__main__':
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n👋 Бот остановлен пользователем. Текущий счетчик сохранен.")
    except Exception as e:
        print(f"\nКритическая ошибка: {e}")
