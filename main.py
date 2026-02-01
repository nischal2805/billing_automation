import asyncio
import hashlib
import json
import logging
import os
import shutil
import time
from datetime import datetime, timedelta
from typing import Dict, Any

from dotenv import load_dotenv
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    CallbackQueryHandler,
    ContextTypes,
    filters,
)

from modules.parser import parse_company, parse_items, validate_input
from modules.tally_client import create_invoice, export_pdf, delete_invoice
from modules.pdf_signer import sign_pdf
from modules.printer import print_pdf

CONFIG_PATH = os.path.join(os.path.dirname(__file__), "config.json")


def load_config() -> Dict[str, Any]:
    with open(CONFIG_PATH, "r", encoding="utf-8") as file_handle:
        return json.load(file_handle)


def ensure_directories(paths: Dict[str, str]) -> None:
    for key in ["base", "temp", "archive", "logs", "certs"]:
        path = paths.get(key)
        if path:
            os.makedirs(path, exist_ok=True)


def setup_logging(log_file: str) -> None:
    os.makedirs(os.path.dirname(log_file), exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
        handlers=[logging.FileHandler(log_file, encoding="utf-8"), logging.StreamHandler()],
    )


def sha256(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


config = load_config()
load_dotenv()
ensure_directories(config["paths"])
setup_logging(os.path.join(config["paths"]["logs"], "service.log"))

USER_STATE: Dict[int, Dict[str, Any]] = {}
ACTIVE_INVOICE_USER_ID: int | None = None


def get_state(user_id: int) -> Dict[str, Any]:
    if user_id not in USER_STATE:
        USER_STATE[user_id] = {
            "authenticated": False,
            "attempts": 0,
            "blocked_until": None,
            "step": None,
            "company": None,
            "pending": None,
        }
    return USER_STATE[user_id]


def is_allowed_user(user_id: int) -> bool:
    return user_id in config.get("allowed_user_ids", [])


def is_blocked(state: Dict[str, Any]) -> bool:
    blocked_until = state.get("blocked_until")
    if blocked_until and datetime.now() < blocked_until:
        return True
    return False


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user_id = update.effective_user.id
    if not is_allowed_user(user_id):
        await update.message.reply_text("Not authorized")
        return

    state = get_state(user_id)
    if is_blocked(state):
        remaining = state["blocked_until"] - datetime.now()
        minutes = int(remaining.total_seconds() / 60) + 1
        await update.message.reply_text(f"Blocked. Try again in {minutes} minutes.")
        return

    if state.get("authenticated"):
        state["step"] = "await_company"
        await update.message.reply_text("Enter company name")
    else:
        state["step"] = "await_password"
        await update.message.reply_text("Enter password")


async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user_id = update.effective_user.id
    if not is_allowed_user(user_id):
        return

    state = get_state(user_id)
    if is_blocked(state):
        await update.message.reply_text("Blocked. Try again later.")
        return

    text = (update.message.text or "").strip()

    if state.get("step") == "await_password":
        if sha256(text) == config.get("password_sha256"):
            state["authenticated"] = True
            state["attempts"] = 0
            state["step"] = "await_company"
            await update.message.reply_text("Enter company name")
        else:
            state["attempts"] += 1
            if state["attempts"] >= 3:
                state["blocked_until"] = datetime.now() + timedelta(hours=1)
                state["step"] = None
                await update.message.reply_text("Too many attempts. Blocked for 1 hour.")
            else:
                await update.message.reply_text("Incorrect password. Try again.")
        return

    if state.get("step") == "await_company":
        company = parse_company(text)
        if not company:
            await update.message.reply_text("Invalid company name")
            return
        state["company"] = company
        state["step"] = "await_items"
        await update.message.reply_text("Enter items (format: ItemName Qty Unit @ Rate)")
        return

    if state.get("step") == "await_items":
        try:
            items = parse_items(text)
        except ValueError:
            await update.message.reply_text("Invalid format, try again")
            return

        if not validate_input(state.get("company"), items, config.get("allowed_items")):
            await update.message.reply_text("Invalid format, try again")
            return

        await process_invoice(update, context, state, items)
        return

    await update.message.reply_text("Send /start to begin")


async def process_invoice(
    update: Update, context: ContextTypes.DEFAULT_TYPE, state: Dict[str, Any], items: Any
) -> None:
    global ACTIVE_INVOICE_USER_ID

    if ACTIVE_INVOICE_USER_ID and ACTIVE_INVOICE_USER_ID != update.effective_user.id:
        await update.message.reply_text("Another invoice is in progress. Try again later.")
        return

    ACTIVE_INVOICE_USER_ID = update.effective_user.id

    company = state.get("company")
    tally_url = config.get("tally_url")
    tally_company = config.get("tally_company", "*")
    temp_path = config["paths"]["temp"]
    cert_path = config["paths"]["cert_path"]
    cert_password = os.getenv("CERT_PASSWORD")

    try:
        invoice_number, grand_total = await asyncio.to_thread(
            create_invoice, company, items, datetime.now(), tally_url, tally_company
        )
    except Exception:
        logging.exception("Tally not running or invoice failed")
        ACTIVE_INVOICE_USER_ID = None
        await update.message.reply_text("Start Tally and retry")
        return

    raw_pdf = os.path.join(temp_path, f"{invoice_number}_raw.pdf")
    try:
        await asyncio.to_thread(export_pdf, invoice_number, raw_pdf, tally_url)
    except Exception:
        logging.exception("PDF export failed")
        ACTIVE_INVOICE_USER_ID = None
        await update.message.reply_text("PDF export failed. Check Tally.")
        return

    signed_pdf = os.path.join(temp_path, f"{invoice_number}_signed.pdf")
    signed_ok = True
    try:
        await asyncio.to_thread(sign_pdf, raw_pdf, signed_pdf, cert_path, cert_password)
    except Exception:
        signed_ok = False
        logging.exception("Certificate error, sending unsigned PDF")

    document_path = signed_pdf if signed_ok else raw_pdf
    caption = f"Invoice: {invoice_number}\nCompany: {company}\nTotal: ₹{grand_total}"

    keyboard = InlineKeyboardMarkup(
        [
            [
                InlineKeyboardButton("✅ Approve & Print", callback_data=f"approve:{invoice_number}"),
                InlineKeyboardButton("❌ Reject", callback_data=f"reject:{invoice_number}"),
            ]
        ]
    )

    with open(document_path, "rb") as doc:
        await context.bot.send_document(
            chat_id=update.effective_chat.id, document=doc, caption=caption, reply_markup=keyboard
        )

    state["pending"] = {
        "invoice_number": invoice_number,
        "company": company,
        "grand_total": grand_total,
        "raw_pdf": raw_pdf,
        "signed_pdf": signed_pdf if signed_ok else None,
    }
    state["step"] = "await_approval"


async def handle_callback(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    global ACTIVE_INVOICE_USER_ID

    query = update.callback_query
    await query.answer()

    user_id = query.from_user.id
    if not is_allowed_user(user_id):
        await query.edit_message_caption(caption="Not authorized")
        return

    state = get_state(user_id)
    pending = state.get("pending")
    if not pending:
        await query.edit_message_caption(caption="No pending invoice")
        return

    data = query.data or ""
    if ":" not in data:
        await query.edit_message_caption(caption="Invalid action")
        return

    action, invoice_number = data.split(":", 1)
    if invoice_number != pending.get("invoice_number"):
        await query.edit_message_caption(caption="Invoice mismatch")
        return

    if action == "approve":
        pdf_path = pending.get("signed_pdf") or pending.get("raw_pdf")
        success = await asyncio.to_thread(print_pdf, pdf_path, config.get("printer_name"))

        archive_base = config["paths"]["archive"]
        year = datetime.now().strftime("%Y")
        month = datetime.now().strftime("%m")
        archive_dir = os.path.join(archive_base, year, month)
        os.makedirs(archive_dir, exist_ok=True)
        archived_path = os.path.join(archive_dir, os.path.basename(pdf_path))

        try:
            shutil.move(pdf_path, archived_path)
        except Exception:
            logging.exception("Archive move failed")

        raw_pdf = pending.get("raw_pdf")
        if raw_pdf and os.path.exists(raw_pdf):
            os.remove(raw_pdf)

        message = "Approved and printed" if success else "Invoice saved, print manually"
        await query.edit_message_caption(caption=f"{message}\nArchived: {archived_path}")

    elif action == "reject":
        tally_company = config.get("tally_company", "*")
        await asyncio.to_thread(delete_invoice, invoice_number, config.get("tally_url"), tally_company)
        for pdf in [pending.get("raw_pdf"), pending.get("signed_pdf")]:
            if pdf and os.path.exists(pdf):
                os.remove(pdf)
        await query.edit_message_caption(caption="Invoice rejected")
    else:
        await query.edit_message_caption(caption="Invalid action")

    state["pending"] = None
    state["step"] = "await_company"
    ACTIVE_INVOICE_USER_ID = None


async def health_check(context: ContextTypes.DEFAULT_TYPE) -> None:
    logging.info("alive")


def build_app() -> Application:
    app = Application.builder().token(config.get("bot_token")).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    app.add_handler(CallbackQueryHandler(handle_callback))

    minutes = int(config.get("health_check_minutes", 5))
    app.job_queue.run_repeating(health_check, interval=minutes * 60, first=minutes * 60)
    return app


def main() -> None:
    app = build_app()

    while True:
        try:
            app.run_polling(drop_pending_updates=True)
        except Exception:
            logging.exception("Polling error, restarting")
            time.sleep(5)


if __name__ == "__main__":
    main()
