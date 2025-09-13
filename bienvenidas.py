import discord
from discord.ext import commands
import random

GIFS_BIENVENIDA = [
    "https://cdn.dribbble.com/userupload/22006145/file/original-34b279d8bf633bf897347b7e768ccb80.gif",
    "https://cdn.dribbble.com/userupload/21937335/file/original-5a63ec8f6b4c27265f535f01b505c40c.gif",
    "https://media.giphy.com/media/ASd0Ukj0y3qMM/giphy.gif"
]
GRADIENTS = [0x00FFE7, 0x00BFFF, 0xFF00FF, 0xFF8C00, 0x8A2BE2]



class Bienvenidas(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.canal_bienvenida_id = None
        self.mensaje_bienvenida = "¡Bienvenido {user} al servidor!"
        self.imagen_bienvenida = random.choice(GIFS_BIENVENIDA)

    @commands.command(name="setcanalbienvenida")
    async def set_canal_bienvenida(self, ctx, canal: discord.TextChannel):
        self.canal_bienvenida_id = canal.id
        await ctx.send(f"✅ Canal de bienvenida configurado: {canal.mention}")

    @commands.command(name="setmensajebienvenida")
    async def set_mensaje_bienvenida(self, ctx, *, mensaje: str):
        self.mensaje_bienvenida = mensaje
        await ctx.send("✅ Mensaje de bienvenida configurado.")

    @commands.command(name="setimagenbienvenida")
    async def set_imagen_bienvenida(self, ctx, url: str):
        self.imagen_bienvenida = url
        await ctx.send("✅ Imagen/GIF de bienvenida configurado.")

    @commands.Cog.listener()
    async def on_member_join(self, member):
        if not self.canal_bienvenida_id:
            return
        canal = member.guild.get_channel(self.canal_bienvenida_id)
        if not canal:
            return
        embed = discord.Embed(
            title="¡Bienvenido!",
            description=self.mensaje_bienvenida.replace("{user}", member.mention),
            color=random.choice(GRADIENTS)
        )
        embed.set_image(url=self.imagen_bienvenida)
        await canal.send(embed=embed)


async def setup(bot):
    await bot.add_cog(Bienvenidas(bot))

