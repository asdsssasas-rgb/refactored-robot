# bot.py
import os
import sys
import asyncio
import discord
from discord.ext import commands
from dotenv import load_dotenv
from files.embeds import embedInformation  # Función para crear embeds

# =========================
# CONFIGURACIÓN
# =========================
load_dotenv()
TOKEN = os.getenv("DISCORD_TOKEN")
if not TOKEN:
    raise SystemExit("🟡 ERROR: Falta DISCORD_TOKEN en el .env")

PREFIX = "!"
INTENTS = discord.Intents.all()
bot = commands.Bot(command_prefix=PREFIX, intents=INTENTS, help_command=None)

# IDs y recursos
CANAL_LOGS_ID = 1407389085185740852
USUARIO_MENCION_NAME = "pacojons030"
GIF_ON = "https://cdn.dribbble.com/userupload/22006145/file/original-34b279d8bf633bf897347b7e768ccb80.gif"
GIF_OFF = "https://cdn.dribbble.com/userupload/21937335/file/original-5a63ec8f6b4c27265f535f01b505c40c.gif"

# =========================
# EVENTOS
# =========================
@bot.event
async def on_ready():
    print("🟣 J.A.R.V.I.S X inicializando...")
    await asyncio.sleep(0.7)

    # Mensaje de encendido
    canal_logs = bot.get_channel(CANAL_LOGS_ID)
    if isinstance(canal_logs, discord.TextChannel):
        e = embedInformation("🟢 El bot está prendido.")
        e.set_image(url=GIF_ON)

        usuario = canal_logs.guild.get_member_named(USUARIO_MENCION_NAME)
        content = f"🟢 Su bot **J.A.R.V.I.S X** está activo, señor {usuario.mention}" if usuario else f"🟢 Su bot **J.A.R.V.I.S X** está activo, señor @{USUARIO_MENCION_NAME}"
        await canal_logs.send(content=content, embed=e)

    await bot.change_presence(
        status=discord.Status.online,
        activity=discord.Game("⚡ J.A.R.V.I.S X online")
    )
    print("🟢 Sistema online.")

# =========================
# COMANDOS DE ADMIN
# =========================
@commands.check_any(commands.is_owner(), commands.has_permissions(administrator=True))
@bot.command(name="shutdown", aliases=["off", "apagar"])
async def shutdown_cmd(ctx: commands.Context):
    """Apaga el bot."""
    canal_logs = bot.get_channel(CANAL_LOGS_ID)
    e = embedInformation("🔴 El bot está apagado.")
    e.set_image(url=GIF_OFF)
    if isinstance(canal_logs, discord.TextChannel):
        await canal_logs.send(content=f"🔴 **Apagando…** orden de {ctx.author.mention}", embed=e)
    await ctx.send("🔴 **Sistema J.A.R.V.I.S X apagándose…**")
    await asyncio.sleep(1)
    await bot.close()

@commands.check_any(commands.is_owner(), commands.has_permissions(administrator=True))
@bot.command(name="reload")
async def reload_cmd(ctx: commands.Context):
    """Reinicia el bot internamente."""
    canal_logs = bot.get_channel(CANAL_LOGS_ID)
    e = embedInformation("🔄 El bot está reiniciando.")
    e.set_image(url=GIF_OFF)
    if isinstance(canal_logs, discord.TextChannel):
        await canal_logs.send(content=f"🔄 **Reiniciando…** orden de {ctx.author.mention}", embed=e)
    await ctx.send("🔄 **Sistema J.A.R.V.I.S X reiniciando…**")
    await asyncio.sleep(1)

    # Reinicio interno del bot
    python = sys.executable
    os.execv(python, [python] + sys.argv)

# =========================
# COMANDOS UTILES
# =========================
@bot.command()
async def ping(ctx):
    await ctx.send(f"🏓 Pong! Latencia: {round(bot.latency*1000)} ms")

@bot.command()
async def info(ctx):
    e = discord.Embed(
        title="🤖 J.A.R.V.I.S X",
        description="Asistente avanzado con seguridad, paneles y tickets futuristas.",
        color=discord.Color.blue()
    )
    e.add_field(name="⚙️ Versión", value="2.0", inline=True)
    e.add_field(name="🟢 Estado", value="Online", inline=True)
    e.add_field(name="🔒 Seguridad", value="Anti-raid + Protección avanzada", inline=False)
    e.set_footer(text="J.A.R.V.I.S X 🔥")
    await ctx.send(embed=e)

# =========================
# MANEJO DE ERRORES
# =========================
@bot.event
async def on_command_error(ctx, error):
    if isinstance(error, commands.CommandNotFound):
        return
    if isinstance(error, commands.MissingPermissions):
        return await ctx.send("❌ Necesitas permisos de **Administrador** para usar este comando.")
    if isinstance(error, commands.NotOwner):
        return await ctx.send("❌ Solo el **owner** del bot puede usar este comando.")
    await ctx.send(f"⚠️ Error en el comando: `{error}`")

# =========================
# CARGA DE COGS
# =========================
async def cargar_cogs():
    extensiones = [
        "cogs.ally",
        "cogs.bienvenidas",
        "cogs.economia",
        "cogs.embeds",
        "cogs.help",
        "cogs.login",
        "cogs.logs",
        "cogs.moderacion",
        "cogs.musica",
        "cogs.niveles",
        "cogs.security",
        "cogs.sorteos",
        "cogs.tickets",
        "cogs.modals",
        "cogs.postulaciones",
    ]
    for ext in extensiones:
        try:
            await bot.load_extension(ext)
            print(f"✅ Cargado {ext}")
        except Exception as e:
            print(f"❌ Error cargando {ext}: {e}")

# =========================
# EJECUTAR BOT
# =========================
async def main():
    async with bot:
        await cargar_cogs()
        await bot.start(TOKEN)

if __name__ == "__main__":
    asyncio.run(main())
