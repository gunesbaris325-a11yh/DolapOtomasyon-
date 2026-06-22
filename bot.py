#!/usr/bin/env python3
"""
Telegram Message Forwarder Userbot
Author: Senior Backend Engineer & Telegram API Expert

This script listens to a specified source Telegram chat, detects and manipulates
pricing information in messages/captions dynamically while preserving all media,
formatting, and structural content, and forwards the result to a target chat.
"""

import os
import re
import sys
import logging
import asyncio
import math
import time
import urllib.request
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer
from typing import Union
from dotenv import load_dotenv
from telethon import TelegramClient, events
from telethon.sessions import StringSession

# ==========================================
# 1. LOGGING SETUP
# ==========================================
logging.basicConfig(
    level=logging.INFO,
    format="[%(asctime)s] [%(levelname)s] [%(name)s]: %(message)s",
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler("bot.log", encoding="utf-8")
    ]
)
logger = logging.getLogger("Userbot")

# ==========================================
# 2. CONFIGURATION LOADER
# ==========================================
# Load environment variables from .env file
env_path = os.path.join(os.path.dirname(__file__), ".env")
if os.path.exists(env_path):
    load_dotenv(env_path)
    logger.info("Loaded configuration from .env file.")
else:
    logger.warning(".env file not found! Falling back to environment/defaults.")

API_ID = os.getenv("API_ID")
API_HASH = os.getenv("API_HASH")
SOURCE_CHAT_RAW = os.getenv("SOURCE_CHAT")
TARGET_CHAT_RAW = os.getenv("TARGET_CHAT")
MARGIN_TYPE = os.getenv("MARGIN_TYPE", "PERCENTAGE").upper()
MARGIN_VALUE_RAW = os.getenv("MARGIN_VALUE", "5.0")
REQUIRE_CURRENCY_RAW = os.getenv("REQUIRE_CURRENCY", "False")

# Parse and validate configurations
try:
    if not API_ID or not API_HASH:
        raise ValueError("API_ID and API_HASH must be specified in the environment or .env file.")
    API_ID = int(API_ID)
    API_HASH = str(API_HASH)
except ValueError as e:
    logger.critical(f"Configuration Error: {e}")
    sys.exit(1)


def parse_chat_identifier(chat_str: str) -> Union[int, str]:
    """
    Parses a chat identifier from string.
    If it's numeric (e.g. -10012345678 or 12345), returns an int.
    Otherwise, returns it as a string (username/invite link).
    """
    if not chat_str:
        return ""
    chat_str = chat_str.strip()
    # Check if it represents an integer
    if chat_str.startswith("-") and chat_str[1:].isdigit():
        return int(chat_str)
    if chat_str.isdigit():
        return int(chat_str)
    return chat_str


def parse_multiple_chats(chat_raw_str: str) -> list:
    """
    Parses a comma-separated list of chat identifiers.
    Returns a list of parsed integer IDs or string usernames.
    """
    if not chat_raw_str:
        return []
    parts = chat_raw_str.split(",")
    chats = []
    for part in parts:
        part = part.strip()
        if part:
            chats.append(parse_chat_identifier(part))
    return chats


SOURCE_CHATS = parse_multiple_chats(SOURCE_CHAT_RAW)
TARGET_CHAT = parse_chat_identifier(TARGET_CHAT_RAW)

try:
    MARGIN_VALUE = float(MARGIN_VALUE_RAW)
except ValueError:
    logger.error(f"Invalid MARGIN_VALUE '{MARGIN_VALUE_RAW}'. Defaulting to 5.0")
    MARGIN_VALUE = 5.0

REQUIRE_CURRENCY = REQUIRE_CURRENCY_RAW.lower() in ("true", "1", "yes", "on")

if MARGIN_TYPE not in ("FIXED", "PERCENTAGE"):
    logger.error(f"Invalid MARGIN_TYPE '{MARGIN_TYPE}'. Defaulting to PERCENTAGE")
    MARGIN_TYPE = "PERCENTAGE"

logger.info("----- CONFIGURATION SYNOPSIS -----")
logger.info(f"API_ID:          {API_ID}")
logger.info(f"SOURCE_CHATS:    {SOURCE_CHATS}")
logger.info(f"TARGET_CHAT:     {TARGET_CHAT}")
logger.info(f"MARGIN_TYPE:     {MARGIN_TYPE}")
logger.info(f"MARGIN_VALUE:    {MARGIN_VALUE}")
logger.info(f"REQ_CURRENCY:    {REQUIRE_CURRENCY}")
logger.info("----------------------------------")

# ==========================================
# 3. PRICE MANIPULATION ENGINE (CRITICAL)
# ==========================================


def parse_price(price_str: str) -> float:
    """
    Converts a Turkish formatted price string to float.
    Example: '1.200,50' -> 1200.5
             '800'      -> 800.0
    """
    # Remove thousands separator (dots)
    clean_str = price_str.replace(".", "")
    # Replace decimal separator (comma) with dot
    clean_str = clean_str.replace(",", ".")
    return float(clean_str)


def format_price(price_val: float, original_str: str) -> str:
    """
    Formats a numeric price back into Turkish representation,
    preserving thousands separator dots if they existed.
    Rounds to the nearest integer as requested.
    """
    # Use strict mathematical rounding (round half up) instead of Python's default banker's rounding
    rounded_val = math.floor(price_val + 0.5)

    # Determine if original string had thousands separators (dots)
    # Check if a dot exists and it isn't part of a decimal comma sequence
    has_dot = "." in original_str
    has_comma = "," in original_str

    if has_dot and not has_comma:
        # Standard thousands separator: e.g., '1.200'
        return f"{rounded_val:,}".replace(",", ".")
    elif has_dot and has_comma:
        # Complex separator: e.g., '1.200,50'
        # Since we round to nearest integer, we omit cents but preserve thousands separator
        return f"{rounded_val:,}".replace(",", ".")
    else:
        # Unseparated number: e.g., '800'
        return str(rounded_val)


def clean_unwanted_text(text: str) -> str:
    """
    Removes phone numbers, order-related phrases, and pointing emojis.
    """
    if not text:
        return text

    # Pattern to match phone numbers
    phone_pattern = re.compile(r'(?:\+?90\s*|0)?\s*[2-8]\d{2}\s*\d{3}\s*\d{2}\s*\d{2}')
    
    # Keywords indicating order or contact info
    keywords = [
        "sipariş oluştur", "siparis olustur", "sipariş için", "siparis icin",
        "bilgi ve sipariş", "iletişim", "iletisim", "whatsapp", "wp:", "wp :",
        "irtibat", "ulaşabilirsiniz"
    ]
    
    # Pattern to match lines that contain ONLY pointing emojis or dashes/spaces
    emoji_line_pattern = re.compile(r'^[\s👆👇👉👈🏻🏼🏽🏾🏿⬇️⬆️➡️⬅️\-\—\_]*$')
    
    lines = text.split('\n')
    cleaned_lines = []
    
    for line in lines:
        lower_line = line.replace('İ', 'i').replace('I', 'ı').lower()
        
        # Skip if contains phone number
        if phone_pattern.search(line):
            continue
            
        # Skip if contains contact/order keywords
        if any(kw in lower_line for kw in keywords):
            continue
            
        # Skip if line is just pointing emojis or dashes
        if line.strip() and emoji_line_pattern.match(line):
            continue
            
        cleaned_lines.append(line)
        
    # Rejoin lines
    result = '\n'.join(cleaned_lines)
    
    # Remove multiple consecutive blank lines
    result = re.sub(r'\n{3,}', '\n\n', result).strip()
    return result


def modify_text_prices(text: str) -> str:
    """
    Scans text using Regex to find price patterns, calculates the updated
    price based on fixed/percentage configurations, and returns the modified text
    preserving all spacing, emoji, markdown, and currency symbols.
    """
    if not text:
        return text

    # Pre-calculate protected spans for phone numbers, dates, and times
    # to avoid modifying their components if REQUIRE_CURRENCY is False.
    protected_spans = []

    # 1. Turkish & International Phone Number Patterns
    # Matches: +90532 123 4567, 0532 123 45 67, 0212 123 45 67, 5321234567, etc.
    phone_pattern = re.compile(
        r'(?:\+?90\s*|0)?\s*[2-8]\d{2}\s*\d{3}\s*\d{2}\s*\d{2}'
    )
    for m in phone_pattern.finditer(text):
        protected_spans.append((m.start(), m.end()))

    # 2. Date patterns (various separators: dot, slash, dash)
    # Matches: 28.05.2026, 28/05/2026, 2026-05-28, etc.
    date_pattern = re.compile(r'\b\d{1,4}[./-]\d{1,2}[./-]\d{1,4}\b')
    for m in date_pattern.finditer(text):
        protected_spans.append((m.start(), m.end()))

    # 3. Time patterns (HH:MM or HH:MM:SS)
    time_pattern = re.compile(r'\b\d{1,2}:\d{2}(?::\d{2})?\b')
    for m in time_pattern.finditer(text):
        protected_spans.append((m.start(), m.end()))

    # Currency suffix alternatives: TL, tl, ₺, TRY, try
    currency_pattern = r"(?:TL|tl|₺|TRY|try)"

    # Lookbehinds and lookaheads protect dates (separators ., /, -) and times (separator :) from false positive matches
    lookbehind = r"(?<!\d)(?<!\d\.)(?<!\d:)(?<!\d/)(?<!\d-)"
    lookahead = r"(?!\d)(?!\.\d)(?!:\d)(?!/\d)(?!-\d)"

    if REQUIRE_CURRENCY:
        pattern = re.compile(
            lookbehind +
            r"(?P<price>\d{1,3}(?:\.\d{3})*(?:,\d{1,2})?|\d+(?:,\d{1,2})?)"
            r"\s*"
            r"(?P<currency>" + currency_pattern + r")" +
            lookahead
        )
    else:
        pattern = re.compile(
            lookbehind +
            r"(?P<price>\d{1,3}(?:\.\d{3})*(?:,\d{1,2})?|\d+(?:,\d{1,2})?)"
            r"\s*"
            r"(?P<currency>" + currency_pattern + r")?" +
            lookahead
        )

    def replacer(match: re.Match) -> str:
        price_str = match.group("price")
        currency_str = match.group("currency") or ""
        full_match = match.group(0)

        # Retrieve absolute indices in the original string
        match_start = match.start()
        match_end = match.end()

        # Check if the matched number falls inside any protected date/time/phone span
        is_protected = any(start <= match_start < end for start, end in protected_spans)
        if is_protected:
            return full_match

        # Standalone number safety heuristics (when REQUIRE_CURRENCY = False)
        if not currency_str:
            # 1. Avoid modifying standard years (e.g., 2024, 2026, 1999)
            if len(price_str) == 4 and (price_str.startswith("19") or price_str.startswith("20")):
                return full_match

            # 2. Avoid modifying very small standalone numbers like list indices (1, 2, 3, etc.)
            try:
                numeric_val = parse_price(price_str)
                if numeric_val < 10:
                    return full_match
            except ValueError:
                return full_match

        try:
            old_price = parse_price(price_str)

            # Apply mathematical margin
            if MARGIN_TYPE == "FIXED":
                new_price = old_price + MARGIN_VALUE
            elif MARGIN_TYPE == "PERCENTAGE":
                new_price = old_price * (1 + MARGIN_VALUE / 100)
            else:
                new_price = old_price

            formatted_price = format_price(new_price, price_str)
            logger.debug(f"Manipulated: {price_str} -> {formatted_price} (Type: {MARGIN_TYPE})")

            # Replace ONLY the price string inside the match to preserve exact whitespaces/currencies
            start_idx = full_match.index(price_str)
            end_idx = start_idx + len(price_str)
            return full_match[:start_idx] + formatted_price + full_match[end_idx:]

        except Exception as err:
            logger.error(f"Failed to process price match '{full_match}': {err}")
            return full_match

    return pattern.sub(replacer, text)


# ==========================================
# 4. ENGINE SELF-TESTS (STARTUP ASSURANCE)
# ==========================================
def run_self_tests():
    """Runs a suite of assertions to guarantee regex and calculation engine safety."""
    logger.info("Running engine validation self-tests...")
    
    # Temp configuration overrides for assertions
    global MARGIN_TYPE, MARGIN_VALUE, REQUIRE_CURRENCY
    old_type, old_val, old_req = MARGIN_TYPE, MARGIN_VALUE, REQUIRE_CURRENCY
    
    # Test case 1: Percentage calculation with currency suffix
    MARGIN_TYPE = "PERCENTAGE"
    MARGIN_VALUE = 10.0  # +10%
    REQUIRE_CURRENCY = False
    assert modify_text_prices("Fiyat: 800 TL") == "Fiyat: 880 TL"
    assert modify_text_prices("800₺") == "880₺"
    assert modify_text_prices("1.200 TL") == "1.320 TL"
    
    # Test case 2: Fixed calculation
    MARGIN_TYPE = "FIXED"
    MARGIN_VALUE = 50.0  # +50 TL
    assert modify_text_prices("Fiyatımız 800TL") == "Fiyatımız 850TL"
    assert modify_text_prices("1.200,50 TL") == "1.251 TL"  # 1200.5 + 50 = 1250.5 -> rounded to 1251
    
    # Test case 3: Guardrail tests (Dates, phone numbers, years must remain intact)
    MARGIN_TYPE = "PERCENTAGE"
    MARGIN_VALUE = 5.0
    # Dates should NOT be touched
    assert modify_text_prices("Tarih: 28.05.2026") == "Tarih: 28.05.2026"
    # Time should NOT be touched
    assert modify_text_prices("Saat 13:47") == "Saat 13:47"
    # Phone numbers should NOT be touched
    assert modify_text_prices("Telefon: 0532 123 45 67") == "Telefon: 0532 123 45 67"
    # Year numbers should NOT be touched
    assert modify_text_prices("Yıl: 2026") == "Yıl: 2026"
    # Small counts should NOT be touched
    assert modify_text_prices("Seçenek 1, Seçenek 2") == "Seçenek 1, Seçenek 2"
    
    # Test case 4: Markdown formatting preservation
    assert modify_text_prices("**800 TL** indirimli!") == "**840 TL** indirimli!"
    
    # Restore actual config
    MARGIN_TYPE, MARGIN_VALUE, REQUIRE_CURRENCY = old_type, old_val, old_req
    logger.info("All engine self-tests passed successfully! [100% Core Reliability]")


# ==========================================
# 5. TELETHON CLIENT & EVENT HANDLER
# ==========================================
# Check if TELEGRAM_SESSION_STRING is provided in env (for Render / Serverless deploy)
# Otherwise, fall back to traditional file-based session
TELEGRAM_SESSION_STRING = os.getenv("TELEGRAM_SESSION_STRING")

if TELEGRAM_SESSION_STRING:
    logger.info("Initializing Telethon client using TELEGRAM_SESSION_STRING [Render / Cloud Mode]")
    client = TelegramClient(StringSession(TELEGRAM_SESSION_STRING), API_ID, API_HASH)
else:
    logger.info("Initializing Telethon client using standard 'forwarder_session' file [Local Mode]")
    client = TelegramClient("forwarder_session", API_ID, API_HASH)


@client.on(events.NewMessage(chats=SOURCE_CHATS))
async def handle_new_message(event: events.NewMessage.Event):
    """
    Listens to new messages in the source chat.
    Manipulates the text/caption using the engine and forwards it with media intact.
    """
    logger.info(f"Received new message [ID: {event.message.id}] from source chat.")

    try:
        # Extract the message text/caption with Markdown formatting intact.
        # This keeps bold, italics, hyperlinks, and emojis perfectly formatted.
        original_text = event.message.text
        
        # Clean unwanted info like phone numbers and order instructions
        cleaned_text = clean_unwanted_text(original_text)
        
        # Manipulate pricing inside text
        updated_text = modify_text_prices(cleaned_text)
        
        if original_text != updated_text or original_text != cleaned_text:
            logger.info(f"Price modified in message [ID: {event.message.id}]")
            logger.debug(f"Original Text: {repr(original_text)}")
            logger.debug(f"Updated Text:  {repr(updated_text)}")
        else:
            logger.info("No pricing patterns detected or modified in message.")

        # Check if the message contains any media (Photo, Video, Document, etc.)
        media = event.message.media

        if media:
            logger.info(f"Message [ID: {event.message.id}] contains media. Bundling and forwarding...")
            # Telethon sends media and caption bundled as a single message if file is specified.
            await client.send_message(
                entity=TARGET_CHAT,
                message=updated_text,
                file=media
            )
        else:
            logger.info(f"Message [ID: {event.message.id}] is text-only. Forwarding...")
            await client.send_message(
                entity=TARGET_CHAT,
                message=updated_text
            )
            
        logger.info(f"Successfully processed and forwarded message [ID: {event.message.id}].")

    except Exception as err:
        # Catch exceptions locally to ensure the userbot does not crash and keeps running
        logger.error(f"Error handling message [ID: {event.message.id}]: {err}", exc_info=True)


# ==========================================
# HTTP SERVER FOR KEEP-ALIVE (RENDER ACTIVE)
# ==========================================
class SimpleHTTPRequestHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        # Simple health check endpoint to keep Render Free tier awake
        self.send_response(200)
        self.send_header("Content-Type", "text/plain; charset=utf-8")
        self.end_headers()
        self.wfile.write("Telegram Message Forwarder is active and healthy! 🚀".encode("utf-8"))
        
    def log_message(self, format, *args):
        # Suppress normal HTTP access logs to keep terminal clean
        return

def run_http_server(port: int):
    logger.info(f"Starting keep-alive web server on port {port}...")
    server = HTTPServer(("0.0.0.0", port), SimpleHTTPRequestHandler)
    server.serve_forever()


def self_ping_loop():
    """Pings its own Render URL every 10 minutes to prevent the free tier from sleeping."""
    render_url = os.getenv("RENDER_EXTERNAL_URL")
    if not render_url:
        return
        
    logger.info(f"Otomatik Uyandırma (Self-Ping) aktif: {render_url}")
    while True:
        try:
            # 10 dakika (600 saniye) uyu, sonra uyan ve kendine istek at
            time.sleep(600)
            urllib.request.urlopen(render_url)
            logger.info("Otomatik Uyandırma (Ping) başarılı, sistem ayakta!")
        except Exception as e:
            logger.debug(f"Otomatik Uyandırma hatası: {e}")


# ==========================================
# 6. GRACEFUL RUNTIME & HARDENING
# ==========================================
async def main():
    # Run algorithms self-tests on startup
    run_self_tests()
    
    # Start Render Keep-Alive HTTP server on a separate daemon thread
    port = int(os.getenv("PORT", "8080"))
    threading.Thread(target=run_http_server, args=(port,), daemon=True).start()
    threading.Thread(target=self_ping_loop, daemon=True).start()
    
    logger.info("Connecting to Telegram...")
    # client.start() automatically handles phone prompt in console if not logged in
    await client.start()  # type: ignore
    
    # Verify connection
    if not await client.is_user_authorized():
        logger.critical("Failed to authorize user. Check credentials and retry.")
        return
        
    me = await client.get_me()
    logger.info(f"Logged in successfully as: {me.first_name} (ID: {me.id}, Username: @{me.username})")
    
    # Print out a clear list of all groups/channels to help the user find their Target ID
    logger.info("--------------------------------------------------------------------------")
    logger.info("Üye ve Yönetici Olduğunuz Grup ve Kanalların Listesi:")
    logger.info("(Lütfen hedef grubunuzun adını bulun ve yanındaki ID değerini kopyalayıp .env'deki TARGET_CHAT alanına yazın)")
    async for dialog in client.iter_dialogs():
        if dialog.is_group or dialog.is_channel:
            logger.info(f" -> SOHBET ADI: '{dialog.name}' | ID: {dialog.id}")
    logger.info("--------------------------------------------------------------------------")
    
    # Print RENDER session string if we are in local mode so the user can easily copy it
    if not TELEGRAM_SESSION_STRING:
        session_str = StringSession.save(client.session)
        logger.info("==========================================================================")
        logger.info("!!! RENDER / BULUT PLATFORMLARI ICIN SEANS ANAHTARINIZ (SESSION STRING) !!!")
        logger.info("Aşağıdaki uzun karakter satırını kopyalayıp Render panelindeki")
        logger.info("TELEGRAM_SESSION_STRING ortam değişkenine değer olarak yapıştırın:")
        logger.info(f"\n{session_str}\n")
        logger.info("Bu şifre sayesinde Render oturumunuzu asla kaybetmeyecektir.")
        logger.info("==========================================================================")
        
    logger.info(f"Listening to chats: {SOURCE_CHATS} -> Forwarding to: {TARGET_CHAT}")
    
    # Hardened keep-alive connection loop
    while True:
        try:
            # Block until the client is disconnected
            await client.run_until_disconnected()
            logger.warning("Disconnected from Telegram. Attempting auto-reconnection...")
        except ConnectionError:
            logger.warning("Network connection error encountered. Retrying in 5 seconds...")
            await asyncio.sleep(5)
        except asyncio.CancelledError:
            logger.info("Bot execution cancelled.")
            break
        except Exception as e:
            logger.error(f"Unexpected connection loop error: {e}")
            await asyncio.sleep(5)


if __name__ == "__main__":
    try:
        # Run async main loop
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("Bot stopped manually by user (KeyboardInterrupt).")
        sys.exit(0)
