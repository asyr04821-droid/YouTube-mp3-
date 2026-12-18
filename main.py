
import os
import asyncio
import logging
import tempfile
from pathlib import Path
from urllib.parse import urlparse

import yt_dlp
from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    ContextTypes,
    filters,
)

BOT_TOKEN = os.getenv("BOT_TOKEN")

logging.basicConfig(level=logging.INFO)
logging.getLogger("httpx").setLevel(logging.WARNING)

def valid_url(url):
    try:
        host = (urlparse(url).hostname or "").lower()
        return (
            url.startswith("https://")
            and (
                host == "youtube.com"
                or host.endswith(".youtube.com")
                or host == "youtu.be"
            )
        )
    except Exception:
        return False


def download_media(url, folder, mode):
    output = str(Path(folder) / "arnet.%(ext)s")

    if mode == "mp3":
        options = {
            "format": "bestaudio/best",
            "outtmpl": output,
            "noplaylist": True,
            "postprocessors": [{
                "key": "FFmpegExtractAudio",
                "preferredcodec": "mp3",
                "preferredquality": "192",
            }],
        }
    else:
        options = {
            "format": "best[ext=mp4][height<=720]/best[height<=720]",
            "outtmpl": output,
            "noplaylist": True,
            "merge_output_format": "mp4",
        }

    with yt_dlp.YoutubeDL(options) as ydl:
        ydl.download([url])

    extension = ".mp3" if mode == "mp3" else ".mp4"
    result = Path(folder) / ("arnet" + extension)

    if not result.exists():
        raise RuntimeError("Faýl tapylmady")

    return str(result)


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "👋 Salam! Men ARNET AI Downloader.\n\n"
        "🎵 MP3 audio\n"
        "🎬 MP4 video\n\n"
        "YouTube linkini iber!"
    )


async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "📌 Ulanylyşy:\n\n"
        "/start - Başlamak\n"
        "/mp3 - MP3 görnüşi\n"
        "/mp4 - MP4 görnüşi\n\n"
        "Ilki görnüşi saýla, soň link iber."
    )


async def choose_mp3(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["mode"] = "mp3"
    await update.message.reply_text("🎵 MP3 saýlandy. Indi link iber.")


async def choose_mp4(update: Update, context: ContextTypes.DEFAULT_TYPE):
    context.user_data["mode"] = "mp4"
    await update.message.reply_text("🎬 MP4 saýlandy. Indi link iber.")


async def handle_link(update: Update, context: ContextTypes.DEFAULT_TYPE):
    url = update.message.text.strip()

    if not valid_url(url):
        await update.message.reply_text("❌ Dogry YouTube linkini iber.")
        return

    mode = context.user_data.get("mode")

    if mode not in ("mp3", "mp4"):
        await update.message.reply_text(
            "Ilki /mp3 ýa-da /mp4 buýrugyny saýla."
        )
        return

    status = await update.message.reply_text("⏳ Faýl taýýarlanylýar...")

    try:
        with tempfile.TemporaryDirectory() as folder:
            file_path = await asyncio.to_thread(
                download_media, url, folder, mode
            )

            size = os.path.getsize(file_path)

            if size > 48 * 1024 * 1024:
                await status.edit_text(
                    "⚠️ Faýl 48 MB-den uly. Kiçiräk faýl saýla."
                )
                return

            with open(file_path, "rb") as media:
                if mode == "mp3":
                    await update.message.reply_audio(
                        audio=media,
                        title="ARNET AI MP3"
                    )
                else:
                    await update.message.reply_video(
                        video=media,
                        caption="🎬 ARNET AI MP4"
                    )

        await status.edit_text("✅ Taýýar!")

    except Exception:
        logging.exception("Media error")
        await status.edit_text(
            "❌ Ýalňyşlyk boldy. Linki ýa-da faýlyň elýeterliligini barla."
        )


def main():
    if not BOT_TOKEN:
        raise RuntimeError("BOT_TOKEN sazlanmady!")

    app = Application.builder().token(BOT_TOKEN).build()

    port = int(os.environ.get("PORT", 8080))
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(CommandHandler("mp3", choose_mp3))
    app.add_handler(CommandHandler("mp4", choose_mp4))

    app.add_handler(
        MessageHandler(filters.TEXT & ~filters.COMMAND, handle_link)
    )

    print("ARNET AI BOT STARTED!")

    app.run_polling(port=port)


if __name__ == "__main__":
    main()
