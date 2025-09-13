# Emojis personalizados y constantes
emoji1 = "<:soporte_general:1329959128235245639>"
emoji2 = "<:reportes:1329959101966323852>"
emoji3 = "<:apelaciones:1329960929038696448>"
emoji4 = "<:equipo_developer:1329958908470759527>"
emoji5 = "<:equipo_staff:1329959119284604960>"
emoji6 = "<:equipo_otros:1329959133465677824>"
ID_DEL_ROL_SOPORTE = 1323075471713374219

import discord
from discord.ext import commands
from discord.ui import View, Button, Modal, TextInput, Select
import sqlite3
import random
import os
import asyncio

DB_PATH = os.path.join(os.path.dirname(__file__), "../data/jarvis.db")


# ----------------------------
# MODAL PARA EDITAR PERFIL
# ----------------------------
class EditProfileModal(Modal, title="Editar Perfil de Niveles"):
    apodo = TextInput(label="Nuevo apodo (opcional)", required=False, max_length=32)
    color = TextInput(label="Color de perfil (hex, opcional)", placeholder="#00ffe7", required=False, max_length=7)

    def __init__(self, cog, user_id):
        super().__init__()
        self.cog = cog
        self.user_id = user_id

    async def on_submit(self, interaction: discord.Interaction):
        apodo = self.apodo.value.strip()
        color = self.color.value.strip() if self.color.value else None
        self.cog.set_profile(self.user_id, apodo, color)
        await interaction.response.send_message("✅ Perfil actualizado.", ephemeral=True)

# ----------------------------
# SELECT DEL PANEL PRINCIPAL
# ----------------------------
class LevelsMainSelect(Select):
    def __init__(self, cog, user_id):
        self.cog = cog
        self.user_id = user_id
        options = [
            discord.SelectOption(label="Ver mi perfil", description="Muestra tu nivel, XP y ranking", emoji="👤"),
            discord.SelectOption(label="Editar perfil", description="Cambia apodo o color de tu perfil", emoji="✏️"),
            discord.SelectOption(label="Ver ranking global", description="Top 10 de niveles", emoji="🏆"),
            discord.SelectOption(label="Ver mi historial", description="Historial de subidas de nivel", emoji="📈"),
            discord.SelectOption(label="Reclamar recompensas", description="Reclama premios por nivel", emoji="🎁"),
        ]
        super().__init__(placeholder="Selecciona una opción...", min_values=1, max_values=1, options=options)

    async def callback(self, interaction: discord.Interaction):
        opcion = self.values[0]
        if opcion == "Ver mi perfil":
            await self.cog.send_profile(interaction, self.user_id)
        elif opcion == "Editar perfil":
            await interaction.response.send_modal(EditProfileModal(self.cog, self.user_id))
        elif opcion == "Ver ranking global":
            await self.cog.top_ranking(interaction)
        elif opcion == "Ver mi historial":
            await self.cog.send_history(interaction, self.user_id)
        elif opcion == "Reclamar recompensas":
            await self.cog.claim_rewards(interaction, self.user_id)

# ----------------------------
# VIEW DEL PANEL PRINCIPAL
# ----------------------------
class LevelsMainView(View):
    def __init__(self, cog, user_id):
        super().__init__(timeout=None)
        self.add_item(LevelsMainSelect(cog, user_id))
        self.cog = cog

    @discord.ui.button(label="Cerrar Panel", style=discord.ButtonStyle.red, emoji="🗑️")
    async def cerrar(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_message("Panel cerrado.", ephemeral=True)
        try:
            if interaction.message:
                await interaction.message.delete()
        except:
            pass


# ----------------------------
# VIEW DEL PANEL ADMIN
# ----------------------------
class LevelsAdminView(View):
    def __init__(self, cog):
        super().__init__(timeout=None)
        self.cog = cog
        self.add_item(LevelsAdminSelect(cog))

    @discord.ui.button(label="Cerrar Panel", style=discord.ButtonStyle.red, emoji="🗑️")
    async def cerrar(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_message("Panel cerrado.", ephemeral=True)
        try:
            if interaction.message:
                await interaction.message.delete()
        except:
            pass

# ----------------------------
# SELECT DEL PANEL ADMIN
# ----------------------------
class LevelsAdminSelect(Select):
    def __init__(self, cog):
        self.cog = cog
        options = [
            discord.SelectOption(label="Configurar canal de niveles", description="Establecer canal para mensajes de nivel", emoji="📣"),
            discord.SelectOption(label="Activar/Desactivar XP", description="Habilitar o deshabilitar ganancias de XP", emoji="⚡"),
            discord.SelectOption(label="Resetear datos de usuario", description="Borrar XP y nivel de un usuario", emoji="🗑️"),
        ]
        super().__init__(placeholder="Selecciona una opción de admin...", min_values=1, max_values=1, options=options)

    async def callback(self, interaction: discord.Interaction):
        opcion = self.values[0]
        if opcion == "Configurar canal de niveles":
            await interaction.response.send_message("Menciona el canal donde se enviarán los mensajes de niveles:", ephemeral=True)
            def check(m):
                return m.author.id == interaction.user.id and m.channel == interaction.channel
            try:
                msg = await self.cog.bot.wait_for('message', check=check, timeout=60)
                if msg.channel_mentions:
                    self.cog.canal_niveles_id = msg.channel_mentions[0].id
                    await interaction.followup.send(f"✅ Canal de niveles configurado: {msg.channel_mentions[0].mention}", ephemeral=True)
                else:
                    await interaction.followup.send("❌ No se mencionó ningún canal válido.", ephemeral=True)
            except asyncio.TimeoutError:
                await interaction.followup.send("⏰ Tiempo de espera agotado.", ephemeral=True)
        elif opcion == "Activar/Desactivar XP":
            self.cog.xp_enabled = not getattr(self.cog, "xp_enabled", True)
            estado = "🟢 ACTIVADO" if self.cog.xp_enabled else "🔴 DESACTIVADO"
            await interaction.response.send_message(f"Ganancia de XP {estado}", ephemeral=True)
        elif opcion == "Resetear datos de usuario":
            await interaction.response.send_message("Menciona al usuario a resetear:", ephemeral=True)
            def check(m):
                return m.author.id == interaction.user.id and m.channel == interaction.channel and m.mentions
            try:
                msg = await self.cog.bot.wait_for('message', check=check, timeout=60)
                user = msg.mentions[0]
                conn = sqlite3.connect(DB_PATH)
                c = conn.cursor()
                c.execute("DELETE FROM levels WHERE user_id=?", (str(user.id),))
                conn.commit()
                conn.close()
                await interaction.followup.send(f"✅ Datos de {user.mention} reseteados.", ephemeral=True)
            except asyncio.TimeoutError:
                await interaction.followup.send("⏰ Tiempo de espera agotado.", ephemeral=True)

# ----------------------------
# COG DE NIVELES
# ----------------------------
class Niveles(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.canal_niveles_id = None
        self.cooldowns = {}
        self.xp_enabled = True
        self._create_table()
        # --- AUTOFIX: Migración automática de la base de datos para columna total_xp ---
        self.DB_PATH = os.path.join(os.path.dirname(__file__), '../data/jarvis.db')
        self.ensure_total_xp_column()

    def ensure_total_xp_column(self):
        conn = sqlite3.connect(self.DB_PATH)
        c = conn.cursor()
        c.execute("PRAGMA table_info(levels)")
        columns = [col[1] for col in c.fetchall()]
        if "total_xp" not in columns:
            c.execute("ALTER TABLE levels ADD COLUMN total_xp INTEGER DEFAULT 0;")
            conn.commit()
        conn.close()

    def _create_table(self):
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        c.execute("""
            CREATE TABLE IF NOT EXISTS levels (
                user_id TEXT PRIMARY KEY,
                xp INTEGER NOT NULL,
                total_xp INTEGER NOT NULL,
                level INTEGER NOT NULL
            )
        """)
        conn.commit()
        conn.close()

    # ----------------------------
    # PANEL DE ADMINISTRACIÓN DE NIVELES
    # ----------------------------
    @commands.command(name="lev")
    # Comando disponible para todos los usuarios
    async def lev(self, ctx):
        if not ctx.guild or not isinstance(ctx.channel, discord.TextChannel):
            await ctx.send("❌ Este comando solo funciona en servidores.")
            return
        # Buscar si ya existe un panel igual en el canal
        panel_existente = None
        async for mensaje in ctx.channel.history(limit=30):
            if mensaje.author == ctx.guild.me and mensaje.embeds:
                if "Panel Futurista de Niveles" in (mensaje.embeds[0].title or ""):
                    panel_existente = mensaje
                    break
        if panel_existente:
            await ctx.send("❌ Ya hay un panel de niveles en este canal.")
            return
        class NivelesModal(discord.ui.Modal, title="Configurar Sistema de Niveles Futurista"):
            canal = discord.ui.TextInput(label="ID del canal de niveles", placeholder="Ejemplo: 123456789012345678", required=True, max_length=25)
            xp_enabled = discord.ui.TextInput(label="XP activado (si/no)", placeholder="si/no", required=True, max_length=3)
            def __init__(self, cog):
                super().__init__()
                self.cog = cog
            async def on_submit(self, interaction: discord.Interaction):
                try:
                    canal_id = int(self.canal.value)
                    canal = interaction.guild.get_channel(canal_id)
                    if not canal:
                        await interaction.response.send_message("❌ Canal inválido.", ephemeral=True)
                        return
                    self.cog.canal_niveles_id = canal_id
                    self.cog.xp_enabled = self.xp_enabled.value.lower() == "si"
                    await interaction.response.send_message(f"✅ Sistema de niveles configurado en {canal.mention}. XP {'activado' if self.cog.xp_enabled else 'desactivado' }.", ephemeral=True)
                except Exception as e:
                    await interaction.response.send_message(f"❌ Error: {type(e).__name__}: {e}", ephemeral=True)
        class NivelesView(discord.ui.View):
            def __init__(self, cog):
                super().__init__(timeout=60)
                self.cog = cog
            @discord.ui.button(label="Configurar Niveles", style=discord.ButtonStyle.primary)
            async def setup_button(self, interaction: discord.Interaction, button: discord.ui.Button):
                await interaction.response.send_modal(NivelesModal(self.cog))
        embed = discord.Embed(
            title="⚡ Panel Futurista de Niveles",
            description="Configura el canal de niveles y activa/desactiva XP. El sistema es automático y la progresión es tecnológica.",
            color=0x00ffe7
        )
        await ctx.send(embed=embed, view=NivelesView(self))


    # ----------------------------
    # COMANDO PARA ABRIR PANEL DE USUARIO
    # ----------------------------
    @commands.command(name="perfil")
    async def perfil(self, ctx):
        """Abre el panel visual de tu perfil de niveles."""
        embed = discord.Embed(
            title="🌌 Panel de Niveles",
            description="Gestiona tu perfil, ranking, historial y recompensas desde este panel visual.",
            color=0x00ffe7
        )
        view = LevelsMainView(self, ctx.author.id)
        await ctx.send(embed=embed, view=view)


    # ----------------------------
    # RANKING GLOBAL Y PERSONAL
    # ----------------------------
    async def top_ranking(self, interaction: discord.Interaction):
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        c.execute("SELECT user_id, level, total_xp FROM levels ORDER BY total_xp DESC LIMIT 10")
        rows = c.fetchall()
        conn.close()

        desc = ""
        for i, row in enumerate(rows, start=1):
            user_id, lvl, total_xp = row
            user = interaction.guild.get_member(int(user_id)) if interaction.guild else None
            nombre = user.display_name if user else f"ID {user_id}"
            desc += f"**{i}. {nombre}** → 🌌 Nivel `{lvl}` | ⚡ `{total_xp} XP`\n"

        embed = discord.Embed(
            title="🏆 Ranking Global de Niveles",
            description=desc,
            color=0x00ffe7
        )
        embed.set_footer(text="Sistema de Niveles | J.A.R.V.I.S X")
        await interaction.response.send_message(embed=embed, ephemeral=True)

    async def send_profile(self, interaction, user_id):
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        c.execute("SELECT xp, total_xp, level FROM levels WHERE user_id=?", (str(user_id),))
        row = c.fetchone()
        conn.close()
        if not row:
            await interaction.response.send_message("No tienes datos de niveles aún.", ephemeral=True)
            return
        xp, total_xp, lvl = row
        apodo, color = self.get_profile(user_id)
        color_embed = int(color[1:], 16) if color and color.startswith('#') else 0x00ffe7
        embed = discord.Embed(
            title=f"👤 Perfil de Niveles",
            description=f"Apodo: **{apodo or interaction.user.display_name}**\nNivel: **{lvl}**\nXP: **{xp}**\nXP Total: **{total_xp}**",
            color=color_embed
        )
        embed.set_footer(text="Sistema de Niveles | J.A.R.V.I.S X")
        await interaction.response.send_message(embed=embed, ephemeral=True)

    def set_profile(self, user_id, apodo, color):
        # Guardar apodo y color en un archivo o base de datos aparte (simple ejemplo con archivo)
        path = os.path.join(os.path.dirname(__file__), "../data/perfiles.txt")
        lines = []
        found = False
        if os.path.exists(path):
            with open(path, 'r', encoding='utf-8') as f:
                for line in f:
                    uid, ap, col = line.strip().split('|')
                    if uid == str(user_id):
                        lines.append(f"{user_id}|{apodo or ap}|{color or col}\n")
                        found = True
                    else:
                        lines.append(line)
        if not found:
            lines.append(f"{user_id}|{apodo or ''}|{color or ''}\n")
        with open(path, 'w', encoding='utf-8') as f:
            f.writelines(lines)

    def get_profile(self, user_id):
        path = os.path.join(os.path.dirname(__file__), "../data/perfiles.txt")
        if os.path.exists(path):
            with open(path, 'r', encoding='utf-8') as f:
                for line in f:
                    uid, ap, col = line.strip().split('|')
                    if uid == str(user_id):
                        return ap, col
        return None, None

    async def send_history(self, interaction, user_id):
        # Ejemplo simple: historial de subidas de nivel (puedes mejorar el guardado)
        path = os.path.join(os.path.dirname(__file__), "../data/historial.txt")
        historial = []
        if os.path.exists(path):
            with open(path, 'r', encoding='utf-8') as f:
                for line in f:
                    uid, lvl, fecha = line.strip().split('|')
                    if uid == str(user_id):
                        historial.append((lvl, fecha))
        desc = '\n'.join([f"Nivel {lvl} - {fecha}" for lvl, fecha in historial]) or "Sin historial."
        embed = discord.Embed(
            title="📈 Historial de Subidas de Nivel",
            description=desc,
            color=0x00ffe7
        )
        await interaction.response.send_message(embed=embed, ephemeral=True)

    async def claim_rewards(self, interaction, user_id):
        # Ejemplo simple: recompensa por cada 5 niveles
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        c.execute("SELECT level FROM levels WHERE user_id=?", (str(user_id),))
        row = c.fetchone()
        conn.close()
        if not row:
            await interaction.response.send_message("No tienes niveles para reclamar.", ephemeral=True)
            return
        lvl = row[0]
        if lvl < 5:
            await interaction.response.send_message("Debes tener al menos nivel 5 para reclamar una recompensa.", ephemeral=True)
            return
        # Aquí podrías guardar en un archivo que ya reclamó
        await interaction.response.send_message(f"🎁 ¡Recompensa reclamada por nivel {lvl}! (demo)", ephemeral=True)

    # ----------------------------
    # LISTENER DE MENSAJES PARA XP
    # ----------------------------

    @commands.Cog.listener()
    async def on_message(self, message):
        if message.author.bot or not getattr(self, "xp_enabled", True):
            return
        # Cooldown anti-spam: 30s
        if message.author.id in self.cooldowns:
            if self.cooldowns[message.author.id] > asyncio.get_event_loop().time():
                return
        self.cooldowns[message.author.id] = asyncio.get_event_loop().time() + 30
        conn = sqlite3.connect(self.DB_PATH)
        c = conn.cursor()
        # Asegura que la columna total_xp existe antes de insertar
        c.execute("INSERT OR IGNORE INTO levels(user_id, xp, total_xp, level) VALUES (?, ?, ?, ?)", 
                  (str(message.author.id), 0, 0, 1))
        c.execute("SELECT xp, total_xp, level FROM levels WHERE user_id=?", (str(message.author.id),))
        row = c.fetchone()
        if row:
            xp, total_xp, lvl = row
            xp_gain = random.randint(10, 25)
            xp += xp_gain
            total_xp += xp_gain
            # Progresión tecnológica: cada nivel cuesta más
            xp_max = int(lvl * 200 + lvl**2 * 25)
            leveled_up = False
            if xp >= xp_max:
                lvl += 1
                xp = xp - xp_max
                leveled_up = True
            c.execute("UPDATE levels SET xp=?, total_xp=?, level=? WHERE user_id=?", 
                      (xp, total_xp, lvl, str(message.author.id)))
            conn.commit()
        conn.close()
        if row and leveled_up:
            path = os.path.join(os.path.dirname(__file__), "../data/historial.txt")
            with open(path, 'a', encoding='utf-8') as f:
                f.write(f"{message.author.id}|{lvl}|{discord.utils.utcnow().strftime('%Y-%m-%d %H:%M:%S')}\n")
            canal = self.bot.get_channel(self.canal_niveles_id) if hasattr(self, 'canal_niveles_id') and self.canal_niveles_id else message.channel
            await canal.send(
                embed=discord.Embed(
                    title="🚀 ¡Subiste de nivel!",
                    description=f"{message.author.mention} ha alcanzado el **nivel {lvl}** 🎉\nXP necesario para el siguiente nivel: `{int((lvl+1)*200 + (lvl+1)**2 * 25)}`",
                    color=0x00ffe7
                )
            )

async def setup(bot):
    await bot.add_cog(Niveles(bot))
