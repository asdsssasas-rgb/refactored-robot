import discord
from discord.ext import commands, tasks
from discord.ui import View, Button, Select
import asyncio

STAFF_ROLE_ID = 1414969930750627898  # Ajusta según tu servidor
TICKET_LOG_CHANNEL_ID = 1414969938002579579  # Ajusta según tu servidor

class Tickets(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.closing_timers = {}

    @commands.command(name="ticketpanel")
    async def ticketpanel(self, ctx):
        embed = discord.Embed(
            title="🎫 PANEL EXTREME HUD TICKETS",
            description="Selecciona el tipo de ticket que deseas abrir usando el menú desplegable:",
            color=0x00FFFF
        )
        embed.set_footer(text="Sistema avanzado de tickets | J.A.R.V.I.S")
        embed.set_image(url="https://cdn.dribbble.com/userupload/22006145/file/original-34b279d8bf633bf897347b7e768ccb80.gif")

        options = [
            discord.SelectOption(label="Soporte", description="Problemas técnicos o dudas", emoji="🛠️"),
            discord.SelectOption(label="Tienda", description="Compras o pagos en tienda", emoji="🛒"),
            discord.SelectOption(label="Reportes", description="Reportar usuarios o problemas", emoji="⚠️"),
            discord.SelectOption(label="Compras", description="Pedidos de productos", emoji="💰"),
            discord.SelectOption(label="Otro", description="Otros asuntos", emoji="❓"),
        ]

        select = Select(placeholder="Selecciona el tipo de ticket...", options=options)

        async def select_callback(interaction: discord.Interaction):
            tipo = select.values[0]
            await self.crear_ticket(interaction, tipo)

        select.callback = select_callback
        view = View(timeout=None)
        view.add_item(select)

        await ctx.send(embed=embed, view=view)

    async def crear_ticket(self, interaction, tipo, extra_content=None, is_modal=False):
        usuario = interaction.user
        guild = interaction.guild
        nombre_canal = f"{tipo}-{usuario.name}".lower().replace(" ", "-")

        existing = discord.utils.get(guild.text_channels, name=nombre_canal)
        if existing:
            await interaction.response.send_message(f"Ya tienes un ticket abierto: {existing.mention}", ephemeral=True)
            return

        overwrites = {
            guild.default_role: discord.PermissionOverwrite(read_messages=False),
            usuario: discord.PermissionOverwrite(read_messages=True, send_messages=True),
            guild.me: discord.PermissionOverwrite(read_messages=True, send_messages=True),
            discord.Object(id=STAFF_ROLE_ID): discord.PermissionOverwrite(read_messages=True, send_messages=True)
        }

        canal = await guild.create_text_channel(nombre_canal, overwrites=overwrites, reason=f"Ticket de {tipo}")

        embed_ticket = discord.Embed(
            title=f"🎫 Ticket de {tipo}",
            description=f"Ticket de **{tipo}** creado por {usuario.mention}.",
            color=discord.Color.cyan()
        )
        if extra_content:
            embed_ticket.description += f"\n\n{extra_content}"
        embed_ticket.add_field(name="💠 Estado", value="🟢 Abierto | Esperando atención del staff", inline=False)
        embed_ticket.add_field(name="📌 Acciones", value="Usa los botones abajo para gestionar este ticket", inline=False)

        view = self.crear_botones_ticket(canal, usuario)

        await canal.send(embed=embed_ticket, view=view)
        await interaction.response.send_message(f"✅ Tu ticket de **{tipo}** fue creado: {canal.mention}", ephemeral=True)

        log_channel = guild.get_channel(TICKET_LOG_CHANNEL_ID)
        if log_channel:
            try:
                await log_channel.send(f"🆕 Ticket de **{tipo}** creado por {usuario.mention} ({usuario.id}) -> {canal.mention}")
            except Exception:
                pass

    def crear_botones_ticket(self, canal, usuario):
        view = View(timeout=None)

        async def cerrar_cb(inter):
            if inter.channel != canal:
                await inter.response.send_message("Este botón no es para este canal.", ephemeral=True)
                return
            await inter.response.send_message("🔒 Ticket cerrado. Solo el staff puede verlo ahora.", ephemeral=True)
            await canal.set_permissions(usuario, read_messages=False)

        async def reabrir_cb(inter):
            await inter.response.send_message("♻️ Ticket reabierto.", ephemeral=True)
            await canal.set_permissions(usuario, read_messages=True)

        async def urgente_cb(inter):
            await canal.edit(topic="⚠️ Urgente")
            await canal.send("⚠️ Este ticket ha sido marcado como urgente.")
            await inter.response.defer()

        async def eliminar_cb(inter):
            if inter.user.guild_permissions.administrator or STAFF_ROLE_ID in [r.id for r in inter.user.roles]:
                await inter.response.send_message("🗑️ Eliminando ticket...", ephemeral=True)
                await canal.delete()
            else:
                await inter.response.send_message("❌ No tienes permisos para eliminar el ticket.", ephemeral=True)

        botones = [
            Button(label="🔒 Cerrar Ticket", style=discord.ButtonStyle.red, callback=cerrar_cb),
            Button(label="♻️ Reabrir Ticket", style=discord.ButtonStyle.green, callback=reabrir_cb),
            Button(label="⚠️ Marcar Urgente", style=discord.ButtonStyle.blurple, callback=urgente_cb),
            Button(label="🗑️ Eliminar Ticket", style=discord.ButtonStyle.gray, callback=eliminar_cb)
        ]

        for btn in botones:
            view.add_item(btn)

        return view

    @commands.command(name="fk")
    async def fk(self, ctx):
        canal = ctx.channel

        # Solo permitir en canales de tickets (ejemplo, nombre que contenga '-')
        if "-" not in canal.name:
            await ctx.send("❌ Este comando solo se puede usar dentro de un ticket.")
            return

        duracion = 20  # segundos para cierre automático (ejemplo)
        embed = discord.Embed(title="⏳ Cierre automático en proceso",
                              description=f"Cierre automático en {duracion} segundos.\n\n" +
                                          "▰▱▱▱▱▱▱▱▱▱ 0%", color=discord.Color.orange())
        msg = await ctx.send(embed=embed, view=self.crear_botones_advanced(canal, ctx.author))

        for i in range(1, 11):
            await asyncio.sleep(duracion / 10)
            barra = "▰" * i + "▱" * (10 - i)
            porcentaje = i * 10
            embed.description = f"Cierre automático en {duracion - int((duracion / 10) * i)} segundos.\n\n{barra} {porcentaje}%"
            await msg.edit(embed=embed)

        await canal.set_permissions(ctx.author, read_messages=False)
        await canal.send("🔒 El ticket ha sido cerrado automáticamente por inactividad.")

    def crear_botones_advanced(self, canal, usuario):
        view = View(timeout=None)

        async def reclamar_cb(inter):
            if inter.user == usuario:
                await inter.response.send_message("✅ Has reclamado el ticket.", ephemeral=True)
            else:
                await inter.response.send_message("❌ Solo el creador del ticket puede reclamar.", ephemeral=True)

        async def eliminar_cb(inter):
            if inter.user.guild_permissions.administrator or STAFF_ROLE_ID in [r.id for r in inter.user.roles]:
                await inter.response.send_message("🗑️ Eliminando ticket...", ephemeral=True)
                await canal.delete()
            else:
                await inter.response.send_message("❌ No tienes permisos para eliminar el ticket.", ephemeral=True)

        async def transcribir_cb(inter):
            await inter.response.send_message("📄 Transcribiendo ticket... (funcionalidad no implementada)", ephemeral=True)

        async def md_cb(inter):
            await inter.response.send_message(f"📩 Se ha enviado un resumen a tu MD.", ephemeral=True)
            resumen = f"Ticket: {canal.name}\nCreador: {usuario.name}\nEstado: Cerrado"
            try:
                await usuario.send(resumen)
            except discord.Forbidden:
                await inter.followup.send("⚠️ No pude enviarte MD.", ephemeral=True)

        async def prioridad_cb(inter):
            await inter.response.send_message("⚠️ Prioridad del ticket ajustada (funcionalidad no implementada).", ephemeral=True)

        botones = [
            Button(label="📢 Reclamar", style=discord.ButtonStyle.green, callback=reclamar_cb),
            Button(label="🗑️ Eliminar", style=discord.ButtonStyle.red, callback=eliminar_cb),
            Button(label="📄 Transcribir", style=discord.ButtonStyle.blurple, callback=transcribir_cb),
            Button(label="📩 MD", style=discord.ButtonStyle.gray, callback=md_cb),
            Button(label="⚠️ Prioridad", style=discord.ButtonStyle.gray, callback=prioridad_cb),
        ]
        for btn in botones:
            view.add_item(btn)
        return view


async def setup(bot):
    await bot.add_cog(Tickets(bot))
    print("✅ Cog de Tickets cargado.")
