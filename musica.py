from discord.ui import View, Button, TextInput, Modal
from typing import Optional
import discord
from discord.ext import commands
import yt_dlp
import asyncio

FFMPEG_OPTIONS = {
    'before_options': '-reconnect 1 -reconnect_streamed 1 -reconnect_delay_max 5 -reconnect_streamed 1 -reconnect_delay_max 5 -bufsize 512k -threads 2',
    'options': '-vn -filter:a "volume=1.25"'
}

class Musica(commands.Cog):

    @commands.command(name="music")
    async def music_panel(self, ctx):
        """Panel interactivo para reproducir música y gestionar la cola."""
        embed = discord.Embed(
            title="🎶 Panel de Música — Mythical Network",
            description="Pulsa el botón para añadir una canción de YouTube a la cola o controlar la reproducción.",
            color=discord.Color.blurple()
        )
        embed.set_footer(text="JARVIS Music | Mythical Network", icon_url="https://i.imgur.com/4M34hi2.png")
        view = View(timeout=None)

        # Botón para añadir canción
        btn_add = Button(label="➕ Añadir canción", style=discord.ButtonStyle.green)
        async def add_callback(interaction):
            class SongModal(Modal, title="Añadir canción de YouTube"):
                url = TextInput(label="Enlace de YouTube", placeholder="https://youtu.be/...", required=True)
            modal = SongModal()
            await interaction.response.send_modal(modal)
            timeout = await modal.wait()
            if not timeout:
                url = modal.url.value
                # Buscar canal de voz del usuario
                user_voice = getattr(interaction.user, 'voice', None)
                if not user_voice or not user_voice.channel:
                    await interaction.followup.send("❌ Debes estar en un canal de voz para añadir música.", ephemeral=True)
                    return
                # Unir al canal de voz si no está
                vc = interaction.guild.voice_client
                if not vc or not vc.is_connected():
                    try:
                        vc = await user_voice.channel.connect()
                    except Exception as e:
                        await interaction.followup.send(f"❌ No se pudo conectar al canal de voz: {e}", ephemeral=True)
                        return
                # Crear un contexto simulado robusto
                class FakeCtx:
                    def __init__(self, bot, guild, author, channel, voice_client):
                        self.bot = bot
                        self.guild = guild
                        self.author = author
                        self.channel = channel
                        self.voice_client = voice_client
                        self.send = channel.send
                fake_ctx = FakeCtx(self.bot, interaction.guild, interaction.user, interaction.channel, vc)
                try:
                    await self.play(fake_ctx, search=url)
                    await interaction.followup.send(f"🎵 Añadido a la cola: {url}", ephemeral=True)
                except Exception as e:
                    await interaction.followup.send(f"❌ Error al añadir la canción: {e}", ephemeral=True)
        btn_add.callback = add_callback
        view.add_item(btn_add)

        # Botón para mostrar la cola
        btn_queue = Button(label="📄 Ver cola", style=discord.ButtonStyle.blurple)
        async def queue_callback(interaction):
            q = self.queue.get(ctx.guild.id, [])
            if not q:
                await interaction.response.send_message("La cola está vacía.", ephemeral=True)
            else:
                msg = "\n".join([f"{i+1}. {t}" for i, (_, t) in enumerate(q)])
                await interaction.response.send_message(f"Cola actual:\n{msg}", ephemeral=True)
        btn_queue.callback = queue_callback
        view.add_item(btn_queue)

        # Botón para pausar/reanudar
        btn_pause = Button(label="⏸️ Pausar/Reanudar", style=discord.ButtonStyle.gray)
        async def pause_callback(interaction):
            vc = ctx.voice_client
            if vc and vc.is_playing():
                vc.pause()
                await interaction.response.send_message("⏸️ Música pausada.", ephemeral=True)
            elif vc and vc.is_paused():
                vc.resume()
                await interaction.response.send_message("▶️ Música reanudada.", ephemeral=True)
            else:
                await interaction.response.send_message("No hay música en reproducción.", ephemeral=True)
        btn_pause.callback = pause_callback
        view.add_item(btn_pause)

        # Botón para saltar canción
        btn_skip = Button(label="⏭️ Saltar", style=discord.ButtonStyle.red)
        async def skip_callback(interaction):
            vc = ctx.voice_client
            if vc and (vc.is_playing() or vc.is_paused()):
                vc.stop()
                await interaction.response.send_message("⏭️ Canción saltada.", ephemeral=True)
            else:
                await interaction.response.send_message("No hay música en reproducción.", ephemeral=True)
        btn_skip.callback = skip_callback
        view.add_item(btn_skip)

        await ctx.send(embed=embed, view=view)
    def __init__(self, bot):
        self.bot = bot
        self.queue = {}

    async def ensure_voice(self, ctx):
        if ctx.voice_client:
            return ctx.voice_client
        if ctx.author.voice and ctx.author.voice.channel:
            return await ctx.author.voice.channel.connect()
        await ctx.send("¡Debes estar en un canal de voz!")
        return None

    @commands.command()
    async def join(self, ctx):
        vc = await self.ensure_voice(ctx)
        if vc:
            await ctx.send(f"Conectado a {vc.channel.name}")

    @commands.command()
    async def play(self, ctx, *, search: str):
        vc = await self.ensure_voice(ctx)
        if not vc:
            return

        # Lista de opciones de formato para máxima compatibilidad
        ydl_opts_list = [
            {'format': 'bestaudio[ext=m4a]/bestaudio/best', 'quiet': True, 'noplaylist': True, 'default_search': 'ytsearch', 'ignoreerrors': True, 'no_warnings': True},
            {'format': 'bestaudio/best', 'quiet': True, 'noplaylist': True, 'default_search': 'ytsearch', 'ignoreerrors': True, 'no_warnings': True},
            {'format': 'best', 'quiet': True, 'noplaylist': True, 'default_search': 'ytsearch', 'ignoreerrors': True, 'no_warnings': True}
        ]
        info = None
        last_error = None
        loop = asyncio.get_event_loop()
        for ydl_opts in ydl_opts_list:
            try:
                with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                    info = await loop.run_in_executor(None, lambda: ydl.extract_info(search, download=False))
                if info:
                    break
            except Exception as e:
                last_error = e
                continue
        if not info:
            await ctx.send(f"❌ No se pudo obtener información del enlace o el video no es compatible. Prueba con otro video.\nDetalles: {last_error}")
            return
        # Si es playlist, tomar el primer video
        if 'entries' in info and info['entries']:
            info = info['entries'][0]
        if not info or 'url' not in info:
            await ctx.send("❌ No se pudo extraer la URL de audio. Puede que el video sea un directo, un short, esté restringido o no tenga pista de audio compatible.")
            return
        url = info['url']
        title = info.get('title', 'Desconocido')

        def after_play(error):
            if error:
                print(f"[ERROR] {error}")
            fut = asyncio.run_coroutine_threadsafe(self.play_next(ctx), self.bot.loop)
            try:
                fut.result()
            except Exception as e:
                print(f"[ERROR cola] {e}")

        # Reproducir de inmediato si no hay nada
        if vc.is_playing() or vc.is_paused():
            if ctx.guild.id not in self.queue:
                self.queue[ctx.guild.id] = []
            self.queue[ctx.guild.id].append((url, title))
            await ctx.send(f"✅ Agregado a la cola: **{title}**")
        else:
            try:
                source = await discord.FFmpegOpusAudio.from_probe(url, **FFMPEG_OPTIONS)
                vc.play(source, after=after_play)
                await ctx.send(f"🎵 Reproduciendo: **{title}**")
            except Exception as e:
                await ctx.send(f"❌ Error al reproducir el audio con FFmpeg: {e}\nAsegúrate de tener FFmpeg instalado y en el PATH.")

    async def play_next(self, ctx):
        vc = ctx.voice_client
        if ctx.guild.id in self.queue and self.queue[ctx.guild.id]:
            url, title = self.queue[ctx.guild.id].pop(0)
            def after_play(error):
                if error:
                    print(f"[ERROR] {error}")
                fut = asyncio.run_coroutine_threadsafe(self.play_next(ctx), self.bot.loop)
                try:
                    fut.result()
                except Exception as e:
                    print(f"[ERROR cola] {e}")
            source = await discord.FFmpegOpusAudio.from_probe(url, **FFMPEG_OPTIONS)
            vc.play(source, after=after_play)
            asyncio.run_coroutine_threadsafe(ctx.send(f"🎵 Reproduciendo: **{title}**"), self.bot.loop)

    @commands.command()
    async def stop(self, ctx):
        vc = ctx.voice_client
        if vc:
            vc.stop()
            await vc.disconnect()
            await ctx.send("⏹️ Música detenida y bot desconectado.")
        else:
            await ctx.send("No estoy en un canal de voz.")

    @commands.command()
    async def pause(self, ctx):
        vc = ctx.voice_client
        if vc and vc.is_playing():
            vc.pause()
            await ctx.send("⏸️ Música pausada.")
        else:
            await ctx.send("No hay música reproduciéndose.")

    @commands.command()
    async def resume(self, ctx):
        vc = ctx.voice_client
        if vc and vc.is_paused():
            vc.resume()
            await ctx.send("▶️ Música reanudada.")
        else:
            await ctx.send("No hay música pausada.")

async def setup(bot):
    await bot.add_cog(Musica(bot))
