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

LANGUAGE_BUTTONS = {
    "language_uk": "🇺🇦 Українська",
    "language_en": "🇬🇧 Англійська",
    "language_cs": "🇨🇿 Чеська",
    "language_pl": "🇵🇱 Польська",
    "language_de": "🇩🇪 Німецька",
    "language_fr": "🇫🇷 Французька",
    "language_es": "🇪🇸 Іспанська",
    "language_it": "🇮🇹 Італійська",
    "language_pt": "🇵🇹 Португальська",
    "language_nl": "🇳🇱 Нідерландська",
    "language_sk": "🇸🇰 Словацька",
    "language_ru": "🇷🇺 Російська",
    "language_tr": "🇹🇷 Турецька",
    "language_ja": "🇯🇵 Японська",
    "language_zh": "🇨🇳 Китайська"
}


TALK_BUTTONS = {
    "talk_cobain": "Курт Кобейн",
    "talk_hawking": "Стівен Гокінг",
    "talk_nietzsche": "Фрідріх Ніцше",
    "talk_queen": "Королева Єлизавета II",
    "talk_tolkien": "Дж.Р.Р. Толкін"
}

QUIZ_BUTTONS = {
    "quiz_prog": "💻 Програмування (Python)",
    "quiz_math": "📐 Математичні теорії",
    "quiz_biology": "🧬 Біологія"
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
        "random_end": "🏁 Закінчити",
        "random_more": "➡️ Хочу ще факт"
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
    if chat_status.get(update.effective_user.id) in ("GPT", "TALK_PERSON", "QUIZ_ANSWER"):
        response = await gpt_services[update.effective_user.id].add_message(update.message.text)
        if chat_status[update.effective_user.id] == "GPT":
            await send_text(update, context, response)
        if chat_status[update.effective_user.id] == "TALK_PERSON":
            await send_text_buttons(update, context, response, {
                "person_end": "🏁 Закінчити"
            })
        if chat_status[update.effective_user.id] == "QUIZ_ANSWER":
            chat_status[update.effective_user.id] = "QUIZ_FINISH"
            await send_text_buttons(update, context, response, {
                "topic_more": "➡️ Наступне питання",
                "topic_change": "🔄 Змінити тему",
                "topic_end": "🏁 Закінчити квіз"
            })


#talk mode

async def talk(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_status[update.effective_user.id] = "TALK"
    await send_image(update, context, 'talk')
    text = load_message('talk')

    await send_text_buttons(update, context, text, TALK_BUTTONS, columns = 2)
    gpt_services[update.effective_user.id] = ChatGptService(credentials.GPT_API_KEY)

async def talk_buttons_query_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    state = chat_status[update.effective_user.id]
    if not update.callback_query:
        return
    if state != "TALK":
        return

    await update.callback_query.answer()

    await send_image(update, context, str(update.callback_query.data))
    prompt = load_prompt(str(update.callback_query.data))
    answer = await gpt_services[update.effective_user.id].send_question(prompt, "Текст: Доброго дня")
    await send_text_buttons(update, context, answer, {
         "person_end": "🏁 Закінчити"
    })

    chat_status[update.effective_user.id] = "TALK_PERSON"

async def person_buttons_query_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    state = chat_status[update.effective_user.id]
    if not update.callback_query:
        return
    if state != "TALK_PERSON":
        return

    if update.callback_query.data == "person_end":
        await start(update, context)

#quiz mode

async def quiz(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_status[update.effective_user.id] = "QUIZ"
    await send_image(update, context, 'quiz')
    text = load_message('quiz')

    await send_text_buttons(update, context, text, QUIZ_BUTTONS)
    gpt_services[update.effective_user.id] = ChatGptService(credentials.GPT_API_KEY)
    chat_status[update.effective_user.id] = "QUIZ_START"

async def quiz_buttons_query_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    state = chat_status[update.effective_user.id]
    if not update.callback_query:
        return
    if state != "QUIZ_START":
        return

    prompt = load_prompt("quiz")
    answer = await gpt_services[update.effective_user.id].send_question(prompt, f"Тема: {update.callback_query.data}")
    await send_text(update, context, answer)

    chat_status[update.effective_user.id] = "QUIZ_ANSWER"

async def topic_buttons_query_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    state = chat_status[update.effective_user.id]
    if not update.callback_query:
        return
    if state != "QUIZ_FINISH":
        return

    if update.callback_query.data == "topic_more":
        chat_status[update.effective_user.id] = "QUIZ_START"
        await quiz_buttons_query_handler(update, context)
    if update.callback_query.data == "topic_change":
        await quiz(update, context)
    if update.callback_query.data == "topic_end":
        await start(update, context)

#translate mode

async def translate(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_status[update.effective_user.id] = "TRANSLATE"
    await send_image(update, context, 'translate')
    text = load_message('translate_buttons')

    await send_text_buttons(update, context, text, LANGUAGE_BUTTONS, columns = 2)
    gpt_services[update.effective_user.id] = ChatGptService(credentials.GPT_API_KEY)

async def language_buttons_query_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    state = chat_status[update.effective_user.id]
    if not update.callback_query:
        return
    if state != "TRANSLATE":
        return

    await update.callback_query.answer()

    translate_languages[update.effective_user.id] = LANGUAGE_BUTTONS.get(update.callback_query.data)

    text = load_message('translate')
    await send_text(update, context, text)

    chat_status[update.effective_user.id] = "TRANSLATE_TEXT"

async def translate_text_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if chat_status.get(update.effective_user.id) != "TRANSLATE_TEXT":
        return
    user_text = update.message.text
    language = translate_languages[update.effective_user.id]

    prompt = load_prompt('translate')
    answer = await gpt_services[update.effective_user.id].send_question(prompt, f"Мова: {language}, Текст: {user_text}")
    await send_text_buttons(update, context, answer, {
        "translate_end": "🏁 Закінчити",
        "translate_more": "🔄 Змінити мову"
    })

    chat_status[update.effective_user.id] = "TRANSLATE"

async def translate_buttons_query_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    state = chat_status[update.effective_user.id]
    if not update.callback_query:
        return
    if state != "TRANSLATE":
        return

    if update.callback_query.data == "translate_end":
        await start(update, context)
    elif update.callback_query.data == "translate_more":
        await translate(update, context)

#image mode

async def image(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_status[update.effective_user.id] = "IMAGE"
    gpt_services[update.effective_user.id] = ChatGptService(credentials.GPT_API_KEY)
    text = load_message('image')
    await send_text(update, context, text)
    gpt_services[update.effective_user.id] = ChatGptService(credentials.GPT_API_KEY)

async def image_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if chat_status.get(update.effective_user.id) != "IMAGE":
        return

    photo = update.message.photo[-1]
    telegram_file = await context.bot.get_file(photo.file_id)
    image_bytes = bytes(await telegram_file.download_as_bytearray())

    prompt = load_prompt('image')
    answer = await gpt_services[update.effective_user.id].analyze_image(image_bytes, prompt)
    await send_text(update, context, answer)

chat_gpt = ChatGptService(credentials.GPT_API_KEY)
app = ApplicationBuilder().token(credentials.TELEGRAM_TOKEN).build()

# Зареєструвати обробник команди можна так:
# app.add_handler(CommandHandler('command', handler_func))
app.add_handler(CommandHandler('start', start))
app.add_handler(CommandHandler('random', random))
app.add_handler(CommandHandler('gpt', gpt))
app.add_handler(CommandHandler('talk', talk))
app.add_handler(CommandHandler('quiz', quiz))
app.add_handler(CommandHandler('translate', translate))
app.add_handler(CommandHandler('image', image))

app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, plain_text_handler))
app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, translate_text_handler), group=1)
app.add_handler(MessageHandler(filters.PHOTO, image_handler))

# Зареєструвати обробник колбеку можна так:
app.add_handler(CallbackQueryHandler(random_buttons_query_handler, pattern='^random_.*'))
app.add_handler(CallbackQueryHandler(talk_buttons_query_handler, pattern='^talk_.*'))
app.add_handler(CallbackQueryHandler(person_buttons_query_handler, pattern='^person_.*'))
app.add_handler(CallbackQueryHandler(quiz_buttons_query_handler, pattern='^quiz_.*'))
app.add_handler(CallbackQueryHandler(topic_buttons_query_handler, pattern='^topic_.*'))
app.add_handler(CallbackQueryHandler(language_buttons_query_handler, pattern='^language_.*'))
app.add_handler(CallbackQueryHandler(translate_buttons_query_handler, pattern='^translate_.*'))
# app.add_handler(CallbackQueryHandler(default_callback_handler))
app.run_polling()
