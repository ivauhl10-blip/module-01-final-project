from unittest.mock import DEFAULT

from telegram import Update
from telegram.ext import ApplicationBuilder, CallbackQueryHandler, ContextTypes, CommandHandler, MessageHandler
from telegram.ext import filters
from gpt import ChatGptService
from util import (load_message, send_text, send_image, show_main_menu,
                  default_callback_handler, load_prompt, send_text_buttons, Dialog)
import credentials

chat_status = {}
gpt_services = {}
translate_languages = {}
translate_services = {}

LANGUAGE_BUTTONS = {
    "translate_uk": "🇺🇦 Українська",
    "translate_en": "🇬🇧 Англійська",
    "translate_cs": "🇨🇿 Чеська",
    "translate_pl": "🇵🇱 Польська",
    "translate_de": "🇩🇪 Німецька",
    "translate_fr": "🇫🇷 Французька",
    "translate_es": "🇪🇸 Іспанська",
    "translate_it": "🇮🇹 Італійська",
    "translate_pt": "🇵🇹 Португальська",
    "translate_nl": "🇳🇱 Нідерландська",
    "translate_sk": "🇸🇰 Словацька",
    "translate_ru": "🇷🇺 Російська",
    "translate_tr": "🇹🇷 Турецька",
    "translate_ja": "🇯🇵 Японська",
    "translate_zh": "🇨🇳 Китайська"
}


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_status[update.effective_user.id] = "DEFAULT"
    text = load_message('main')
    await send_image(update, context, 'main')
    await send_text(update, context, text)
    await show_main_menu(update, context, {
        'start': 'Головне меню',
        'random': 'Дізнатися випадковий цікавий факт 🧠',
        'gpt': 'Задати питання чату GPT 🤖',
        'talk': 'Поговорити з відомою особистістю 👤',
        'quiz': 'Взяти участь у квізі ❓',
        'translate': 'Перекласти необхідний текст 🌍',
        'image': 'Аналізувати зображення 🖼'
        # Додати команду в меню можна так:
        # 'command': 'button text'

    })

async def random(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_status[update.effective_user.id] = "RANDOM"
    await send_image(update, context, 'random')
    text = load_message('random')
    await send_text(update, context, text)

    prompt = load_prompt('random')
    answer = await chat_gpt.send_question(prompt, "Дай факт")
    await send_text_buttons(update, context, answer,{
        "random_end": "Закінчити",
        "random_more": "Хочу ще факт"
    })

async def random_buttons_query_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    state = chat_status[update.effective_user.id]
    if not update.callback_query:
        return
    if state != "RANDOM":
        return

    if update.callback_query.data == "random_end":
        await start(update, context)
    elif update.callback_query.data == "random_more":
        await random(update, context)

#gpt mode

async def gpt(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_status[update.effective_user.id] = "GPT"
    await send_image(update, context, 'gpt')
    text = load_message('gpt')
    await send_text(update, context, text)
    gpt_services[update.effective_user.id] = ChatGptService(credentials.GPT_API_KEY)

async def plain_text_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if chat_status[update.effective_user.id] == "GPT":
        response = await gpt_services[update.effective_user.id].add_message(update.message.text)
        await send_text(update, context, response)

#translate mode

async def translate(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_status[update.effective_user.id] = "TRANSLATE"
    await send_image(update, context, 'translate')
    text = load_message('translate_buttons')

    await send_text_buttons(update, context, text, LANGUAGE_BUTTONS)
    gpt_services[update.effective_user.id] = ChatGptService(credentials.GPT_API_KEY)

async def translate_buttons_query_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    state = chat_status[update.effective_user.id]
    if not update.callback_query:
        return
    if state != "TRANSLATE":
        return

    await update.callback_query.answer()

    translate_languages[update.effective_user.id] = LANGUAGE_BUTTONS.get(update.callback_query.data)

    text = load_message('translate')
    await send_text(update, context, text)

    # Очікуємо введення тексту
    chat_status[update.effective_user.id] = "TRANSLATE_TEXT"

async def translate_text_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if chat_status.get(update.effective_user.id) != "TRANSLATE_TEXT":
        return
    user_text = update.message.text
    language = translate_languages[update.effective_user.id]

    prompt = load_prompt('translate')
    answer = await gpt_services[update.effective_user.id].send_question(prompt, f"Мова: {language}, Текст: {user_text}")
    await send_text(update, context, answer)

    chat_status[update.effective_user.id] = "TRANSLATE"

#image mode

async def image(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_status[update.effective_user.id] = "IMAGE"
    gpt_services[update.effective_user.id] = ChatGptService(credentials.GPT_API_KEY)
    text = load_message('image')
    await send_text(update, context, text)

async def image_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id

    if chat_status.get(user_id) != "IMAGE":
        return

    photo = update.message.photo[-1]
    telegram_file = await context.bot.get_file(photo.file_id)
    image_bytes = bytes(await telegram_file.download_as_bytearray())

    prompt = load_prompt('image')
    answer = await gpt_services[user_id].analyze_image(image_bytes, prompt)
    await send_text(update, context, answer)

chat_gpt = ChatGptService(credentials.GPT_API_KEY)
app = ApplicationBuilder().token(credentials.TELEGRAM_TOKEN).build()

# Зареєструвати обробник команди можна так:
# app.add_handler(CommandHandler('command', handler_func))
app.add_handler(CommandHandler('start', start))
app.add_handler(CommandHandler('random', random))
app.add_handler(CommandHandler('gpt', gpt))
app.add_handler(CommandHandler('translate', translate))
app.add_handler(CommandHandler('image', image))

app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, plain_text_handler))
app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, translate_text_handler), group=1)
app.add_handler(MessageHandler(filters.PHOTO, image_handler))

# Зареєструвати обробник колбеку можна так:
app.add_handler(CallbackQueryHandler(random_buttons_query_handler, pattern='^random_.*'))
app.add_handler(CallbackQueryHandler(translate_buttons_query_handler, pattern='^translate_.*'))
# app.add_handler(CallbackQueryHandler(default_callback_handler))
app.run_polling()
