
import os
import re
import asyncio
from datetime import time as dtime
from zoneinfo import ZoneInfo

import discord
from discord import app_commands
from discord.ext import commands, tasks
from playwright.async_api import async_playwright

TOKEN = os.environ["DISCORD_TOKEN"]
CHANNEL_ID = int(os.environ["DISCORD_CHANNEL_ID"])

URL = "https://ng-tools.fr/notations?serveur=jade"
PARIS = ZoneInfo("Europe/Paris")

intents = discord.Intents.default()
bot = commands.Bot(command_prefix="!", intents=intents)


async def get_notations():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page(locale="fr-FR")

        try:
            await page.goto(
                URL,
                wait_until="domcontentloaded",
                timeout=60000
            )

            await page.wait_for_timeout(2000)

            # Charger les pays supplémentaires
            for _ in range(10):
                button = page.get_by_text(
                    re.compile(r"Afficher plus"),
                    exact=False
                )

                if await button.count() == 0:
                    break

                await button.first.click()
                await page.wait_for_timeout(700)

            text = await page.locator("body").inner_text()
            print("TEXTE RÉCUPÉRÉ PAR LE BOT :", text[:5000])

            start = text.find("#Pays Total")
            end = text.find("À propos de cette page")

            if start == -1 or end == -1 or end <= start:
                raise RuntimeError(
                    "Impossible de trouver le classement sur NG Tools."
                )

            ranking = text[start:end].strip()

            if "Afficher plus" in ranking:
                raise RuntimeError(
                    "Le chargement des pays semble incomplet."
                )

            return ranking

        finally:
            await browser.close()


async def publish_notations(channel):
    try:
        ranking = await get_notations()

        header = (
            "📊 **NOTATIONS NATIONGLORY — JADE**\n"
            "Voici le classement général des pays :\n"
            "🔗 https://ng-tools.fr/notations?serveur=jade\n\n"
        )

        message = header + ranking

        # Discord limite les messages à 2000 caractères
        chunks = [
            message[i:i + 1900]
            for i in range(0, len(message), 1900)
        ]

        for chunk in chunks:
            await channel.send(chunk)

    except Exception as error:
        print("Erreur de récupération :", error)
        await channel.send(
            "⚠️ Impossible de récupérer les notations Jade. "
            "La source est peut-être temporairement indisponible."
        )


@tasks.loop(time=dtime(hour=19, minute=0, tzinfo=PARIS))
async def daily_notations():
    channel = bot.get_channel(CHANNEL_ID)

    if channel is None:
        channel = await bot.fetch_channel(CHANNEL_ID)

    await publish_notations(channel)


@bot.event
async def on_ready():
    print(f"Bot connecté : {bot.user}")

    await bot.tree.sync()

    if not daily_notations.is_running():
        daily_notations.start()


@bot.tree.command(
    name="notations",
    description="Afficher les notations des pays de Jade"
)
async def notations(interaction: discord.Interaction):
    await interaction.response.send_message(
        "⏳ Récupération du classement Jade...",
        ephemeral=True
    )

    channel = interaction.channel

    if channel is None:
        return

    await publish_notations(channel)


bot.run(TOKEN)

