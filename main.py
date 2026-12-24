
import os
import discord
from discord.ext import commands
from playwright.async_api import async_playwright

TOKEN = os.environ["DISCORD_TOKEN"]
CHANNEL_ID = int(os.environ["DISCORD_CHANNEL_ID"])

URL = "https://nationsglory.fr/notations/jade"

intents = discord.Intents.default()
bot = commands.Bot(command_prefix="!", intents=intents)


async def get_notations():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)

        page = await browser.new_page()
        await page.goto(
            URL,
            wait_until="domcontentloaded",
            timeout=60000
        )

        await page.wait_for_timeout(5000)

        tables = await page.locator("table").evaluate_all("""
            tables => tables.map(table => {
                return Array.from(table.querySelectorAll("tr"))
                    .map(row =>
                        Array.from(row.querySelectorAll("th, td"))
                            .map(cell => cell.innerText.trim())
                    )
                    .filter(row => row.length > 0);
            })
        """)

        await browser.close()

        if not tables:
            raise Exception(
                "Aucun tableau trouvé sur la page officielle."
            )

        # On sélectionne le tableau qui contient le plus de lignes.
        table = max(tables, key=len)

        if len(table) < 2:
            raise Exception("Le tableau ne contient pas assez de données.")

        return table


def format_notations(rows):
    lines = ["🏆 **NOTATIONS DE JADE**", ""]

    for row in rows:
        clean_row = [
            cell.replace("`", "'").replace("\n", " ").strip()
            for cell in row
        ]

        lines.append(" | ".join(clean_row))

    return "\n".join(lines)


async def send_long_message(channel, message):
    # Discord limite les messages à 2000 caractères.
    parts = []
    current = ""

    for line in message.split("\n"):
        if len(current) + len(line) + 1 > 1900:
            parts.append(current)
            current = ""

        current += line + "\n"

    if current:
        parts.append(current)

    for part in parts:
        await channel.send(part)


@bot.event
async def on_ready():
    print(f"Bot connecté : {bot.user}")

    await bot.tree.sync()
    print("Commandes synchronisées !")


@bot.tree.command(
    name="notations",
    description="Publier les notations actuelles de Jade"
)
async def notations(interaction: discord.Interaction):
    await interaction.response.defer(ephemeral=True)

    try:
        rows = await get_notations()
        message = format_notations(rows)

        channel = bot.get_channel(CHANNEL_ID)

        if channel is None:
            channel = await bot.fetch_channel(CHANNEL_ID)

        await send_long_message(channel, message)

        await interaction.followup.send(
            "✅ Les notations de Jade ont été publiées !",
            ephemeral=True
        )

    except Exception as error:
        print(f"Erreur notations : {error}")

        await interaction.followup.send(
            f"❌ Impossible de récupérer les notations : {error}",
            ephemeral=True
        )


bot.run(TOKEN)

import os
import discord
from discord.ext import commands
from playwright.async_api import async_playwright

TOKEN = os.environ["DISCORD_TOKEN"]
CHANNEL_ID = int(os.environ["DISCORD_CHANNEL_ID"])

URL = "https://nationsglory.fr/notations/jade"

intents = discord.Intents.default()
bot = commands.Bot(command_prefix="!", intents=intents)


async def get_notations():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)

        page = await browser.new_page()
        await page.goto(
            URL,
            wait_until="domcontentloaded",
            timeout=60000
        )

        await page.wait_for_timeout(5000)

        tables = await page.locator("table").evaluate_all("""
            tables => tables.map(table => {
                return Array.from(table.querySelectorAll("tr"))
                    .map(row =>
                        Array.from(row.querySelectorAll("th, td"))
                            .map(cell => cell.innerText.trim())
                    )
                    .filter(row => row.length > 0);
            })
        """)

        await browser.close()

        if not tables:
            raise Exception(
                "Aucun tableau trouvé sur la page officielle."
            )

        # On sélectionne le tableau qui contient le plus de lignes.
        table = max(tables, key=len)

        if len(table) < 2:
            raise Exception("Le tableau ne contient pas assez de données.")

        return table


def format_notations(rows):
    lines = ["🏆 **NOTATIONS DE JADE**", ""]

    for row in rows:
        clean_row = [
            cell.replace("`", "'").replace("\n", " ").strip()
            for cell in row
        ]

        lines.append(" | ".join(clean_row))

    return "\n".join(lines)


async def send_long_message(channel, message):
    # Discord limite les messages à 2000 caractères.
    parts = []
    current = ""

    for line in message.split("\n"):
        if len(current) + len(line) + 1 > 1900:
            parts.append(current)
            current = ""

        current += line + "\n"

    if current:
        parts.append(current)

    for part in parts:
        await channel.send(part)


@bot.event
async def on_ready():
    print(f"Bot connecté : {bot.user}")

    await bot.tree.sync()
    print("Commandes synchronisées !")


@bot.tree.command(
    name="notations",
    description="Publier les notations actuelles de Jade"
)
async def notations(interaction: discord.Interaction):
    await interaction.response.defer(ephemeral=True)

    try:
        rows = await get_notations()
        message = format_notations(rows)

        channel = bot.get_channel(CHANNEL_ID)

        if channel is None:
            channel = await bot.fetch_channel(CHANNEL_ID)

        await send_long_message(channel, message)

        await interaction.followup.send(
            "✅ Les notations de Jade ont été publiées !",
            ephemeral=True
        )

    except Exception as error:
        print(f"Erreur notations : {error}")

        await interaction.followup.send(
            f"❌ Impossible de récupérer les notations : {error}",
            ephemeral=True
        )


bot.run(TOKEN)
 
