import discord
from discord.ext import commands


class Help(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @commands.command(name="ayuda", aliases=["h", "hel"])
    async def ayuda(self, ctx):
        """Muestra la lista de comandos disponibles"""
        if not ctx.guild or not isinstance(ctx.channel, discord.TextChannel):
            return await ctx.send("❌ Este comando solo funciona en servidores.")

        embed = discord.Embed(
            title="🤖 J.A.R.V.I.S X v2.0 - Mythical Network",
            description="Aquí tienes la lista de comandos disponibles.\n"
                        "Usa `!ayuda <comando>` para más información.",
            color=discord.Color.teal()
        )
        embed.set_footer(text="JARVIS Help | Mythical Network", icon_url="https://i.imgur.com/4M34hi2.png")

        # Agrupar comandos por cog
        cogs_dict = {}
        for command in self.bot.commands:
            if command.hidden:
                continue

            cog = command.cog_name or "Otros"
            if cog not in cogs_dict:
                cogs_dict[cog] = []

            # Formato de cada comando
            aliases = f" (alias: {', '.join(command.aliases)})" if command.aliases else ""
            usage = f"`!{command.name}{' ' + command.signature if command.signature else ''}`"
            desc = command.help or (command.callback.__doc__ or "Sin descripción.")
            detalles = f"{usage}{aliases}\n{desc}"
            cogs_dict[cog].append(detalles)

        # Añadir cada grupo de comandos al embed
        for cog, comandos in cogs_dict.items():
            value = "\n\n".join(comandos)
            if len(value) > 1024:
                # Discord limita los fields a 1024 caracteres → cortar en varias partes
                for i in range(0, len(value), 1024):
                    embed.add_field(
                        name=f"{cog}" if i == 0 else f"{cog} (cont.)",
                        value=value[i:i+1024],
                        inline=False
                    )
            else:
                embed.add_field(name=cog, value=value, inline=False)

        await ctx.send(embed=embed)


async def setup(bot):
    await bot.add_cog(Help(bot))
