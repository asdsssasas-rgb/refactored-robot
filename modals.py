import discord
from discord.ext import commands
from discord.ui import Modal, TextInput

class Modals(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    # Modal para Soporte
    class SoporteModal(Modal):
        def __init__(self):
            super().__init__(title="Formulario Soporte")
            self.add_item(TextInput(label="Describe tu problema", style=discord.TextStyle.paragraph, max_length=500))

        async def callback(self, interaction: discord.Interaction):
            respuesta = self.children[0].value
            await interaction.response.send_message(f"Gracias por enviar tu problema:\n> {respuesta}", ephemeral=True)

    # Modal para Tienda
    class TiendaModal(Modal):
        def __init__(self):
            super().__init__(title="Formulario Tienda")
            self.add_item(TextInput(label="¿Qué deseas comprar?", max_length=200))
            self.add_item(TextInput(label="Detalles adicionales", style=discord.TextStyle.paragraph, required=False, max_length=300))

        async def callback(self, interaction: discord.Interaction):
            item = self.children[0].value
            detalles = self.children[1].value if len(self.children) > 1 else "Ninguno"
            await interaction.response.send_message(f"Solicitud de compra recibida: {item}\nDetalles: {detalles}", ephemeral=True)

    # Modal para Reportes
    class ReportesModal(Modal):
        def __init__(self):
            super().__init__(title="Formulario Reportes")
            self.add_item(TextInput(label="Usuario a reportar", max_length=100))
            self.add_item(TextInput(label="Motivo del reporte", style=discord.TextStyle.paragraph, max_length=300))

        async def callback(self, interaction: discord.Interaction):
            usuario = self.children[0].value
            motivo = self.children[1].value
            await interaction.response.send_message(f"Reporte enviado contra: {usuario}\nMotivo: {motivo}", ephemeral=True)

    # Modal para Compras
    class ComprasModal(Modal):
        def __init__(self):
            super().__init__(title="Formulario Compras")
            self.add_item(TextInput(label="Producto solicitado", max_length=200))
            self.add_item(TextInput(label="Cantidad", max_length=10))

        async def callback(self, interaction: discord.Interaction):
            producto = self.children[0].value
            cantidad = self.children[1].value
            await interaction.response.send_message(f"Compra solicitada: {producto} x{cantidad}", ephemeral=True)

    # Modal para Otro
    class OtroModal(Modal):
        def __init__(self):
            super().__init__(title="Formulario Otro")
            self.add_item(TextInput(label="Especifica tu consulta", style=discord.TextStyle.paragraph, max_length=500))

        async def callback(self, interaction: discord.Interaction):
            consulta = self.children[0].value
            await interaction.response.send_message(f"Consulta recibida: {consulta}", ephemeral=True)


async def setup(bot):
    await bot.add_cog(Modals(bot))
    print("✅ Cog de Modals cargado.")
