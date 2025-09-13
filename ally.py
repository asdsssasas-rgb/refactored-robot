import discord
from discord.ext import commands
from discord.ui import View

class AllyRequestModal(discord.ui.Modal, title="Solicitud de Alianza - Servidor Minecraft"):
    nombre = discord.ui.TextInput(
        label="Nombre del servidor",
        placeholder="Ej: MythicalMC",
        required=True,
        max_length=32
    )
    plantilla = discord.ui.TextInput(
        label="Plantilla del Discord",
        placeholder="Pega aquí tu plantilla del DC",
        required=True,
        max_length=800
    )
    miembros = discord.ui.TextInput(
        label="Miembros en Discord",
        placeholder="Ej: 1500",
        required=True,
        max_length=8
    )
    objetivos = discord.ui.TextInput(
        label="Objetivos de la Alianza",
        style=discord.TextStyle.paragraph,
        placeholder="Explica los beneficios y propósitos de la alianza",
        required=True,
        max_length=300
    )
    representante = discord.ui.TextInput(
        label="Representante",
        placeholder="Tu usuario de Discord",
        required=True,
        max_length=32
    )

    async def on_submit(self, interaction: discord.Interaction):
        embed = discord.Embed(title="📨 Nueva Solicitud de Alianza", color=discord.Color.green())
        embed.add_field(name="Servidor", value=self.nombre.value, inline=True)
        embed.add_field(name="Plantilla del Discord", value=self.plantilla.value, inline=True)
        embed.add_field(name="Miembros Discord", value=self.miembros.value, inline=True)
        embed.add_field(name="Objetivos de la Alianza", value=self.objetivos.value, inline=False)
        embed.add_field(name="Representante", value=self.representante.value, inline=True)
        embed.set_footer(text=f"ID: {interaction.user.id}")

        canal = None
        if interaction.guild:
            canal = interaction.guild.get_channel(1407767057314877582)
        if canal and isinstance(canal, discord.TextChannel):
            view = AllyReviewView(
                user_id=interaction.user.id,
                server_name=self.nombre.value
            )
            await canal.send(embed=embed, view=view)
        await interaction.response.send_message("✅ Solicitud enviada correctamente. El staff revisará tu alianza.", ephemeral=True)
        try:
            await interaction.user.send("Has solicitado una alianza. El staff revisará tu solicitud y te contactará por este medio.")
        except Exception:
            pass


# Vista para aceptar/rechazar alianza
class AllyReviewView(discord.ui.View):
    def __init__(self, user_id, server_name):
        super().__init__(timeout=None)
        self.user_id = user_id
        self.server_name = server_name

    @discord.ui.button(label="Aceptar Alianza", style=discord.ButtonStyle.green, emoji="✅")
    async def aceptar(self, interaction: discord.Interaction, button: discord.ui.Button):
        user = None
        if interaction.guild:
            user = interaction.guild.get_member(self.user_id)
        if not user:
            try:
                user = await interaction.client.fetch_user(self.user_id)
            except Exception:
                user = None
        if user:
            try:
                await user.send(f"¡Fuiste aceptado para la alianza con {self.server_name}!")
            except Exception:
                await interaction.response.send_message("No se pudo enviar el MD al usuario.", ephemeral=True)
        if interaction.message:
            await interaction.message.edit(content="✅ Alianza aceptada.", view=None)
        await interaction.response.send_message("Alianza aceptada y notificado al usuario.", ephemeral=True)

    @discord.ui.button(label="Rechazar Alianza", style=discord.ButtonStyle.red, emoji="❌")
    async def rechazar(self, interaction: discord.Interaction, button: discord.ui.Button):
        user = None
        if interaction.guild:
            user = interaction.guild.get_member(self.user_id)
        if not user:
            try:
                user = await interaction.client.fetch_user(self.user_id)
            except Exception:
                user = None
        if user:
            try:
                await user.send(f"Tu solicitud de alianza con {self.server_name} fue rechazada.")
            except Exception:
                await interaction.response.send_message("No se pudo enviar el MD al usuario.", ephemeral=True)
        if interaction.message:
            await interaction.message.edit(content="❌ Alianza rechazada.", view=None)
        await interaction.response.send_message("Alianza rechazada y notificado al usuario.", ephemeral=True)


# View global para el panel de alianzas
class AllyPanelView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="Solicitar Alianza", style=discord.ButtonStyle.green, emoji="🤝", custom_id="panelally_solicitar")
    async def solicitar(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_modal(AllyRequestModal())

    @discord.ui.button(label="Ver Alianzas", style=discord.ButtonStyle.blurple, emoji="📜", custom_id="panelally_ver")
    async def ver(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_message(
            "Alianzas activas:\n- Servidor A\n- Servidor B\n- Servidor C", ephemeral=True)

    @discord.ui.button(label="Requisitos", style=discord.ButtonStyle.gray, emoji="📋", custom_id="panelally_requisitos")
    async def requisitos(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_message(
            "Requisitos para alianza:\n- Comunidad activa\n- Respeto mutuo\n- No spam\n- Beneficio para ambas partes", ephemeral=True)


class Ally(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @commands.command(name="panelally")
    async def panelally(self, ctx):
        embed = discord.Embed(
            title="🤝 Panel de Alianzas Minecraft",
            description=(
                "Solicita o consulta alianzas para tu servidor de Minecraft.\n\n"
                "**Opciones:**\n"
                "- Solicitar alianza\n"
                "- Ver alianzas activas\n"
                "- Requisitos\n\n"
                "Usa los botones para interactuar."
            ),
            color=discord.Color.purple()
        )
        view = AllyPanelView()
        canal_panel = ctx.guild.get_channel(1407763835984543865)
        if canal_panel and hasattr(canal_panel, 'send'):
            await canal_panel.send(embed=embed, view=view)
            await ctx.send(f"Panel de alianzas publicado en <#{1407763835984543865}>", delete_after=10)
        else:
            await ctx.send(embed=embed, view=view)


async def setup(bot):
    await bot.add_cog(Ally(bot))
    bot.add_view(AllyPanelView())  # Registrar la View global
