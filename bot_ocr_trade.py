import io
import re
import logging
from PIL import Image
import pytesseract
import cv2
import numpy as np
from telegram import Update
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, filters, ContextTypes

# ===== إعدادات البوت =====
TELEGRAM_TOKEN = "8233186307:AAFv8sjzNz8ITnE4kaXbJjS1nUApGNl5e64"

# حدود البيع والشراء (تقدر تعدلها)
BUY_THRESHOLD = 1.0930
SELL_THRESHOLD = 1.0970

logging.basicConfig(level=logging.INFO)
log = logging.getLogger(__name__)

# ===== دوال OCR =====
def preprocess_image_bytes(image_bytes: bytes) -> Image.Image:
    arr = np.frombuffer(image_bytes, np.uint8)
    img = cv2.imdecode(arr, cv2.IMREAD_COLOR)
    gray = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    gray = cv2.medianBlur(gray, 3)
    _, th = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    return Image.fromarray(th)

def extract_price(text: str):
    matches = re.findall(r"\d+\.\d{3,5}", text)
    if matches:
        try:
            return float(matches[0])
        except ValueError:
            return None
    return None

def get_trade_signal(price: float):
    if price < BUY_THRESHOLD:
        return f"💹 السعر {price} → شراء ✅"
    elif price > SELL_THRESHOLD:
        return f"📉 السعر {price} → بيع ✅"
    else:
        return f"⏳ السعر {price} → انتظار"

# ===== أوامر البوت =====
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "أرسل لي لقطة شاشة من تطبيق التداول.\n"
        "سأقرأ السعر وأقولك إذا مناسب للشراء أو البيع."
    )

async def image_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not update.message.photo:
        await update.message.reply_text("أرسل صورة تحتوي على السعر.")
        return
    file = await update.message.photo[-1].get_file()
    bio = io.BytesIO()
    await file.download_to_memory(out=bio)
    image_bytes = bio.getvalue()

    try:
        pil = preprocess_image_bytes(image_bytes)
        text = pytesseract.image_to_string(pil, lang='eng')
        price = extract_price(text)

        if price is None:
            await update.message.reply_text("⚠️ لم أستطع قراءة السعر من الصورة.")
        else:
            signal = get_trade_signal(price
