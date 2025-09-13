import discord
from discord.ext import commands, tasks
import asyncio

# Cambia esta contraseña por la que quieras
LOGIN_PASSWORD = "JARVIS2025@1121"

class LoginProtector(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.pending_guilds = {}

    @commands.Cog.listener()
    async def on_guild_join(self, guild):
        # ID del servidor oficial (ajusta este valor)
        OFICIAL_GUILD_ID = 1407090171479855169
        if guild.id == OFICIAL_GUILD_ID:
            return
        # Buscar un canal donde el bot pueda escribir
        channel = None
        for c in guild.text_channels:
            if c.permissions_for(guild.me).send_messages:
                channel = c
                break
        if not channel:
            return

        class PasswordModal(discord.ui.Modal, title="🔒 Activar JARVIS X"):
            def __init__(self, bot, guild):
                super().__init__()
                self.bot = bot
                self.guild = guild
                self.password = discord.ui.TextInput(label="Escribe la Contraseña de seguridad", style=discord.TextStyle.short, required=True)
                self.add_item(self.password)

            async def on_submit(self, interaction: discord.Interaction):
                if self.password.value.strip() == LOGIN_PASSWORD:
                    await interaction.response.send_message("✅ ¡Bot activado correctamente en este servidor!", ephemeral=True)
                    self.bot.get_cog('LoginProtector').pending_guilds.pop(self.guild.id, None)
                else:
                    await interaction.response.send_message("❌ Contraseña incorrecta. El bot será expulsado.", ephemeral=True)
                    await self.guild.leave()

        # Enviar mensaje y mostrar modal
        await channel.send(
            "🔒 **¡Hola! Soy JARVIS X.**\nPara activar el bot en este servidor, haz clic en el botón y escribe la contraseña de seguridad.\n\nSi no se introduce la contraseña correcta, el bot se expulsará automáticamente."
        )
        view = discord.ui.View()
        async def button_callback(interaction):
            await interaction.response.send_modal(PasswordModal(self.bot, guild))
        button = discord.ui.Button(label="Ingresar Contraseña", style=discord.ButtonStyle.primary, custom_id="login_password")
        button.callback = button_callback
        view.add_item(button)
        await channel.send(view=view)
        self.pending_guilds[guild.id] = True

        # Autoexpulsión si no se activa en 2 minutos
        async def auto_kick():
            await asyncio.sleep(120)
            if self.pending_guilds.get(guild.id):
                try:
                    await channel.send("⏳ Tiempo agotado. El bot será expulsado por seguridad.")
                except Exception:
                    pass
                try:
                    await guild.leave()
                except Exception:
                    pass
                self.pending_guilds.pop(guild.id, None)
        self.bot.loop.create_task(auto_kick())

async def setup(bot):
    await bot.add_cog(LoginProtector(bot))
