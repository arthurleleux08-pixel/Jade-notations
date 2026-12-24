import os
import discord
from discord.ext import commands
from playwright.async_api import async_playwright

TOKEN = os.environ["DISCORD_TOKEN"]
CHANNEL_ID = int(os.environ["DISCORD_CHANNEL_ID"])

# Page officielle des notations du serveur Jade
URL = "https://nationsglory.fr/notations/jade"

intents = discord.Intents.default()
bot = commands.Bot(command_prefix="!", intents=intents)


async def recuperer_notations():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page()

        await page.goto(
    URL,
    wait_until="domcontentloaded",
    timeout=60000
        )
        await page.wait_for_timeout(5000)

        contenu = await page.locator("body").inner_text()

        await browser.close()

        return contenu


@bot.event
async def on_ready():
    print(f"Bot connecté : {bot.user}")
    await bot.tree.sync()


@bot.tree.command(
    name="notations",
    description="Afficher les notations officielles de Jade"
)
async def notations(interaction: discord.Interaction):
    await interaction.response.defer(ephemeral=True)

    try:
        contenu = await recuperer_notations()

        channel = bot.get_channel(CHANNEL_ID)
        if channel is None:
            channel = await bot.fetch_channel(CHANNEL_ID)

        message = "**🏆 NOTATIONS OFFICIELLES — JADE**\n"
        message += contenu[:1800]

        await channel.send(message)

        await interaction.followup.send(
            "✅ Les notations ont été envoyées !",
            ephemeral=True
        )

    except Exception as erreur:
        await interaction.followup.send(
            f"❌ Erreur : {erreur}",
            ephemeral=True
        )


bot.run(TOKEN)

 
