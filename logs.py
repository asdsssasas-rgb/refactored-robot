import discord
from discord.ext import commands, tasks
from datetime import datetime
from files import embeds  # Import correcto del módulo
import asyncio

class FuturisticLogs(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.logs_channel = None
        # Contadores de actividad
        self.stats = {
            "deleted": 0,
            "edited": 0,
            "roles_added": 0,
            "roles_removed": 0,
            "members_left": 0
        }
        self.update_bar.start()  # Tarea para actualizar la barra de progreso

    # -------------------
    # Comando para establecer canal de logs
    # -------------------
    @commands.command(name="setlog")
    @commands.has_permissions(administrator=True)
    async def setlog(self, ctx, *, canal: str):
        canal_obj = None
        # Mención: #canal
        if canal.startswith("<#") and canal.endswith(">"):
            canal_id = int(canal[2:-1])
            canal_obj = ctx.guild.get_channel(canal_id)
        # ID
        elif canal.isdigit():
            canal_obj = ctx.guild.get_channel(int(canal))
        # Nombre
        else:
            canal_obj = discord.utils.get(ctx.guild.text_channels, name=canal)
        if not canal_obj:
            await ctx.send("❌ Canal inválido. Usa !setlog #canal, !setlog canal_id o !setlog nombre_del_canal")
            return
        perms = canal_obj.permissions_for(ctx.guild.me)
        if not perms.send_messages:
            await ctx.send("❌ El bot no tiene permisos para enviar mensajes en ese canal.")
            return
        self.logs_channel = canal_obj
        embed = discord.Embed(
            title=":information_source: Canal de logs establecido",
            description=f"✅ Canal de logs: {canal_obj.mention}\n🛰 Sistema Futurista de Información | J.A.R.V.I.S X",
            color=0x00ffe7
        )
        embed.add_field(name="Progreso", value=self._barra_progreso(), inline=False)
        embed.set_footer(text="Sistema Futurista de Información | J.A.R.V.I.S X")
        await ctx.send(embed=embed)

    # -------------------
    # Barra de progreso dinámica
    # -------------------
    def _barra_progreso(self):
        total = sum(self.stats.values())
        porcentaje = min(int(total / 50 * 100), 100)  # 50 eventos = 100%
        bloques = int(porcentaje / 10)
        barra = "█" * bloques + "░" * (10 - bloques)
        return f"{barra} {porcentaje}%"

    @tasks.loop(seconds=30)
    async def update_bar(self):
        """Actualiza la barra de progreso cada 30s."""
        if not self.logs_channel:
            return
        embed = discord.Embed(
            title="🛰 Actividad de Logs | J.A.R.V.I.S X",
            description=(
                f"🗑️ Mensajes eliminados: {self.stats['deleted']}\n"
                f"✏️ Mensajes editados: {self.stats['edited']}\n"
                f"➕ Roles añadidos: {self.stats['roles_added']}\n"
                f"➖ Roles eliminados: {self.stats['roles_removed']}\n"
                f"🚪 Miembros que se fueron: {self.stats['members_left']}\n"
            ),
            color=0x00ffe7
        )
        embed.add_field(name="Progreso de actividad", value=self._barra_progreso(), inline=False)
        embed.set_footer(text="Sistema Futurista de Información | J.A.R.V.I.S X")
        try:
            await self.logs_channel.send(embed=embed)
            # Acción automática al llegar al 100%
            total = sum(self.stats.values())
            if total >= 50:
                for i in range(5, 0, -1):
                    await self.logs_channel.send(f"Depurando chat en {i}...")
                    await asyncio.sleep(1)
                canales_ids = [1407389085185740852, 1407389035374186542]
                for canal_id in canales_ids:
                    canal = self.bot.get_channel(canal_id)
                    if canal:
                        async for msg in canal.history(limit=100):
                            try:
                                await msg.delete()
                            except:
                                pass
                # Reiniciar stats
                for k in self.stats:
                    self.stats[k] = 0
        except:
            pass

    # -------------------
    # Eventos
    # -------------------
    @commands.Cog.listener()
    async def on_message_delete(self, message):
        if message.author.bot or not self.logs_channel:
            return
        self.stats['deleted'] += 1
        embed = embeds.embedInformation(
            f"🗑️ **Mensaje eliminado**\n"
            f"**Autor:** {message.author.mention}\n"
            f"**Contenido:** {message.content}\n"
            f"**Canal:** {message.channel.mention}\n"
            f"**Fecha:** {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')}"
        )
        await self.logs_channel.send(embed=embed)

    @commands.Cog.listener()
    async def on_message_edit(self, before, after):
        if before.author.bot or before.content == after.content or not self.logs_channel:
            return
        self.stats['edited'] += 1
        embed = embeds.embedInformation(
            f"✏️ **Mensaje editado**\n"
            f"**Autor:** {before.author.mention}\n"
            f"**Antes:** {before.content}\n"
            f"**Después:** {after.content}\n"
            f"**Canal:** {before.channel.mention}\n"
            f"**Fecha:** {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')}"
        )
        await self.logs_channel.send(embed=embed)

    @commands.Cog.listener()
    async def on_member_remove(self, member):
        if not self.logs_channel:
            return
        self.stats['members_left'] += 1
        embed = embeds.embedAdvertencia(
            0xff0000,
            member.mention,
            "El usuario ha abandonado o fue expulsado del servidor."
        )
        await self.logs_channel.send(embed=embed)

    @commands.Cog.listener()
    async def on_member_update(self, before, after):
        if not self.logs_channel:
            return
        added = set(after.roles) - set(before.roles)
        removed = set(before.roles) - set(after.roles)
        if added:
            self.stats['roles_added'] += len(added)
            embed = embeds.embedInformation(
                f"➕ Roles añadidos a {after.mention}: {', '.join(r.name for r in added)}\n"
                f"**Fecha:** {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')}"
            )
            await self.logs_channel.send(embed=embed)
        if removed:
            self.stats['roles_removed'] += len(removed)
            embed = embeds.embedInformation(
                f"➖ Roles eliminados de {after.mention}: {', '.join(r.name for r in removed)}\n"
                f"**Fecha:** {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')}"
            )
            await self.logs_channel.send(embed=embed)

    @commands.Cog.listener()
    async def on_message(self, message):
        if message.author.bot or not self.logs_channel:
            return
        # Lista de insultos mal escritos (puedes ampliar)
        insultos = ["puto", "puta", "gilipollas", "tonto", "idiota", "imbecil", "cabron", "pendejo", "boludo", "estupido"]
        encontrados = [i for i in insultos if i in message.content.lower()]
        if encontrados:
            embed = embeds.embedAdvertencia(
                0xffa500,
                message.author.mention,
                f"Insulto detectado: {', '.join(encontrados)}\nMensaje: {message.content}\nCanal: {message.channel.mention}\nFecha: {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')}"
            )
            await self.logs_channel.send(embed=embed)

# -------------------
# Setup del cog
# -------------------
async def setup(bot):
    await bot.add_cog(FuturisticLogs(bot))
