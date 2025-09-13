import discord
from discord.ext import commands
from discord.ui import View, Select, Modal, TextInput
import traceback

class PostulacionModal(Modal):
    def __init__(self, tipo):
        super().__init__(title=f"📝 Postulación - {tipo}")
        self.tipo = tipo
        self.nombre = TextInput(label="Nombre completo", placeholder="Tu nombre completo", max_length=100)
        self.edad = TextInput(label="Edad", placeholder="Tu edad (número)", max_length=3)
        self.experiencia = TextInput(
            label="Experiencia relevante",
            style=discord.TextStyle.paragraph,
            placeholder="Describe tu experiencia en este rol.",
            max_length=500
        )
        self.motivo = TextInput(
            label="¿Por qué quieres postular?",
            style=discord.TextStyle.paragraph,
            placeholder="Cuéntanos tus razones.",
            max_length=500
        )

        self.add_item(self.nombre)
        self.add_item(self.edad)
        self.add_item(self.experiencia)
        self.add_item(self.motivo)

    async def callback(self, interaction: discord.Interaction):
        try:
            embed = discord.Embed(
                title=f"📋 Postulación - {self.tipo}",
                description="Gracias por postularte. Aquí tienes un resumen de tus respuestas:",
                color=discord.Color.green()
            )
            embed.add_field(name="👤 Nombre", value=self.nombre.value, inline=False)
            embed.add_field(name="🎂 Edad", value=self.edad.value, inline=False)
            embed.add_field(name="💼 Experiencia", value=self.experiencia.value, inline=False)
            embed.add_field(name="❓ Motivo", value=self.motivo.value, inline=False)
            embed.set_footer(text="Sistema de postulaciones | J.A.R.V.I.S X")

            await interaction.user.send(embed=embed)
            await interaction.response.send_message(
                "✅ Postulación enviada. Revisa tu MD para el resumen.",
                ephemeral=True
            )
            print("[DEBUG] Modal enviado correctamente.")
        except discord.Forbidden:
            if not interaction.response.is_done():
                await interaction.response.send_message(
                    "⚠️ No puedo enviarte un MD. Verifica tu configuración de privacidad.",
                    ephemeral=True
                )
            print("[DEBUG] Error: Forbidden al enviar MD (usuario no permite DMs)")
            traceback.print_exc()
        except Exception as e:
            print("[DEBUG] Error inesperado en modal:")
            traceback.print_exc()
            if not interaction.response.is_done():
                await interaction.response.send_message(
                    f"❌ Ocurrió un error: {e}", ephemeral=True
                )

class Postulaciones(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @commands.command(name="p")
    async def postulacion_panel(self, ctx: commands.Context):
        print("[DEBUG] Comando !p ejecutado por:", ctx.author)
        embed = discord.Embed(
            title="📋 Panel de Postulaciones",
            description="Selecciona el tipo de postulación para comenzar el formulario:",
            color=discord.Color.blue()
        )
        options = [
            discord.SelectOption(label="Staff", description="Postúlate para el staff general", emoji="🛡️"),
            discord.SelectOption(label="Moderador", description="Postúlate como moderador del servidor", emoji="🔨"),
            discord.SelectOption(label="Desarrollador", description="Postúlate como desarrollador", emoji="💻"),
            discord.SelectOption(label="Diseñador", description="Postúlate como diseñador gráfico", emoji="🎨"),
        ]
        select = Select(
            placeholder="Selecciona una categoría para postularte",
            options=options
        )

        async def select_callback(interaction: discord.Interaction):
            print("[DEBUG] Se seleccionó opción:", select.values[0], "por usuario:", interaction.user)
            tipo = select.values[0]
            await interaction.response.send_modal(PostulacionModal(tipo))

        select.callback = select_callback
        view = View(timeout=None)
        view.add_item(select)

        await ctx.send(embed=embed, view=view)

async def setup(bot):
    await bot.add_cog(Postulaciones(bot))
    print("✅ Cog de Postulaciones cargado.")