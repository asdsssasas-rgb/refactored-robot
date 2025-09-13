# files/config.py

# =========================
# CONFIGURACIÓN GENERAL DEL BOT
# =========================
TOKEN = None  # Se cargará desde .env
PREFIX = "!"

# IDs de canales y roles
CANAL_LOGS_ID = 1407389085185740852       # Canal de logs principal
TICKET_LOG_CHANNEL_ID = 123456789012345678  # Canal donde se registran los tickets
STAFF_ROLE_ID = 987654321098765432         # Rol de staff que puede ver y gestionar tickets

# Usuario predeterminado para menciones en logs
USUARIO_MENCION_NAME = "pacojons030"

# GIFs HUD
GIF_ON = "https://cdn.dribbble.com/userupload/22006145/file/original-34b279d8bf633bf897347b7e768ccb80.gif"
GIF_OFF = "https://cdn.dribbble.com/userupload/21937335/file/original-5a63ec8f6b4c27265f535f01b505c40c.gif"

# Colores gradientes para embeds
GRADIENTS = [0x00FFE7, 0x00BFFF, 0xFF00FF, 0xFF8C00, 0x8A2BE2]
ERROR_COLOR = 0xFF0000
INFO_COLOR = 0x00FFFF
