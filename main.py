
import os
import re
from datetime import time as dtime
from zoneinfo import ZoneInfo

import discord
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

        try:
            page = await browser.new_page(locale="fr-FR")

            await page.goto(
                URL,
                wait_until="domcontentloaded",
                timeout=60000
            )

            await page.wait_for_timeout(4000)

            # Essayer de charger les pays supplémentaires
            for _ in range(20):
                button = page.get_by_text(
                    re.compile(r"Afficher plus", re.IGNORECASE)
                )

                if await button.count() == 0:
                    break

                try:
                    await button.first.click(timeout=3000)
                    await page.wait_for_timeout(1000)
                except Exception:
                    break

            text = await page.locator("body").inner_text()

            print("TEXTE NG TOOLS :", text[:5000])

            # Repérer le début du classement
            match_start = re.search(
                r"#\s*Pays\s+Total",
                text,
                re.IGNORECASE
            )

            if not match_start:
                raise RuntimeError(
                    "Début du classement introuvable. "
                    "Vérifie les logs Railway."
                )

            # Repérer la fin du classement
            match_end = re.search(
                r"À propos de cette page",
                text[match_start.start():],
                re.IGNORECASE
            )

            if match_end:
                end = match_start.start() + match_end.start()
                ranking = text[match_start.start():end].strip()
            else:
                ranking = text[match_start.start():].strip()

            if len(ranking) < 100:
                raise RuntimeError("Classement récupéré trop court.")

            return ranking

        finally:
            await browser.close()


def split_message(message, limit=1900):
    chunks = []
    current = ""

    for line in message.splitlines():
        if len(line) > limit:
            if current:
                chunks.append(current)
                current = ""

            for i in range(0, len(line), limit):
                chunks.append(line[i:i + limit])

            continue

        if len(current) + len(line) + 1 > limit:
            chunks.append(current)
            current = line
        else:
            current += ("\n" if current else "") + line

    if current:
        chunks.append(current)

    return chunks


async def publish_notations(channel):
    try:
        ranking = await get_notations()

        header = (
            "📊 **NOTATIONS NATIONGLORY — JADE**\n"
            "Voici le classement général des pays :\n"
            "🔗 " + URL + "\n\n"
        )

        message = header + ranking
        chunks = split_message(message)

        for chunk in chunks:
            await channel.send(chunk)

        print("Classement publié avec succès.")
        return True

    except Exception as error:
        print("Erreur de récupération :", repr(error))

        try:
            await channel.send(
                "⚠️ Impossible de récupérer les notations Jade. "
                "Consulte les logs Railway."
            )
        except Exception as send_error:
            print("Erreur d'envoi Discord :", repr(send_error))

        return False


@tasks.loop(time=dtime(hour=19, minute=0, tzinfo=PARIS))
async def daily_notations():
    try:
        channel = bot.get_channel(CHANNEL_ID)

        if channel is None:
            channel = await bot.fetch_channel(CHANNEL_ID)

        await publish_notations(channel)

    except Exception as error:
        print("Erreur publication automatique :", repr(error))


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

    # Répondre immédiatement à Discord
    await interaction.response.defer(ephemeral=True)

    channel = interaction.channel

    if channel is None:
        await interaction.followup.send(
            "Impossible de trouver ce salon.",
            ephemeral=True
        )
        return

    success = await publish_notations(channel)

    if success:
        await interaction.followup.send(
            "✅ Le classement a été publié dans ce salon.",
            ephemeral=True
        )
    else:
        await interaction.followup.send(
            "⚠️ La récupération a échoué. Consulte les logs Railway.",
            ephemeral=True
        )


bot.run(TOKEN)
