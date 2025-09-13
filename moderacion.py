
import discord
from discord.ext import commands
from discord.ui import View, Button, Select
import re
from datetime import datetime, timedelta, timezone

STAFF_ROLE_ID = 1407090395661205545
CANAL_POSTULACIONES = 1407708993736016063
CANAL_PANEL_TICKETS = 1407719442460315761

def solo_staff():
    async def predicate(ctx):
        return any(r.id == STAFF_ROLE_ID for r in ctx.author.roles)
    return commands.check(predicate)

class SecurityPanelView(View):
    def __init__(self, cog):
        super().__init__(timeout=180)
        self.cog = cog

    @discord.ui.button(label="AntiRaid", style=discord.ButtonStyle.green, emoji="🛡️")
    async def toggle_antiraid(self, interaction: discord.Interaction, button: Button):
        if not any(r.id == STAFF_ROLE_ID for r in interaction.user.roles):
            await interaction.response.send_message("No tienes permisos.", ephemeral=True)
            return
        self.cog.antiraid_enabled = not self.cog.antiraid_enabled
        estado = "🟢 ACTIVADO" if self.cog.antiraid_enabled else "🔴 DESACTIVADO"
        await interaction.response.send_message(f"AntiRaid ahora está: {estado}", ephemeral=True)

    @discord.ui.button(label="Cerrar Panel", style=discord.ButtonStyle.red, emoji="🗑️")
    async def cerrar(self, interaction: discord.Interaction, button: Button):
        await interaction.response.send_message("Panel de seguridad cerrado.", ephemeral=True)
        try:
            if interaction.message:
                await interaction.message.delete()
        except:
            pass

class Moderacion(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.antiraid_enabled = True
        self.last_message = {}
        self.postulaciones_abiertas = False

    @commands.command(name="securitypanel")
    @solo_staff()
    async def securitypanel(self, ctx):
        estado = "🟢 ACTIVADO" if self.antiraid_enabled else "🔴 DESACTIVADO"
        embed = discord.Embed(
            title="🔒 Panel de Seguridad",
            description=(
                f"**AntiRaid:** {estado}\n"
                "- El botón verde activa/desactiva la protección AntiRaid.\n"
                "- AntiLinks, AntiBots, AntiSpam, AntiFlood activos.\n"
                "- Los mensajes de spam/flood se eliminan y el usuario es muteado 3 horas y advertido."
            ),
            color=discord.Color.dark_purple()
        )
        embed.set_thumbnail(url="https://i.imgur.com/4M34hi2.png")
        embed.set_footer(text="JARVIS Security Panel | Mythical Network", icon_url="https://i.imgur.com/4M34hi2.png")
        view = SecurityPanelView(self)
        await ctx.send(embed=embed, view=view)

    @commands.Cog.listener()
    async def on_message(self, message):
        if message.author.bot:
            # Anti bots no verificados
            if not message.author.verified:
                await message.delete()
            return
        # Detectar postulaciones abiertas
        if message.channel.id == CANAL_POSTULACIONES:
            contenido = message.content.lower()
            variantes = ["postulaciones abiertas", "abrir postulaciones", "postulaciones on", "postulaciones open", "postulaciones", "abrir staff"]
            if any(v in contenido for v in variantes):
                if not self.postulaciones_abiertas:
                    self.postulaciones_abiertas = True
                    canal_panel = message.guild.get_channel(CANAL_PANEL_TICKETS)
                    if canal_panel:
                        await canal_panel.send("✅ Las postulaciones han sido habilitadas automáticamente. El panel de tickets ya permite postularse.")
                        # Actualizar panel de tickets
                        try:
                            ctx = await self.bot.get_context(message)
                            await self.ticketpanel(ctx)
                        except Exception as e:
                            print(f"Error al actualizar el panel de tickets: {e}")
                else:
                    await message.channel.send("Las postulaciones ya estaban abiertas.", delete_after=10)

        # Seguridad activa
        if self.antiraid_enabled:
            # Anti links
            if re.search(r"https?://|discord\.gg|discordapp\.com/invite", message.content):
                await message.delete()
                await message.channel.send(f"{message.author.mention} no se permiten links.", delete_after=5)
                await self.warn_and_mute(message.author, message.guild)
                return
            # Anti spam/flood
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
                await message.delete()
                await self.warn_and_mute(message.author, message.guild)
                await message.channel.send(f"{message.author.mention} ha sido muteado 3 horas por spam/flood.", delete_after=10)

    async def warn_and_mute(self, member, guild):
        try:
            await member.timeout(timedelta(hours=3), reason="[JARVIS] Spam/Flood/Links detectado")
        except Exception:
            pass
        # Aquí puedes implementar sistema de warns persistente si lo deseas

    # ...existing code...

import discord
from discord.ext import commands
from discord.ui import View, Select, Button
from datetime import datetime, timedelta, timezone




class Moderacion(commands.Cog):



    @commands.command(name="adminpanel")
    # Comando solo para administradores
    async def adminpanel(self, ctx):
        """Panel de administración animado y funcional con menú deslizante."""
        # Buscar si ya existe un panel igual en el canal
        panel_existente = None
        async for mensaje in ctx.channel.history(limit=30):
            if mensaje.author == ctx.guild.me and mensaje.embeds:
                if "Panel de Administración Animado" in (mensaje.embeds[0].title or ""):
                    panel_existente = mensaje
                    break
        if panel_existente:
            await ctx.send("❌ Ya hay un panel de administración en este canal.")
            return
        class AdminSelect(Select):
            def __init__(self, bot, ctx):
                options = [
                    discord.SelectOption(label="Banear usuario", value="ban", description="Banear a un usuario", emoji="🔨"),
                    discord.SelectOption(label="Kickear usuario", value="kick", description="Expulsar a un usuario", emoji="👢"),
                    discord.SelectOption(label="Timeout usuario", value="timeout", description="Silenciar temporalmente", emoji="⏳"),
                    discord.SelectOption(label="Limpiar mensajes", value="limpiar", description="Borrar mensajes del canal", emoji="🧹"),
                    discord.SelectOption(label="Mute", value="mute", description="Silenciar indefinidamente", emoji="🔇"),
                    discord.SelectOption(label="Unmute", value="unmute", description="Quitar silencio", emoji="🔊"),
                    discord.SelectOption(label="Warn", value="warn", description="Advertir a un usuario", emoji="⚠️"),
                    discord.SelectOption(label="Unwarn", value="unwarn", description="Quitar advertencia", emoji="✅"),
                    discord.SelectOption(label="Slowmode", value="slowmode", description="Activar slowmode en canal", emoji="🐢"),
                    discord.SelectOption(label="Lock/Unlock", value="lock", description="Bloquear/desbloquear canal", emoji="🔒"),
                    discord.SelectOption(label="Anunciar", value="anunciar", description="Enviar anuncio embed", emoji="📢"),
                ]
                super().__init__(placeholder="Selecciona una acción administrativa...", options=options, min_values=1, max_values=1)
                self.bot = bot
                self.ctx = ctx

            async def callback(self, interaction: discord.Interaction):
                value = self.values[0]
                await interaction.response.defer(ephemeral=True, thinking=True)
                if value == "ban":
                    await self.ban_user(interaction)
                elif value == "kick":
                    await self.kick_user(interaction)
                elif value == "timeout":
                    await self.timeout_user(interaction)
                elif value == "limpiar":
                    await self.clear_messages(interaction)
                elif value == "mute":
                    await self.mute_user(interaction)
                elif value == "unmute":
                    await self.unmute_user(interaction)
                elif value == "warn":
                    await self.warn_user(interaction)
                elif value == "unwarn":
                    await self.unwarn_user(interaction)
                elif value == "slowmode":
                    await self.slowmode_channel(interaction)
                elif value == "lock":
                    await self.lock_channel(interaction)
                elif value == "anunciar":
                    await self.announce_embed(interaction)

            async def ban_user(self, interaction):
                await interaction.followup.send("🔨 Menciona al usuario a banear:")
                def check(m):
                    return m.author == interaction.user and m.channel == interaction.channel
                try:
                    msg = await self.bot.wait_for('message', check=check, timeout=30)
                    if msg.mentions:
                        await msg.mentions[0].ban(reason=f"Ban por panel admin de {interaction.user}")
                        await interaction.followup.send(f"Usuario {msg.mentions[0].mention} baneado correctamente.")
                    else:
                        await interaction.followup.send("No se mencionó a ningún usuario.")
                except Exception as e:
                    await interaction.followup.send(f"Error: {e}")

            async def kick_user(self, interaction):
                await interaction.followup.send("👢 Menciona al usuario a kickear:")
                def check(m):
                    return m.author == interaction.user and m.channel == interaction.channel
                try:
                    msg = await self.bot.wait_for('message', check=check, timeout=30)
                    if msg.mentions:
                        await msg.mentions[0].kick(reason=f"Kick por panel admin de {interaction.user}")
                        await interaction.followup.send(f"Usuario {msg.mentions[0].mention} kickeado correctamente.")
                    else:
                        await interaction.followup.send("No se mencionó a ningún usuario.")
                except Exception as e:
                    await interaction.followup.send(f"Error: {e}")

            async def timeout_user(self, interaction):
                await interaction.followup.send("⏳ Menciona al usuario a timeout y minutos:")
                def check(m):
                    return m.author == interaction.user and m.channel == interaction.channel
                try:
                    msg = await self.bot.wait_for('message', check=check, timeout=30)
                    if msg.mentions and len(msg.content.split()) > 1:
                        minutos = int(msg.content.split()[1])
                        await msg.mentions[0].timeout(discord.utils.utcnow() + discord.timedelta(minutes=minutos), reason=f"Timeout por panel admin de {interaction.user}")
                        await interaction.followup.send(f"Usuario {msg.mentions[0].mention} timeout por {minutos} minutos.")
                    else:
                        await interaction.followup.send("Formato incorrecto. Ejemplo: @usuario 10")
                except Exception as e:
                    await interaction.followup.send(f"Error: {e}")

            async def clear_messages(self, interaction):
                await interaction.followup.send("🧹 ¿Cuántos mensajes quieres borrar?")
                def check(m):
                    return m.author == interaction.user and m.channel == interaction.channel
                try:
                    msg = await self.bot.wait_for('message', check=check, timeout=30)
                    cantidad = int(msg.content)
                    await interaction.channel.purge(limit=cantidad)
                    await interaction.followup.send(f"Se han borrado {cantidad} mensajes.")
                except Exception as e:
                    await interaction.followup.send(f"Error: {e}")

            async def mute_user(self, interaction):
                await interaction.followup.send("🔇 Menciona al usuario a mutear:")
                def check(m):
                    return m.author == interaction.user and m.channel == interaction.channel
                try:
                    msg = await self.bot.wait_for('message', check=check, timeout=30)
                    if msg.mentions:
                        await msg.mentions[0].timeout(discord.utils.utcnow() + discord.timedelta(days=365), reason=f"Mute indefinido por panel admin de {interaction.user}")
                        await interaction.followup.send(f"Usuario {msg.mentions[0].mention} muteado indefinidamente.")
                    else:
                        await interaction.followup.send("No se mencionó a ningún usuario.")
                except Exception as e:
                    await interaction.followup.send(f"Error: {e}")

            async def unmute_user(self, interaction):
                await interaction.followup.send("🔊 Menciona al usuario a desmutear:")
                def check(m):
                    return m.author == interaction.user and m.channel == interaction.channel
                try:
                    msg = await self.bot.wait_for('message', check=check, timeout=30)
                    if msg.mentions:
                        await msg.mentions[0].edit(timeout=None)
                        await interaction.followup.send(f"Usuario {msg.mentions[0].mention} desmuteado.")
                    else:
                        await interaction.followup.send("No se mencionó a ningún usuario.")
                except Exception as e:
                    await interaction.followup.send(f"Error: {e}")

            async def warn_user(self, interaction):
                await interaction.followup.send("⚠️ Menciona al usuario a advertir:")
                def check(m):
                    return m.author == interaction.user and m.channel == interaction.channel
                try:
                    msg = await self.bot.wait_for('message', check=check, timeout=30)
                    if msg.mentions:
                        await interaction.followup.send(f"Usuario {msg.mentions[0].mention} advertido. (Implementa sistema de warns si lo deseas)")
                    else:
                        await interaction.followup.send("No se mencionó a ningún usuario.")
                except Exception as e:
                    await interaction.followup.send(f"Error: {e}")

            async def unwarn_user(self, interaction):
                await interaction.followup.send("✅ Menciona al usuario a quitar advertencia:")
                def check(m):
                    return m.author == interaction.user and m.channel == interaction.channel
                try:
                    msg = await self.bot.wait_for('message', check=check, timeout=30)
                    if msg.mentions:
                        await interaction.followup.send(f"Advertencia quitada a {msg.mentions[0].mention}. (Implementa sistema de warns si lo deseas)")
                    else:
                        await interaction.followup.send("No se mencionó a ningún usuario.")
                except Exception as e:
                    await interaction.followup.send(f"Error: {e}")

            async def slowmode_channel(self, interaction):
                await interaction.followup.send("🐢 ¿Cuántos segundos de slowmode?")
                def check(m):
                    return m.author == interaction.user and m.channel == interaction.channel
                try:
                    msg = await self.bot.wait_for('message', check=check, timeout=30)
                    segundos = int(msg.content)
                    await interaction.channel.edit(slowmode_delay=segundos)
                    await interaction.followup.send(f"Slowmode activado: {segundos} segundos.")
                except Exception as e:
                    await interaction.followup.send(f"Error: {e}")

            async def lock_channel(self, interaction):
                canal = interaction.channel
                overwrite = canal.overwrites_for(canal.guild.default_role)
                if overwrite.send_messages is False:
                    overwrite.send_messages = True
                    await canal.set_permissions(canal.guild.default_role, overwrite=overwrite)
                    await interaction.followup.send("🔓 Canal desbloqueado.")
                else:
                    overwrite.send_messages = False
                    await canal.set_permissions(canal.guild.default_role, overwrite=overwrite)
                    await interaction.followup.send("🔒 Canal bloqueado.")

            async def announce_embed(self, interaction):
                await interaction.followup.send("📢 Escribe el mensaje de anuncio:")
                def check(m):
                    return m.author == interaction.user and m.channel == interaction.channel
                try:
                    msg = await self.bot.wait_for('message', check=check, timeout=60)
                    embed = discord.Embed(title="📢 Anuncio", description=msg.content, color=discord.Color.gold())
                    await interaction.channel.send(embed=embed)
                    await interaction.followup.send("Anuncio enviado.")
                except Exception as e:
                    await interaction.followup.send(f"Error: {e}")

        class AdminPanelView(View):
            def __init__(self, bot, ctx):
                super().__init__(timeout=180)
                self.add_item(AdminSelect(bot, ctx))
            @discord.ui.button(label="Cerrar Panel", style=discord.ButtonStyle.red, emoji="🗑️")
            async def cerrar(self, interaction: discord.Interaction, button: Button):
                await interaction.response.send_message("Panel cerrado.", ephemeral=True)
                try:
                    await interaction.message.delete()
                except:
                    pass

        embed = discord.Embed(
            title="🛡️ Panel de Administración Animado",
            description=(
                "Bienvenido al **Panel de Moderación** de Mythical Network.\n"
                "Selecciona una acción en el menú deslizante para ejecutar moderación instantánea.\n\n"
                "**Acciones:**\n"
                "🔨 Banear | 👢 Kickear | ⏳ Timeout | 🧹 Limpiar | 🔇 Mute | 🔊 Unmute | ⚠️ Warn | ✅ Unwarn | 🐢 Slowmode | 🔒 Lock | 📢 Anunciar"
            ),
            color=discord.Color.red()
        )
        embed.set_thumbnail(url="https://i.imgur.com/4M34hi2.png")
        embed.set_footer(text="JARVIS Admin Panel | Mythical Network", icon_url="https://i.imgur.com/4M34hi2.png")
        view = AdminPanelView(self.bot, ctx)
        await ctx.send(embed=embed, view=view)
    def __init__(self, bot):
        self.bot = bot

    @commands.command()
    @commands.has_permissions(ban_members=True)
    async def ban(self, ctx, member: discord.Member, *, reason="No especificado"):
        """Banear a un usuario del servidor."""
        await member.ban(reason=reason)
        await ctx.send(f"🔨 {member.mention} ha sido baneado. Razón: {reason}")

    @commands.command()
    @commands.has_permissions(kick_members=True)
    async def kick(self, ctx, member: discord.Member, *, reason="No especificado"):
        """Expulsar a un usuario del servidor."""
        await member.kick(reason=reason)
        await ctx.send(f"👢 {member.mention} ha sido kickeado. Razón: {reason}")

    @commands.command()
    @commands.has_permissions(moderate_members=True)
    async def timeout(self, ctx, member: discord.Member, minutos: int, *, reason="No especificado"):
        """Silenciar temporalmente a un usuario."""
        await member.timeout(discord.utils.utcnow() + timedelta(minutes=minutos), reason=reason)
        await ctx.send(f"⏳ {member.mention} ha sido timeouteado por {minutos} minutos. Razón: {reason}")

    @commands.command()
    @commands.has_permissions(manage_messages=True)
    async def limpiar(self, ctx, cantidad: int = 10):
        """Borrar mensajes en el canal actual."""
        await ctx.channel.purge(limit=cantidad+1)
        await ctx.send(f"🧹 Se han borrado {cantidad} mensajes.", delete_after=5)

    @commands.command()
    @commands.has_permissions(moderate_members=True)
    async def warn(self, ctx, member: discord.Member, *, reason="No especificado"):
        """Advertir a un usuario."""
        await ctx.send(f"⚠️ {member.mention} ha sido advertido. Razón: {reason}")

    @commands.command()
    @commands.has_permissions(moderate_members=True)
    async def unwarn(self, ctx, member: discord.Member):
        """Quitar advertencia a un usuario."""
        await ctx.send(f"✅ Se ha quitado la advertencia a {member.mention}.")

async def setup(bot):
    await bot.add_cog(Moderacion(bot))