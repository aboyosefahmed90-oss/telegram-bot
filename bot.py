from telegram import Update, ReplyKeyboardMarkup
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    MessageHandler,
    ConversationHandler,
    ContextTypes,
    filters,
)

from telegram.request import HTTPXRequest

from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.enums import TA_RIGHT, TA_CENTER
from reportlab.lib import colors

import arabic_reshaper
from bidi.algorithm import get_display
from datetime import datetime
import os

pdfmetrics.registerFont(TTFont("Arabic", "arial.ttf"))

RANK, NAME, MONTH, OFFICER_RANK, OFFICER_NAME = range(5)

months = [
    ["كانون الثاني", "شباط", "آذار"],
    ["نيسان", "أيار", "حزيران"],
    ["تموز", "آب", "أيلول"],
    ["تشرين الأول", "تشرين الثاني", "كانون الأول"],
]

main_menu = [["إنشاء تأييد جديد"]]

def ar(text):
    reshaped = arabic_reshaper.reshape(text)
    return get_display(reshaped)

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    return await new_taeed(update, context)

async def new_taeed(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data.clear()
    keyboard = ReplyKeyboardMarkup(main_menu, resize_keyboard=True)
    await update.message.reply_text("أدخل الرتبة:", reply_markup=keyboard)
    return RANK

async def rank(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["rank"] = update.message.text.strip()
    await update.message.reply_text("أدخل الاسم:")
    return NAME

async def name(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["name"] = update.message.text.strip()
    keyboard = ReplyKeyboardMarkup(months, resize_keyboard=True)
    await update.message.reply_text("اختر الشهر:", reply_markup=keyboard)
    return MONTH

async def month(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["month"] = update.message.text.strip()

    # السنة تلقائيًا حسب السنة الحالية
    today = datetime.now()
    context.user_data["year"] = str(today.year)

    keyboard = ReplyKeyboardMarkup(main_menu, resize_keyboard=True)
    await update.message.reply_text("أدخل رتبة الضابط المكلف بحمايته:", reply_markup=keyboard)
    return OFFICER_RANK

async def officer_rank(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["officer_rank"] = update.message.text.strip()
    await update.message.reply_text("أدخل اسم الضابط المكلف بحمايته:")
    return OFFICER_NAME

async def officer_name(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["officer_name"] = update.message.text.strip()

    # التاريخ تلقائي
    today = datetime.now()
    context.user_data["date"] = f"{today.day}/{today.month}/{today.year}"

    return await generate(update, context)

async def generate(update: Update, context: ContextTypes.DEFAULT_TYPE):
    file_name = "taeed.pdf"

    doc = SimpleDocTemplate(
        file_name,
        pagesize=A4,
        rightMargin=50,
        leftMargin=50,
        topMargin=40,
        bottomMargin=40
    )

    style_center = ParagraphStyle(
        name="center",
        fontName="Arabic",
        fontSize=16,
        alignment=TA_CENTER,
        leading=24,
    )

    style_title = ParagraphStyle(
        name="title",
        fontName="Arabic",
        fontSize=15,
        alignment=TA_CENTER,
        leading=24,
    )

    style_right = ParagraphStyle(
        name="right",
        fontName="Arabic",
        fontSize=14,
        alignment=TA_RIGHT,
        leading=26,
    )

    style_sig_center = ParagraphStyle(
        name="sig_center",
        fontName="Arabic",
        fontSize=14,
        alignment=TA_CENTER,
        leading=22,
    )

    style_sig_date = ParagraphStyle(
        name="sig_date",
        fontName="Arabic",
        fontSize=12,
        alignment=TA_CENTER,
        leading=20,
    )

    story = []

    story.append(Paragraph(ar("بسم الله الرحمن الرحيم"), style_center))
    story.append(Spacer(1, 55))

    story.append(Paragraph(ar("إلى / شعبة حماية الشخصيات وزارة الداخلية"), style_title))
    story.append(Spacer(1, 10))
    story.append(Paragraph(ar("<u>الموضوع / تأييد استمرارية</u>"), style_title))
    story.append(Spacer(1, 55))

    story.append(Paragraph(ar("تحية طيبة"), style_right))
    story.append(Spacer(1, 22))

    # متن الكتاب مقسوم سطرين حتى لا يخترب الترتيب
    line1 = (
        f"نؤيد لكم بأن {context.user_data['rank']} / {context.user_data['name']} "
        f"مستمر بالخدمة ولم تطرأ عليه أي وقوعات"
    )

    line2 = (
        f"لشهر {context.user_data['month']} {context.user_data['year']}، "
        f"مع فائق الاحترام والتقدير."
    )

    story.append(Paragraph(ar(line1), style_right))
    story.append(Spacer(1, 10))
    story.append(Paragraph(ar(line2), style_right))

    story.append(Spacer(1, 230))

    sig_block = [
        [Paragraph(ar(context.user_data["officer_rank"]), style_sig_center)],
        [Paragraph(ar(context.user_data["officer_name"]), style_sig_center)],
        [Paragraph(ar(context.user_data["date"]), style_sig_date)],
    ]

    signature_table = Table(
        [[
            Table(sig_block, colWidths=[180]),
            ""
        ]],
        colWidths=[200, 280]
    )

    signature_table.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("ALIGN", (0, 0), (0, 0), "LEFT"),
        ("LEFTPADDING", (0, 0), (0, 0), 0),
        ("RIGHTPADDING", (0, 0), (0, 0), 0),
        ("TOPPADDING", (0, 0), (-1, -1), 0),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 0),
        ("BOX", (0, 0), (-1, -1), 0, colors.white),
        ("GRID", (0, 0), (-1, -1), 0, colors.white),
    ]))

    inner_sig = signature_table._cellvalues[0][0]
    inner_sig.setStyle(TableStyle([
        ("ALIGN", (0, 0), (-1, -1), "CENTER"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 0),
        ("RIGHTPADDING", (0, 0), (-1, -1), 0),
        ("TOPPADDING", (0, 0), (-1, -1), 2),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
        ("BOX", (0, 0), (-1, -1), 0, colors.white),
        ("GRID", (0, 0), (-1, -1), 0, colors.white),
    ]))

    story.append(signature_table)

    doc.build(story)

    with open(file_name, "rb") as f:
        await update.message.reply_document(document=f)

    try:
        os.remove(file_name)
    except:
        pass

    keyboard = ReplyKeyboardMarkup(main_menu, resize_keyboard=True)
    await update.message.reply_text("تم إنشاء التأييد بنجاح.", reply_markup=keyboard)

    context.user_data.clear()
    return ConversationHandler.END

async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data.clear()
    keyboard = ReplyKeyboardMarkup(main_menu, resize_keyboard=True)
    await update.message.reply_text("تم الإلغاء.", reply_markup=keyboard)
    return ConversationHandler.END

def main():
    TOKEN = "8676586718:AAHfrmssRnOCROM_czh5SIROsnNeTA6ouXw"

    request = HTTPXRequest(
        connect_timeout=30,
        read_timeout=30,
        write_timeout=30,
        pool_timeout=30
    )

    app = ApplicationBuilder().token(TOKEN).request(request).build()

    conv = ConversationHandler(
        entry_points=[
            CommandHandler("start", new_taeed),
            MessageHandler(filters.Regex("^إنشاء تأييد جديد$"), new_taeed),
        ],
        states={
            RANK: [
                CommandHandler("start", new_taeed),
                CommandHandler("cancel", cancel),
                MessageHandler(filters.TEXT & ~filters.COMMAND, rank),
            ],
            NAME: [
                CommandHandler("start", new_taeed),
                CommandHandler("cancel", cancel),
                MessageHandler(filters.TEXT & ~filters.COMMAND, name),
            ],
            MONTH: [
                CommandHandler("start", new_taeed),
                CommandHandler("cancel", cancel),
                MessageHandler(filters.TEXT & ~filters.COMMAND, month),
            ],
            OFFICER_RANK: [
                CommandHandler("start", new_taeed),
                CommandHandler("cancel", cancel),
                MessageHandler(filters.TEXT & ~filters.COMMAND, officer_rank),
            ],
            OFFICER_NAME: [
                CommandHandler("start", new_taeed),
                CommandHandler("cancel", cancel),
                MessageHandler(filters.TEXT & ~filters.COMMAND, officer_name),
            ],
        },
        fallbacks=[
            CommandHandler("start", new_taeed),
            CommandHandler("cancel", cancel),
        ],
        allow_reentry=True,
    )

    app.add_handler(conv)

    print("Bot is running...")
    app.run_polling()

if __name__ == "__main__":
    main()
