import discord
from discord.ext import commands
from discord.ui import View, Button, Select, TextInput
import random
import asyncio

class Sorteos(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.sorteos_data = {}  # id mensaje: [participantes]
        self.premio = None
        self.tiempo = None
        self.winners = None
        self.channel = None
        self.anuncio = None

    @commands.command(name="sorteos")
    @commands.has_permissions(administrator=True)
    async def sorteos(self, ctx):
        # Buscar si ya existe un panel igual en el canal
        panel_existente = None
        async for mensaje in ctx.channel.history(limit=30):
            if mensaje.author == ctx.guild.me and mensaje.embeds:
                if "SORTEO EN CURSO" in (mensaje.embeds[0].title or ""):
                    panel_existente = mensaje
                    break
        if panel_existente:
            await ctx.send("❌ Ya hay un panel de sorteo en este canal.")
            return
        class SorteoModal(discord.ui.Modal, title="Configurar Sorteo"):
            canal = discord.ui.TextInput(
                label="Canal del sorteo (ID)",
                placeholder="Ejemplo: 123456789012345678",
                required=True,
                max_length=25
            )
            ganadores = discord.ui.TextInput(
                label="Máximos ganadores",
                placeholder="Ejemplo: 1, 2, 3...",
                required=True,
                max_length=2
            )
            premio = discord.ui.TextInput(
                label="Premio",
                placeholder="Ejemplo: 1000 Coins, VIP, etc.",
                required=True,
                max_length=50
            )
            tiempo = discord.ui.TextInput(
                label="Tiempo (segundos)",
                placeholder="Ejemplo: 60, 300, 600...",
                required=True,
                max_length=5
            )
            def __init__(self, bot, guild):
                super().__init__()
                self.bot = bot
                self.guild = guild
            async def on_submit(self, interaction: discord.Interaction):
                try:
                    canal_id = int(self.canal.value)
                    canal = self.guild.get_channel(canal_id)
                    if not canal:
                        await interaction.response.send_message("❌ Canal inválido.", ephemeral=True)
                        return
                    perms = canal.permissions_for(self.guild.me)
                    if not perms.send_messages:
                        await interaction.response.send_message("❌ El bot no tiene permisos para enviar mensajes en ese canal.", ephemeral=True)
                        return
                    ganadores = int(self.ganadores.value)
                    if ganadores < 1 or ganadores > 10:
                        await interaction.response.send_message("❌ Máximos ganadores debe ser entre 1 y 10.", ephemeral=True)
                        return
                    premio = self.premio.value
                    tiempo = int(self.tiempo.value)
                    if tiempo < 10 or tiempo > 3600:
                        await interaction.response.send_message("❌ Tiempo debe ser entre 10 y 3600 segundos.", ephemeral=True)
                        return
                    embed = discord.Embed(
                        title="🎁 ¡SORTEO EN CURSO!",
                        description=f"Premio: **{premio}**\nReacciona con 🎉 para participar!\nTiempo: {tiempo} segundos\nGanadores: **{ganadores}**",
                        color=discord.Color.gold()
                    )
                    embed.set_footer(text="JARVIS Sorteos | Mythical Network", icon_url="https://i.imgur.com/4M34hi2.png")
                    view = discord.ui.View(timeout=tiempo)
                    participantes = set()
                    participantes_nombres = []
                    class ParticiparButton(discord.ui.Button):
                        def __init__(self, mensaje):
                            super().__init__(label="Participar 🎉", style=discord.ButtonStyle.green)
                            self.mensaje = mensaje
                        async def callback(self, interaction2):
                            if interaction2.user.id not in participantes:
                                participantes.add(interaction2.user.id)
                                embed.description = f"Premio: **{premio}**\nReacciona con 🎉 para participar!\nTiempo: {tiempo} segundos\nGanadores: **{ganadores}**\n\n**Participantes:** {len(participantes)}"
                                await self.mensaje.edit(embed=embed, view=view)
                            await interaction2.response.send_message("¡Estás participando en el sorteo!", ephemeral=True)
                    mensaje = await canal.send(embed=embed, view=view)
                    view.add_item(ParticiparButton(mensaje))
                    await mensaje.edit(embed=embed, view=view)
                    await view.wait()
                    if participantes:
                        ganadores_ids = random.sample(list(participantes), min(ganadores, len(participantes)))
                        ganadores_menciones = [canal.guild.get_member(uid).mention for uid in ganadores_ids if canal.guild.get_member(uid)]
                        await canal.send(f"🎉 ¡Felicidades a los ganadores: {', '.join(ganadores_menciones)}! Han ganado el sorteo de **{premio}**.")
                    else:
                        await canal.send("Nadie participó en el sorteo.")
                except Exception as e:
                    await interaction.response.send_message(f"❌ Error detectado: {type(e).__name__}: {e}", ephemeral=True)
        class SorteoSetupView(discord.ui.View):
            def __init__(self, bot, guild):
                super().__init__(timeout=60)
                self.bot = bot
                self.guild = guild
            @discord.ui.button(label="Configurar Sorteo", style=discord.ButtonStyle.primary)
            async def setup_button(self, interaction: discord.Interaction, button: discord.ui.Button):
                await interaction.response.send_modal(SorteoModal(self.bot, self.guild))
        await ctx.send("📝 Pulsa el botón para configurar el sorteo:", view=SorteoSetupView(self.bot, ctx.guild))

async def setup(bot):
    await bot.add_cog(Sorteos(bot))
    print("✅ Cog de sorteos cargado.")