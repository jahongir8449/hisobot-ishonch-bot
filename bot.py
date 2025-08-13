import os
import json
import logging
from datetime import datetime
from telegram import Update, ReplyKeyboardMarkup
from telegram.ext import Application, CommandHandler, MessageHandler, ConversationHandler, ContextTypes, filters
import gspread
from oauth2client.service_account import ServiceAccountCredentials

# Token va Google Sheets URL
TOKEN = "7552569545:AAEfiIrJe0kOSc3F3xsRWc_JErsZC6aIZa4"
SPREADSHEET_URL = "https://docs.google.com/spreadsheets/d/1148E1v22LizLgS8AwlphZMO4N5bV8803cb8DtKLHVHM/edit?usp=drivesdk"

# Google service account JSON environment orqali yuklanadi
service_json = json.loads(os.environ["SERVICE_JSON"])

# Google Sheets ulanish
scope = ["https://spreadsheets.google.com/feeds", "https://www.googleapis.com/auth/drive"]
creds = ServiceAccountCredentials.from_json_keyfile_dict(service_json, scope)
client = gspread.authorize(creds)
sheet = client.open_by_url(SPREADSHEET_URL).sheet1

# Logging sozlamasi
logging.basicConfig(level=logging.INFO)

# States
MAIN_MENU, SELECT_SUPPLIER_ACTION, SELECT_ACTION, SELECT_CATEGORY, INPUT_FAKTURA, INPUT_SUMMA, INPUT_SUMMA_ONLY, INPUT_SUMMA_COMMENT, ADD_SUPPLIER, REPORT_SELECT_SUPPLIER = range(10)

suppliers = []
temp_data = {}

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    buttons = [["Kassa harakatlari"], ["Taminotchi qo‘shish"], ["Hisobot"]]
    await update.message.reply_text("Bo‘limni tanlang:", reply_markup=ReplyKeyboardMarkup(buttons, resize_keyboard=True))
    return MAIN_MENU

async def main_menu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text
    if text == "Kassa harakatlari":
        if not suppliers:
            await update.message.reply_text("Avval taminotchi qo‘shing!")
            return MAIN_MENU
        buttons = [[s] for s in suppliers]
        await update.message.reply_text("Taminotchini tanlang:", reply_markup=ReplyKeyboardMarkup(buttons, resize_keyboard=True))
        return SELECT_SUPPLIER_ACTION
    elif text == "Taminotchi qo‘shish":
        await update.message.reply_text("Yangi taminotchi nomini kiriting:")
        return ADD_SUPPLIER
    elif text == "Hisobot":
        if not suppliers:
            await update.message.reply_text("Avval taminotchi qo‘shing!")
            return MAIN_MENU
        buttons = [[s] for s in suppliers]
        await update.message.reply_text("Taminotchini tanlang:", reply_markup=ReplyKeyboardMarkup(buttons, resize_keyboard=True))
        return REPORT_SELECT_SUPPLIER

async def select_supplier_action(update: Update, context: ContextTypes.DEFAULT_TYPE):
    supplier = update.message.text
    temp_data[update.effective_chat.id] = {"supplier": supplier}
    buttons = [["Taminotchidan kirim"], ["Kassadan olindi"], ["Qarz berildi"]]
    await update.message.reply_text("Amalni tanlang:", reply_markup=ReplyKeyboardMarkup(buttons, resize_keyboard=True))
    return SELECT_ACTION

async def select_action(update: Update, context: ContextTypes.DEFAULT_TYPE):
    action = update.message.text
    chat_id = update.effective_chat.id
    temp_data[chat_id]["action"] = action

    if action == "Taminotchidan kirim":
        buttons = [["Maxsus"], ["Kollaboratsiya"]]
        await update.message.reply_text("Toifani tanlang:", reply_markup=ReplyKeyboardMarkup(buttons, resize_keyboard=True))
        return SELECT_CATEGORY
    elif action == "Kassadan olindi":
        await update.message.reply_text("Summani kiriting:")
        return INPUT_SUMMA_ONLY
    elif action == "Qarz berildi":
        await update.message.reply_text("Summani kiriting:")
        return INPUT_SUMMA_COMMENT

async def select_category(update: Update, context: ContextTypes.DEFAULT_TYPE):
    category = update.message.text
    chat_id = update.effective_chat.id
    temp_data[chat_id]["category"] = category
    await update.message.reply_text("Faktura raqamini kiriting:")
    return INPUT_FAKTURA

async def input_faktura(update: Update, context: ContextTypes.DEFAULT_TYPE):
    faktura = update.message.text
    chat_id = update.effective_chat.id
    temp_data[chat_id]["faktura"] = faktura
    await update.message.reply_text("Summani kiriting:")
    return INPUT_SUMMA

async def input_summa(update: Update, context: ContextTypes.DEFAULT_TYPE):
    summa = update.message.text
    chat_id = update.effective_chat.id
    data = temp_data[chat_id]
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    sheet.append_row([now, data["supplier"], data["category"], data["faktura"], summa, "", "", ""])
    await update.message.reply_text("✅ Ma'lumot saqlandi")
    return MAIN_MENU

async def input_summa_only(update: Update, context: ContextTypes.DEFAULT_TYPE):
    summa = update.message.text
    chat_id = update.effective_chat.id
    data = temp_data[chat_id]
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    sheet.append_row([now, data["supplier"], "", "", "", summa, "", ""])
    await update.message.reply_text("✅ Ma'lumot saqlandi")
    return MAIN_MENU

async def input_summa_comment(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat_id = update.effective_chat.id
    if "summa_temp" not in temp_data[chat_id]:
        temp_data[chat_id]["summa_temp"] = update.message.text
        await update.message.reply_text("Izoh kiriting:")
        return INPUT_SUMMA_COMMENT
    else:
        izoh = update.message.text
        summa = temp_data[chat_id]["summa_temp"]
        data = temp_data[chat_id]
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        sheet.append_row([now, data["supplier"], "", "", "", "", summa, izoh])
        await update.message.reply_text("✅ Ma'lumot saqlandi")
        return MAIN_MENU

async def add_supplier(update: Update, context: ContextTypes.DEFAULT_TYPE):
    name = update.message.text
    suppliers.append(name)
    await update.message.reply_text(f"✅ Taminotchi '{name}' qo‘shildi")
    return MAIN_MENU

async def report_select_supplier(update: Update, context: ContextTypes.DEFAULT_TYPE):
    supplier = update.message.text
    data = sheet.get_all_records()
    jami_kirim = sum([float(r["Taminotchidan kirim summa"]) for r in data if r["Taminotchi"] == supplier and r["Taminotchidan kirim summa"]])
    jami_kassa = sum([float(r["Kassadan olingan summa"]) for r in data if r["Taminotchi"] == supplier and r["Kassadan olingan summa"]])
    jami_qarz = sum([float(r["Qarz berildi (taminotchiga to‘langan) summa"]) for r in data if r["Taminotchi"] == supplier and r["Qarz berildi (taminotchiga to‘langan) summa"]])
    farq = jami_kirim - jami_kassa

    await update.message.reply_text(
        f"📊 Hisobot: {supplier}\n"
        f"Jami kirim: {jami_kirim}\n"
        f"Jami kassadan olingan: {jami_kassa}\n"
        f"Farq: {farq}\n"
        f"Jami qarz: {jami_qarz}"
    )
    return MAIN_MENU

def main():
    app = Application.builder().token(TOKEN).build()
    conv_handler = ConversationHandler(
        entry_points=[CommandHandler("start", start)],
        states={
            MAIN_MENU: [MessageHandler(filters.TEXT & ~filters.COMMAND, main_menu)],
            SELECT_SUPPLIER_ACTION: [MessageHandler(filters.TEXT & ~filters.COMMAND, select_supplier_action)],
            SELECT_ACTION: [MessageHandler(filters.TEXT & ~filters.COMMAND, select_action)],
            SELECT_CATEGORY: [MessageHandler(filters.TEXT & ~filters.COMMAND, select_category)],
            INPUT_FAKTURA: [MessageHandler(filters.TEXT & ~filters.COMMAND, input_faktura)],
            INPUT_SUMMA: [MessageHandler(filters.TEXT & ~filters.COMMAND, input_summa)],
            INPUT_SUMMA_ONLY: [MessageHandler(filters.TEXT & ~filters.COMMAND, input_summa_only)],
            INPUT_SUMMA_COMMENT: [MessageHandler(filters.TEXT & ~filters.COMMAND, input_summa_comment)],
            ADD_SUPPLIER: [MessageHandler(filters.TEXT & ~filters.COMMAND, add_supplier)],
            REPORT_SELECT_SUPPLIER: [MessageHandler(filters.TEXT & ~filters.COMMAND, report_select_supplier)],
        },
        fallbacks=[]
    )
    app.add_handler(conv_handler)
    app.run_polling()

if __name__ == "__main__":
    main()
