
import os
import re
import discord
from discord.ext import commands
from playwright.async_api import async_playwright

TOKEN = os.environ["DISCORD_TOKEN"]
CHANNEL_ID = int(os.environ["DISCORD_CHANNEL_ID"])

URL = "https://ng-tools.fr/notations?serveur=jade"

intents = discord.Intents.default()
bot = commands.Bot(command_prefix="!", intents=intents)


async def recuperer_notations():
    async with async_playwright() as p:
        browser = await p.chromium.launch(headless=True)
        page = await browser.new_page(locale="fr-FR")

        await page.goto(
            URL,
            wait_until="domcontentloaded",
            timeout=60000
        )

        await page.wait_for_timeout(4000)

        # Charger les pays supplémentaires
        for _ in range(30):
            bouton = page.get_by_text(
                re.compile("Afficher plus"),
                exact=False
            )

            if await bouton.count() == 0:
                break

            try:
                await bouton.last.click(timeout=3000)
                await page.wait_for_timeout(500)
            except Exception:
                break

        texte = await page.locator("body").inner_text()
        await browser.close()

    debut = texte.find("#Pays Total")
    fin = texte.find("À propos de cette page", debut)

    if debut == -1:
        raise Exception("Classement introuvable sur NG Tools.")

    classement = texte[debut:fin if fin != -1 else len(texte)]

    # Repérer les rangs, pays et notes dans le texte récupéré
    motif = re.compile(
        r"(?<!\d)(\d{1,3})\s*"
        r"(?:\d{1,3}\s*)?"
        r"(?:Image)?\s*(?:E\s*)?"
        r"([A-ZÀ-ÖØ-Þ][A-Za-zÀ-ÿ'’ -]*?)\s+"
        r"(\d{1,2},\d)"
        r"(?=[+-]|\s|$)"
    )

    resultats = []

    for match in motif.finditer(classement):
        rang, pays, note = match.groups()
        pays = pays.strip()

        if pays and len(pays) < 60:
            resultats.append((rang, pays, note))

    # Éviter de publier un résultat incomplet ou mal lu
    uniques = {}
    for rang, pays, note in resultats:
        uniques[(rang, pays)] = note

    if len(uniques) < 10:
        raise Exception(
            "Lecture incomplète du classement. "
            "Consulte les logs Railway."
        )

    return [
        (rang, pays, note)
        for (rang, pays), note in uniques.items()
    ]


def creer_messages(resultats):
    lignes = [
        "🏆 **NOTATIONS OFFICIELLES — JADE**",
        "📊 Classement par note totale",
        ""
    ]

    for rang, pays, note in resultats:
        lignes.append(f"**{rang}.** {pays} — **{note}**")

    messages = []
    actuel = ""

    for ligne in lignes:
        if len(actuel) + len(ligne) + 1 > 1900:
            messages.append(actuel)
            actuel = ""

        actuel += ligne + "\n"

    if actuel:
        messages.append(actuel)

    return messages


@bot.event
async def on_ready():
    print(f"Bot connecté : {bot.user}")
    await bot.tree.sync()
    print("Commandes synchronisées !")


@bot.tree.command(
    name="notations",
    description="Publier les notations officielles de Jade"
)
async def notations(interaction: discord.Interaction):
    await interaction.response.defer(ephemeral=True)

    try:
        resultats = await recuperer_notations()

        channel = bot.get_channel(CHANNEL_ID)

        if channel is None:
            channel = await bot.fetch_channel(CHANNEL_ID)

        messages = creer_messages(resultats)

        for message in messages:
            await channel.send(message)

        await interaction.followup.send(
            f"✅ Classement envoyé ! {len(resultats)} entrées récupérées.",
            ephemeral=True
        )

    except Exception as erreur:
        print(f"ERREUR NOTATIONS : {erreur}")

        await interaction.followup.send(
            f"❌ Erreur : {erreur}",
            ephemeral=True
        )


bot.run(TOKEN)

 
