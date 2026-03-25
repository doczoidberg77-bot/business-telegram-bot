import os
import sys

from telegram import BotCommand, InputFile, Update
from telegram.ext import Application, CommandHandler, ConversationHandler, MessageHandler, filters, ContextTypes
from sales_db import (
    init_database,
    add_sale,
    get_last_sales,
    get_totals,
    export_to_excel,
    delete_sale
)

def _token():
    token = os.getenv("BOT_TOKEN")
    if not token or not token.strip():
        print(
            "Ошибка: задайте переменную окружения BOT_TOKEN (токен от @BotFather).",
            file=sys.stderr,
        )
        sys.exit(1)
    return token.strip()

# Состояния для диалога добавления продажи
PRICE, QUANTITY = range(2)

# Состояния для диалога удаления продажи
DELETE_ID = 2

async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик команды /start"""
    # Инициализируем базу данных при первом запуске
    init_database()
    
    message = (
        "👋 Бот учёта продаж запущен!\n\n"
        "📋 Доступные команды:\n"
        "/start - Запустить бота\n"
        "/help - Показать справку\n"
        "/add - Добавить продажу\n"
        "/delete - Удалить запись\n"
        "/stats - Показать статистику\n"
        "/last [n] - Последние продажи\n"
        "/export - Экспорт в Excel"
    )
    await update.message.reply_text(message)

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик команды /help"""
    message = (
        "📋 Справка по боту учёта продаж\n\n"
        "Команды:\n"
        "/start - Запустить бота и увидеть список всех команд\n"
        "/help - Показать эту справку с описанием всех команд\n"
        "/add - Добавить новую продажу (бот запросит цену и количество пошагово)\n"
        "/delete - Удалить запись (бот запросит ID записи)\n"
        "/stats - Показать общую статистику: количество продаж, выручку и прибыль\n"
        "/last [n] - Показать последние продажи (по умолчанию 5, максимум 20)\n"
        "/export — выгрузить данные в Excel (файл придёт в этот чат)"
    )
    await update.message.reply_text(message)

async def add_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Начало диалога добавления продажи - запрашивает цену"""
    await update.message.reply_text("💰 Введите цену товара (в рублях):")
    return PRICE

async def receive_price(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Получает цену и запрашивает количество"""
    try:
        price = float(update.message.text)
        
        if price <= 0:
            await update.message.reply_text("❌ Цена должна быть больше нуля! Попробуйте снова:")
            return PRICE
        
        # Сохраняем цену в контексте
        context.user_data['price'] = price
        
        await update.message.reply_text("📦 Введите количество товара (штук):")
        return QUANTITY
        
    except ValueError:
        await update.message.reply_text("❌ Ошибка: введите корректное число (например: 100.50). Попробуйте снова:")
        return PRICE
    except Exception as e:
        await update.message.reply_text(f"❌ Ошибка: {str(e)}. Попробуйте снова:")
        return PRICE

async def receive_quantity(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Получает количество и добавляет продажу"""
    try:
        quantity = int(update.message.text)
        
        if quantity <= 0:
            await update.message.reply_text("❌ Количество должно быть больше нуля! Попробуйте снова:")
            return QUANTITY
        
        # Получаем цену из контекста
        price = context.user_data.get('price')
        
        if price is None:
            await update.message.reply_text("❌ Ошибка: цена не найдена. Начните заново командой /add")
            return ConversationHandler.END
        
        # Вызываем бизнес-логику
        result = add_sale(price, quantity)
        
        # Очищаем данные из контекста
        context.user_data.clear()
        
        # Формируем ответ
        message = (
            "✅ Продажа добавлена!\n\n"
            f"💰 Цена: {result['price']:.2f} руб.\n"
            f"📦 Количество: {result['quantity']} шт.\n"
            f"💵 Выручка: {result['revenue']:.2f} руб.\n"
            f"📈 Прибыль (30%): {result['profit']:.2f} руб.\n"
            f"🆔 ID записи: {result['id']}\n"
            f"📅 Дата: {result['date']}"
        )
        
        await update.message.reply_text(message)
        return ConversationHandler.END
        
    except ValueError:
        await update.message.reply_text("❌ Ошибка: введите корректное целое число (например: 5). Попробуйте снова:")
        return QUANTITY
    except Exception as e:
        await update.message.reply_text(f"❌ Ошибка при добавлении продажи: {str(e)}")
        return ConversationHandler.END

async def cancel_add(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Отменяет диалог добавления продажи"""
    context.user_data.clear()
    await update.message.reply_text("❌ Добавление продажи отменено.")
    return ConversationHandler.END

async def stats_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик команды /stats - показывает общую статистику"""
    try:
        totals = get_totals()
        
        if totals['total_count'] == 0:
            message = "📊 База данных пуста. Нет продаж."
        else:
            message = (
                "📊 Общая статистика продаж\n\n"
                f"📈 Всего продаж: {totals['total_count']}\n"
                f"💵 Общая выручка: {totals['total_revenue']:.2f} руб.\n"
                f"💰 Общая прибыль: {totals['total_profit']:.2f} руб."
            )
        
        await update.message.reply_text(message)
        
    except Exception as e:
        await update.message.reply_text(f"❌ Ошибка при получении статистики: {str(e)}")

async def last_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик команды /last - показывает последние продажи"""
    try:
        # Получаем количество (по умолчанию 5)
        n = 5
        if context.args:
            try:
                n = int(context.args[0])
                if n <= 0 or n > 20:
                    await update.message.reply_text("❌ Количество должно быть от 1 до 20!")
                    return
            except ValueError:
                await update.message.reply_text("❌ Введите корректное число!")
                return
        
        rows = get_last_sales(n)
        
        if not rows:
            await update.message.reply_text("📊 База данных пуста. Нет продаж.")
            return
        
        # Формируем сообщение
        message = f"📋 Последние {len(rows)} продаж:\n\n"
        
        for row in rows:
            message += (
                f"🆔 ID: {row[0]}\n"
                f"📅 {row[1]}\n"
                f"💰 Цена: {row[2]:.2f} руб. × {row[3]} шт.\n"
                f"💵 Выручка: {row[4]:.2f} руб.\n"
                f"📈 Прибыль: {row[5]:.2f} руб.\n"
                f"{'─' * 20}\n"
            )
        
        # Telegram ограничивает длину сообщения, поэтому разбиваем если нужно
        if len(message) > 4096:
            # Отправляем только первые 5, если сообщение слишком длинное
            rows = rows[:5]
            message = f"📋 Последние {len(rows)} продаж:\n\n"
            for row in rows:
                message += (
                    f"🆔 ID: {row[0]}\n"
                    f"📅 {row[1]}\n"
                    f"💰 Цена: {row[2]:.2f} руб. × {row[3]} шт.\n"
                    f"💵 Выручка: {row[4]:.2f} руб.\n"
                    f"📈 Прибыль: {row[5]:.2f} руб.\n"
                    f"{'─' * 20}\n"
                )
            message += "\n⚠️ Показаны только первые 5 записей."
        
        await update.message.reply_text(message)
        
    except Exception as e:
        await update.message.reply_text(f"❌ Ошибка при получении продаж: {str(e)}")

async def export_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Обработчик команды /export - экспорт в Excel"""
    try:
        result = export_to_excel()

        if result["success"]:
            path = result["filename"]
            caption = f"✅ {result['message']}\n📊 Записей: {result['count']}"
            await update.message.reply_document(
                document=InputFile(path),
                caption=caption,
            )
        else:
            await update.message.reply_text(f"❌ {result['message']}")

    except Exception as e:
        await update.message.reply_text(f"❌ Ошибка при экспорте: {str(e)}")

async def delete_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Начало диалога удаления продажи - проверяет аргументы или запрашивает ID"""
    # Если ID указан в команде (например: /delete 5)
    args = context.args
    if args:
        try:
            sale_id = int(args[0])
            if sale_id <= 0:
                await update.message.reply_text("❌ ID должен быть положительным числом! Попробуйте снова:")
                return DELETE_ID
            
            # Сразу удаляем, если ID указан
            result = delete_sale(sale_id)
            
            if result['success']:
                deleted = result['deleted_data']
                message = (
                    f"✅ {result['message']}\n\n"
                    f"🆔 ID: {deleted['id']}\n"
                    f"📅 Дата: {deleted['date']}\n"
                    f"💰 Цена: {deleted['price']:.2f} руб.\n"
                    f"📦 Количество: {deleted['quantity']} шт.\n"
                    f"💵 Выручка: {deleted['revenue']:.2f} руб.\n"
                    f"📈 Прибыль: {deleted['profit']:.2f} руб.\n\n"
                    "🗑️ Запись удалена из базы данных."
                )
            else:
                message = f"❌ {result['message']}"
            
            await update.message.reply_text(message)
            return ConversationHandler.END
            
        except ValueError:
            await update.message.reply_text("❌ Ошибка: ID должен быть числом. Введите ID записи:")
            return DELETE_ID
    
    # Если ID не указан - запрашиваем
    await update.message.reply_text("🆔 Введите ID записи, которую необходимо удалить:")
    return DELETE_ID

async def receive_delete_id(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Получает ID и удаляет запись"""
    try:
        # Получаем ID из сообщения
        try:
            sale_id = int(update.message.text)
        except ValueError:
            await update.message.reply_text("❌ Ошибка: введите корректное число (например: 5). Попробуйте снова:")
            return DELETE_ID
        
        if sale_id <= 0:
            await update.message.reply_text("❌ ID должен быть положительным числом! Попробуйте снова:")
            return DELETE_ID
        
        # Вызываем бизнес-логику
        result = delete_sale(sale_id)
        
        if result['success']:
            deleted = result['deleted_data']
            message = (
                f"✅ {result['message']}\n\n"
                f"🆔 ID: {deleted['id']}\n"
                f"📅 Дата: {deleted['date']}\n"
                f"💰 Цена: {deleted['price']:.2f} руб.\n"
                f"📦 Количество: {deleted['quantity']} шт.\n"
                f"💵 Выручка: {deleted['revenue']:.2f} руб.\n"
                f"📈 Прибыль: {deleted['profit']:.2f} руб.\n\n"
                "🗑️ Запись удалена из базы данных."
            )
        else:
            message = f"❌ {result['message']}"
        
        await update.message.reply_text(message)
        return ConversationHandler.END
        
    except Exception as e:
        await update.message.reply_text(f"❌ Ошибка при удалении записи: {str(e)}")
        return ConversationHandler.END

async def cancel_delete(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Отменяет диалог удаления продажи"""
    await update.message.reply_text("❌ Удаление записи отменено.")
    return ConversationHandler.END

async def post_init(app: Application):
    """Функция выполняется после инициализации бота"""
    # Инициализируем базу данных
    init_database()
    
    # Устанавливаем меню команд (появится при вводе "/")
    commands = [
        BotCommand("start", "Запустить бота"),
        BotCommand("help", "Показать справку"),
        BotCommand("add", "Добавить продажу (пошаговый диалог)"),
        BotCommand("delete", "Удалить запись по ID"),
        BotCommand("stats", "Показать общую статистику"),
        BotCommand("last", "Показать последние продажи"),
        BotCommand("export", "Выгрузить данные в Excel")
    ]
    await app.bot.set_my_commands(commands)

def main():
    """Главная функция - запускает бота"""
    try:
        app = Application.builder().token(_token()).post_init(post_init).build()
        
        # Регистрируем обработчики команд
        app.add_handler(CommandHandler("start", start_command))
        app.add_handler(CommandHandler("help", help_command))
        app.add_handler(CommandHandler("stats", stats_command))
        app.add_handler(CommandHandler("last", last_command))
        app.add_handler(CommandHandler("export", export_command))
        
        # Регистрируем ConversationHandler для команды /add
        add_conv_handler = ConversationHandler(
            entry_points=[CommandHandler("add", add_command)],
            states={
                PRICE: [MessageHandler(filters.TEXT & ~filters.COMMAND, receive_price)],
                QUANTITY: [MessageHandler(filters.TEXT & ~filters.COMMAND, receive_quantity)],
            },
            fallbacks=[CommandHandler("cancel", cancel_add)],
        )
        app.add_handler(add_conv_handler)
        
        # Регистрируем ConversationHandler для команды /delete
        delete_conv_handler = ConversationHandler(
            entry_points=[CommandHandler("delete", delete_command)],
            states={
                DELETE_ID: [MessageHandler(filters.TEXT & ~filters.COMMAND, receive_delete_id)],
            },
            fallbacks=[CommandHandler("cancel", cancel_delete)],
        )
        app.add_handler(delete_conv_handler)
        
        # Запускаем бота
        print("Бот запущен и ждёт сообщений...")
        app.run_polling()
    except Exception as e:
        print(f"Ошибка при запуске бота: {e}")
        print("\nПроверьте:")
        print("1. Правильность токена (должен быть от @BotFather)")
        print("2. Подключение к интернету")
        print("3. Что токен не содержит лишних пробелов или кавычек")

if __name__ == "__main__":
    main()

