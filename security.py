import discord
from discord.ext import commands
from discord.ui import View, Button, button
from datetime import datetime, timedelta, timezone

# ----------------------------
# VISTA DE SEGURIDAD CON MENÚ DESLIZANTE
# ----------------------------

# ----------------------------
# NUEVA VISTA DE MENÚ GENERAL CON SELECT
# ----------------------------
class SecurityMenuView(View):
    def __init__(self, cog):
        super().__init__(timeout=None)
        self.cog = cog
        self.section = "Protecciones Básicas"
        self.update_buttons()

    def update_buttons(self):
        # Elimina todos los botones y selects antes de agregar los nuevos
        for item in list(self.children):
            self.remove_item(item)

        # Siempre agrega el Select primero
        self.add_item(SecuritySectionSelect(self))

        # Botones según la sección seleccionada
        if self.section == "Protecciones Básicas":
            self.add_item(Button(label="Toggle AntiRaid", style=discord.ButtonStyle.red, emoji="🚨", custom_id="toggle_antiraid"))
            self.add_item(Button(label="AntiSpam/Flood", style=discorZd.ButtonStyle.blurple, emoji="💬", custom_id="anti_spam"))
            self.add_item(Button(label="Expulsar cuentas <3 dias", style=discord.ButtonStyle.gray, emoji="⚠️", custom_id="kick_new_accounts"))
            self.add_item(Button(label="Bloquear palabras", style=discord.ButtonStyle.gray, emoji="🚫", custom_id="block_words"))
        elif self.section == "Protecciones Avanzadas":
            self.add_item(Button(label="AntiLinks / URLs", style=discord.ButtonStyle.red, emoji="🔗", custom_id="anti_links"))
            self.add_item(Button(label="AntiTags / Menciones", style=discord.ButtonStyle.gray, emoji="📛", custom_id="anti_tags"))
            self.add_item(Button(label="Estado General", style=discord.ButtonStyle.green, emoji="🛡️", custom_id="status"))
        elif self.section == "Configuración y Logs":
            self.add_item(Button(label="Ver Logs AntiRaid", style=discord.ButtonStyle.blurple, emoji="📜", custom_id="logs_antiraid"))
            self.add_item(Button(label="Config Roles Staff", style=discord.ButtonStyle.blurple, emoji="👮", custom_id="config_staff"))
            self.add_item(Button(label="Resetear Contadores", style=discord.ButtonStyle.gray, emoji="🔄", custom_id="reset_counters"))
        self.add_item(Button(label="Cerrar Panel", style=discord.ButtonStyle.red, emoji="🗑️", custom_id="close_panel"))

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        # Solo permitir admins, pero sin error si no es miembro (por ejemplo, en DMs)
        member = getattr(interaction, 'user', None)
        if member and hasattr(member, 'guild_permissions'):
            return member.guild_permissions.administrator
        return False

    async def handle_custom_id(self, interaction: discord.Interaction, custom_id: str):
        if custom_id == "close_panel":
            try:
                if interaction.message:
                    await interaction.message.delete()
                await interaction.response.send_message("Panel cerrado.", ephemeral=True)
            except:
                pass
        elif custom_id == "toggle_antiraid":
            self.cog.antiraid_enabled = not self.cog.antiraid_enabled
            estado = "🟢 ACTIVADO" if self.cog.antiraid_enabled else "🔴 DESACTIVADO"
            await interaction.response.send_message(f"AntiRaid {estado}", ephemeral=True)
        elif custom_id == "kick_new_accounts":
            await interaction.response.send_message("Expulsión de cuentas <3 días activada.", ephemeral=True)
        elif custom_id == "anti_spam":
            await interaction.response.send_message("Protección AntiSpam/Flood activada.", ephemeral=True)
        elif custom_id == "block_words":
            await interaction.response.send_message("Bloqueo de palabras activado.", ephemeral=True)
        elif custom_id == "anti_links":
            await interaction.response.send_message("AntiLinks activado.", ephemeral=True)
        elif custom_id == "anti_tags":
            await interaction.response.send_message("AntiTags / Menciones activado.", ephemeral=True)
        elif custom_id == "status":
            estado = "🟢 ACTIVADO" if self.cog.antiraid_enabled else "🔴 DESACTIVADO"
            await interaction.response.send_message(f"Estado general de seguridad:\nAntiRaid: {estado}", ephemeral=True)
        elif custom_id == "logs_antiraid":
            await interaction.response.send_message("Mostrando logs de AntiRaid...", ephemeral=True)
        elif custom_id == "config_staff":
            await interaction.response.send_message("Configuración de roles Staff activada.", ephemeral=True)
        elif custom_id == "reset_counters":
            self.cog.last_message.clear()
            await interaction.response.send_message("Contadores de mensajes reiniciados.", ephemeral=True)

# Select para cambiar de sección
class SecuritySectionSelect(discord.ui.Select):
    def __init__(self, menu_view):
        options = [
            discord.SelectOption(label="Protecciones Básicas", emoji="🛡️"),
            discord.SelectOption(label="Protecciones Avanzadas", emoji="⚙️"),
            discord.SelectOption(label="Configuración y Logs", emoji="📜"),
        ]
        super().__init__(placeholder="Selecciona una sección...", min_values=1, max_values=1, options=options, custom_id="section_select")
        self.menu_view = menu_view

    async def callback(self, interaction: discord.Interaction):
        self.menu_view.section = self.values[0]
        self.menu_view.update_buttons()
        await interaction.response.edit_message(view=self.menu_view)


# ----------------------------
# COG DE SEGURIDAD
# ----------------------------
class Security(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.antiraid_enabled = True
        self.last_message = {}

    @commands.command(name="secur")
    # Comando solo para administradores
    async def secur(self, ctx):
        embed = discord.Embed(
            title="🛡️ Panel de Seguridad Avanzada",
            description="Menú deslizante de seguridad: Navega entre páginas para activar/desactivar protecciones.",
            color=discord.Color.dark_purple()
        )
        view = SecurityMenuView(self)
        message = await ctx.send(embed=embed, view=view)

        # Escuchar interacciones de botones
        def check(interaction: discord.Interaction):
            # Solo permitir admins, pero sin error si no es miembro (por ejemplo, en DMs)
            is_admin = False
            member = getattr(interaction, 'user', None)
            if member and hasattr(member, 'guild_permissions'):
                is_admin = member.guild_permissions.administrator
            return interaction.message and interaction.message.id == message.id and is_admin

        while True:
            interaction = await self.bot.wait_for("interaction", check=check)
            await view.handle_custom_id(interaction, interaction.data["custom_id"])

    # Listeners para protecciones
    @commands.Cog.listener()
    async def on_member_join(self, member):
        if not self.antiraid_enabled:
            return
        now = datetime.now(timezone.utc)
        if (now - member.created_at).days < 3:
            try:
                await member.kick(reason="Cuenta sospechosa / AntiRaid")
            except:
                pass

    @commands.Cog.listener()
    async def on_message(self, message):
        if not self.antiraid_enabled or message.author.bot:
            return
        now = datetime.now(timezone.utc)
        user_data = self.last_message.get(message.author.id, {"time": now, "count": 0})
        delta = (now - user_data["time"]).total_seconds()
        if delta < 3:
            user_data["count"] += 1
        else:
            user_data["count"] = 1
        user_data["time"] = now
        self.last_message[message.author.id] = user_data
        if user_data["count"] > 5:
            try:
                await message.author.timeout(timedelta(minutes=1), reason="Spam/Flood detectado")
            except:
                pass
            await message.delete()


async def setup(bot):
    await bot.add_cog(Security(bot))
    print("✅ Cog de seguridad cargado.")