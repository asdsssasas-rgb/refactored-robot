def _load_all():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {
        "guilds": {},     # guild_id: {balances, inventories, history}
        "config": {"currency": "JCoins"}
    }

def _save_all(data):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

def _ensure_guild(guild_id: int):
    gid = str(guild_id)
    if gid not in ALL["guilds"]:
        ALL["guilds"][gid] = {
            "balances": {},
            "inventories": {},
            "history": []
        }
    return ALL["guilds"][gid]

def _fmt(n: int) -> str:
    return f"{n:,}".replace(",", ".")

def _ts() -> str:
    return datetime.utcnow().strftime("%H:%M:%S")

def _user_id_from_mention(text: str) -> int | None:
    if not text:
        return None
    m = re.search(r"\d{15,20}", text)
    return int(m.group(0)) if m else None

def format_time(seconds: float) -> str:
    seconds = int(seconds)
    h, m, s = seconds // 3600, (seconds % 3600) // 60, seconds % 60
    if h > 0:
        return f"{h}h {m}m {s}s"
    elif m > 0:
        return f"{m}m {s}s"
    return f"{s}s"

import os, re, json, random, asyncio
import discord
from discord.ext import commands
from datetime import datetime
import discord.ui as ui

DATA_FILE = "economia_data.json"

def _load_all():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return {
        "guilds": {},     # guild_id: {balances, inventories, history}
        "config": {"currency": "JCoins"}
    }

def _save_all(data):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

ALL = _load_all()

def _ensure_guild(guild_id: int):
    gid = str(guild_id)
    if gid not in ALL["guilds"]:
        ALL["guilds"][gid] = {
            "balances": {},
            "inventories": {},
            "history": []
        }
    return ALL["guilds"][gid]

def _fmt(n: int) -> str:
    return f"{n:,}".replace(",", ".")

def _ts() -> str:
    return datetime.utcnow().strftime("%H:%M:%S")

def _user_id_from_mention(text: str) -> int | None:
    if not text:
        return None
    m = re.search(r"\d{15,20}", text)
    return int(m.group(0)) if m else None

def format_time(seconds: float) -> str:
    seconds = int(seconds)
    h, m, s = seconds // 3600, (seconds % 3600) // 60, seconds % 60
    if h > 0:
        return f"{h}h {m}m {s}s"
    elif m > 0:
        return f"{m}m {s}s"
    return f"{s}s"

# ===================== COG =====================

class Economia(commands.Cog):
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.currency = ALL["config"].get("currency", "JCoins")
        # Cooldowns por acción
        self.cooldowns: dict[str, dict[str, float]] = {
            "trabajar": {},
            "daily": {},
            "crime": {},
            "mision": {},
        }
        # Items de tienda (caros y con efectos)
        self.shop: list[dict] = [
            {"nombre": "Amuleto",        "precio": 20_000,    "desc": "Aumenta tu suerte al apostar (+10% éxito)."},
            {"nombre": "Maletín",        "precio": 45_000,    "desc": "Presume y no se rompe… (cosmético)."},
            {"nombre": "Candado",        "precio": 35_000,    "desc": "Reduce el éxito de quienes te roban (-20% al atacante)."},
            {"nombre": "Espada Láser",   "precio": 70_000,    "desc": "Mejora tus duelos (+15% ganar)."},
            {"nombre": "Chip Neural",    "precio": 90_000,    "desc": "Duplica ganancias al trabajar."},
            {"nombre": "Dron Minero",    "precio": 140_000,   "desc": "Boost de +15% al trabajar."},
            {"nombre": "Blindaje",       "precio": 110_000,   "desc": "Reduce pérdidas en crimen (-20%)."},
            {"nombre": "Nave Espacial",  "precio": 300_000,   "desc": "Desbloquea misiones avanzadas (+20% recompensa)."},
            {"nombre": "Castillo",       "precio": 650_000,   "desc": "Símbolo de riqueza absoluta."},
            {"nombre": "Planeta",        "precio": 2_500_000, "desc": "Propiedad planetaria privada."},
        ]
        # Banco (por usuario, global al bot)
        self.bank: dict[str, int] = {}
        self.logs = []   # logs de auditoría
        self._save_debounce_flag = False

    # --------------- Persistencia ---------------
    def _debounce_save(self):
        if not self._save_debounce_flag:
            self._save_debounce_flag = True
            asyncio.get_event_loop().call_later(2, self._do_save)

    def _do_save(self):
        self.save()
        self._save_debounce_flag = False

    def save(self):
        _save_all(ALL)
        self.logs.append(f"[{_ts()}] Guardado automático.")
        self.logs = self.logs[-100:]

    def add_history(self, guild_id: int, line: str):
        g = self.gdata(guild_id)
        g["history"].append(f"[{_ts()}] {line}")
        g["history"] = g["history"][-25:]
        self._debounce_save()

    def check_cooldown(self, user_id: int, action: str, seconds: int) -> float:
        now = datetime.utcnow().timestamp()
        last = self.cooldowns[action].get(str(user_id), 0.0)
        remaining = seconds - (now - last)
        if remaining > 0:
            return remaining
        self.cooldowns[action][str(user_id)] = now
        return 0.0

    def gdata(self, guild_id: int) -> dict:
        return _ensure_guild(guild_id)

    # ==================== Utilidades de ítems ====================

    def has_item(self, g: dict, sid: str, name: str) -> bool:
        return g["inventories"].get(sid, {}).get(name, 0) > 0

    def modify_chance(self, base: float, delta: float) -> float:
        # Asegura 0..1
        return max(0.0, min(1.0, base + delta))

    # ==================== Ayuda ====================
    @commands.command(name="ecohelp")
    async def ecohelp(self, ctx: commands.Context):
        e = discord.Embed(
            title="❓ Ayuda de Economía",
            color=0x5865F2,
            description=(
                "**Panel**: `!eco`\n"
                "**Balance**: `!balance [@user]`\n"
                "**Trabajo**: `!trabajar`\n"
                "**Daily**: `!daily`\n"
                "**Banco**: `!depositar <cant>`, `!retirar <cant>`, `!banco`\n"
                "**Tienda**: `!shop`, `!buy <item>`, `!inventario [@user]`, `!usar <item>`, `!vender <item> [cant]`\n"
                "**Crimen**: `!crime [@user]`\n"
                "**Juegos**: `!apostar <cant>`, `!slots <cant>`, `!dados <cant>`\n"
                "**Social**: `!pay @user <cant>`, `!duelo @user <cant>`, `!top`, `!historial`\n"
            )
        )
        await ctx.send(embed=e)

    # ==================== Panel tecnológico !eco ====================

    @commands.command(name="eco")
    async def eco(self, ctx: commands.Context):
        """Panel central con menú desplegable tecnológico."""
        embed = discord.Embed(
            title="⛬ Centro de Economía",
            description=(
                "Pulsa **Abrir menú** para gestionar tu economía.\n"
                "Comandos: `!ecohelp` para la lista completa."
            ),
            color=0x2F3136,
        )
        embed.set_footer(text="Interfaz tecnológica • Datos persistentes por servidor")

        class EcoOpenView(ui.View):
            def __init__(self, outer: "Economia"):
                super().__init__(timeout=120)
                self.outer = outer

            @ui.button(label="▣ Abrir menú", style=discord.ButtonStyle.secondary)
            async def abrir(self, interaction: discord.Interaction, button: ui.Button):
                await interaction.response.send_message(
                    embed=discord.Embed(
                        title="⌁ Menú de Economía",
                        description="Elige una acción del selector de abajo.",
                        color=0x3A3B3C,
                    ),
                    view=EcoMenuView(self.outer, ctx.author.id),
                    ephemeral=True
                )

            @ui.button(label="❓ Ayuda", style=discord.ButtonStyle.secondary)
            async def ayuda(self, interaction: discord.Interaction, button: ui.Button):
                await interaction.response.send_message(embed=self.outer._help_embed(), ephemeral=True)

        class EcoMenuView(ui.View):
            def __init__(self, outer: "Economia", owner_id: int):
                super().__init__(timeout=180)
                self.outer = outer
                self.owner_id = owner_id
                options = [
                    discord.SelectOption(label="💰 Balance"),
                    discord.SelectOption(label="👷 Trabajar"),
                    discord.SelectOption(label="🎁 Daily"),
                    discord.SelectOption(label="🛒 Tienda / Comprar"),
                    discord.SelectOption(label="🎒 Inventario"),
                    discord.SelectOption(label="💣 Crime"),
                    discord.SelectOption(label="🎲 Apostar"),
                    discord.SelectOption(label="🎰 Slots"),
                    discord.SelectOption(label="🎲 Dados"),
                    discord.SelectOption(label="🤺 Duelo"),
                    discord.SelectOption(label="🏆 Top"),
                    discord.SelectOption(label="💸 Pay"),
                    discord.SelectOption(label="📜 Historial"),
                    discord.SelectOption(label="❓ Ayuda"),
                ]
                self.select = ui.Select(placeholder="Selecciona una acción…", options=options, min_values=1, max_values=1)
                self.select.callback = self.on_select
                self.add_item(self.select)

            async def interaction_check(self, interaction: discord.Interaction) -> bool:
                return interaction.user.id == self.owner_id

            async def on_select(self, interaction: discord.Interaction):
                label = self.select.values[0]
                gid = interaction.guild_id
                g = self.outer.gdata(gid)
                uid = interaction.user.id
                sid = str(uid)
                cur = self.outer.currency

                # ------ Balance ------
                if label.startswith("💰"):
                    bal = g["balances"].get(sid, 0)
                    bank = self.outer.bank.get(sid, 0)
                    e = discord.Embed(title="💰 Tu balance", color=0xFFD700)
                    e.add_field(name="Cartera", value=f"**{_fmt(bal)} {cur}**")
                    e.add_field(name="Banco", value=f"**{_fmt(bank)} {cur}**")
                    return await interaction.response.send_message(embed=e, ephemeral=True)

                # ------ Trabajar ------
                if label.startswith("👷"):
                    cd = self.outer.check_cooldown(uid, "trabajar", 3600)
                    if cd > 0:
                        return await interaction.response.send_message(
                            f"⏳ Espera **{format_time(cd)}** para volver a trabajar.", ephemeral=True
                        )
                    base = random.randint(600, 1200)
                    inv = g["inventories"].get(sid, {})
                    if inv.get("Chip Neural", 0) > 0:
                        base *= 2
                    if inv.get("Dron Minero", 0) > 0:
                        base = int(base * 1.15)

                    g["balances"][sid] = g["balances"].get(sid, 0) + base
                    self.outer.add_history(gid, f"👷 {interaction.user.display_name} trabajó y ganó **{_fmt(base)} {cur}**")
                    e = discord.Embed(title="✅ Trabajo completado", description=f"Ganaste **{_fmt(base)} {cur}**.", color=0x43B581)
                    return await interaction.response.send_message(embed=e, ephemeral=True)

                # ------ Daily ------
                if label.startswith("🎁"):
                    cd = self.outer.check_cooldown(uid, "daily", 86400)
                    if cd > 0:
                        return await interaction.response.send_message(
                            f"⏳ Daily ya cobrado. Falta **{format_time(cd)}**.", ephemeral=True
                        )
                    amount = random.randint(2000, 3500)
                    if self.outer.has_item(g, sid, "Nave Espacial"):
                        amount = int(amount * 1.2)
                    g["balances"][sid] = g["balances"].get(sid, 0) + amount
                    self.outer.add_history(gid, f"🎁 {interaction.user.display_name} cobró daily: **{_fmt(amount)} {cur}**")
                    e = discord.Embed(title="🎁 Recompensa diaria", description=f"+ **{_fmt(amount)} {cur}**", color=0xFFD700)
                    return await interaction.response.send_message(embed=e, ephemeral=True)

                # ------ Tienda / Comprar ------
                if label.startswith("🛒"):
                    e = self.outer._shop_embed()
                    # Selector de compra
                    item_options = [discord.SelectOption(label=it["nombre"]) for it in self.outer.shop]
                    item_select = ui.Select(placeholder="Selecciona un artículo para comprar…", options=item_options, min_values=1, max_values=1)

                    async def buy_callback(inter2: discord.Interaction):
                        name = item_select.values[0]
                        item = next((i for i in self.outer.shop if i["nombre"].lower() == name.lower()), None)
                        bal = g["balances"].get(sid, 0)
                        if not item:
                            return await inter2.response.send_message("❌ Ese artículo no existe.", ephemeral=True)
                        if bal < item["precio"]:
                            return await inter2.response.send_message(
                                f"❌ No tienes suficiente. Precio: **{_fmt(item['precio'])} {cur}**", ephemeral=True
                            )
                        g["balances"][sid] = bal - item["precio"]
                        inv = g["inventories"].setdefault(sid, {})
                        inv[item["nombre"]] = inv.get(item["nombre"], 0) + 1
                        self.outer.add_history(gid, f"🛒 {interaction.user.display_name} compró **{item['nombre']}** por {_fmt(item['precio'])} {cur}")
                        return await inter2.response.send_message(
                            f"✅ Compraste **{item['nombre']}** por **{_fmt(item['precio'])} {cur}**.", ephemeral=True
                        )
                    item_select.callback = buy_callback
                    v = ui.View(timeout=120)
                    v.add_item(item_select)
                    return await interaction.response.send_message(embed=e, view=v, ephemeral=True)

                # ------ Inventario ------
                if label.startswith("🎒"):
                    inv = g["inventories"].get(sid, {})
                    if not inv:
                        return await interaction.response.send_message("🎒 No tienes objetos.", ephemeral=True)
                    desc = "\n".join([f"• **{k}** ×{v}" for k, v in inv.items()])
                    e = discord.Embed(title=f"🎒 Inventario de {interaction.user.display_name}", description=desc, color=0x3498DB)
                    return await interaction.response.send_message(embed=e, ephemeral=True)

                # ------ Crime ------
                if label.startswith("💣"):
                    class CrimeModal(ui.Modal, title="💣 Crime"):
                        target = ui.TextInput(label="Menciona un usuario o deja vacío para crimen global", required=False, max_length=64)
                        def __init__(self, outer: "Economia"): super().__init__(); self.outer = outer
                        async def on_submit(self, inter3: discord.Interaction):
                            gid2 = inter3.guild_id
                            g2 = self.outer.gdata(gid2)
                            sid2 = str(inter3.user.id)
                            cd = self.outer.check_cooldown(inter3.user.id, "crime", 900)
                            if cd > 0:
                                return await inter3.response.send_message(
                                    f"⏳ Espera **{format_time(cd)}** para otro crimen.", ephemeral=True
                                )
                            cur2 = self.outer.currency
                            bal_self = g2["balances"].get(sid2, 0)
                            # Modificadores por ítems
                            has_blindaje = g2["inventories"].get(sid2, {}).get("Blindaje", 0) > 0

                            tgt_id = _user_id_from_mention(str(self.target.value).strip()) if self.target.value else None
                            # Crimen global
                            if not tgt_id:
                                base_success = 0.5
                                if self.outer.has_item(g2, sid2, "Amuleto"):
                                    base_success += 0.1
                                success = random.random() < base_success
                                if success:
                                    gain = random.randint(1500, 4200)
                                    if self.outer.has_item(g2, sid2, "Nave Espacial"):
                                        gain = int(gain * 1.2)
                                    g2["balances"][sid2] = bal_self + gain
                                    self.outer.add_history(gid2, f"💣 {inter3.user.display_name} crimen global: +{_fmt(gain)} {cur2}")
                                    return await inter3.response.send_message(
                                        f"✅ Éxito: ganaste **{_fmt(gain)} {cur2}**.", ephemeral=True
                                    )
                                else:
                                    loss = random.randint(500, 1800)
                                    if has_blindaje:
                                        loss = int(loss * 0.8)
                                    loss = min(loss, bal_self)
                                    g2["balances"][sid2] = bal_self - loss
                                    self.outer.add_history(gid2, f"🚔 {inter3.user.display_name} falló crimen global: -{_fmt(loss)} {cur2}")
                                    return await inter3.response.send_message(
                                        f"❌ Fallo: perdiste **{_fmt(loss)} {cur2}**.", ephemeral=True
                                    )

                            # Crimen a usuario
                            if tgt_id == inter3.user.id:
                                return await inter3.response.send_message("❌ No puedes robarte a ti mismo.", ephemeral=True)
                            member = inter3.guild.get_member(tgt_id)
                            if not member:
                                return await inter3.response.send_message("❌ Usuario no encontrado en el servidor.", ephemeral=True)
                            tgt_sid = str(tgt_id)
                            bal_tgt = g2["balances"].get(tgt_sid, 0)
                            if bal_tgt <= 0:
                                return await inter3.response.send_message("❌ Esa persona no tiene dinero.", ephemeral=True)
                            tgt_inv = g2["inventories"].get(tgt_sid, {})
                            protected = tgt_inv.get("Candado", 0) > 0

                            base_success = 0.6 if not protected else 0.4
                            if self.outer.has_item(g2, sid2, "Amuleto"):
                                base_success += 0.1
                            success = random.random() < self.outer.modify_chance(base_success, 0.0)

                            if success:
                                amount = random.randint(800, min(2800, bal_tgt))
                                g2["balances"][sid2] = bal_self + amount
                                g2["balances"][tgt_sid] = bal_tgt - amount
                                self.outer.add_history(gid2, f"🦹 {inter3.user.display_name} robó {_fmt(amount)} {cur2} a {member.display_name}")
                                return await inter3.response.send_message(
                                    f"✅ Robaste **{_fmt(amount)} {cur2}** a **{member.display_name}**.", ephemeral=True
                                )
                            else:
                                penalty = random.randint(500, 1300)
                                if has_blindaje:
                                    penalty = int(penalty * 0.8)
                                penalty = min(penalty, bal_self)
                                g2["balances"][sid2] = bal_self - penalty
                                self.outer.add_history(gid2, f"🚨 {inter3.user.display_name} falló robo a {member.display_name}: -{_fmt(penalty)} {cur2}")
                                return await inter3.response.send_message(
                                    f"❌ Te pillaron. Pierdes **{_fmt(penalty)} {cur2}**.", ephemeral=True
                                )
                    return await interaction.response.send_modal(CrimeModal(self.outer))

                # ------ Apostar (50/50) ------
                if label.startswith("🎲") and "Apostar" in label:
                    class BetModal(ui.Modal, title="🎲 Apostar 50/50"):
                        cantidad = ui.TextInput(label="Cantidad a apostar", placeholder="Ej: 5000", required=True, max_length=12)
                        def __init__(self, outer: "Economia"): super().__init__(); self.outer = outer
                        async def on_submit(self, inter4: discord.Interaction):
                            gid3 = inter4.guild_id
                            g3 = self.outer.gdata(gid3)
                            sid3 = str(inter4.user.id)
                            cur3 = self.outer.currency
                            try:
                                amt = int(str(self.cantidad.value).replace(".", "").replace(",", ""))
                                if amt <= 0:
                                    raise ValueError
                            except Exception:
                                return await inter4.response.send_message("❌ Cantidad inválida.", ephemeral=True)
                            bal = g3["balances"].get(sid3, 0)

                            if amt > bal:
                                return await inter4.response.send_message("❌ No tienes suficiente.", ephemeral=True)

                            win_chance = 0.5
                            if self.outer.has_item(g3, sid3, "Amuleto"):
                                win_chance += 0.1

                            if random.random() < win_chance:
                                g3["balances"][sid3] = bal + amt
                                self.outer.add_history(gid3, f"🎲 {inter4.user.display_name} ganó {_fmt(amt)} {cur3} apostando")
                                return await inter4.response.send_message(f"✅ Ganaste **{_fmt(amt)} {cur3}**.", ephemeral=True)
                            else:
                                g3["balances"][sid3] = bal - amt
                                self.outer.add_history(gid3, f"🎲 {inter4.user.display_name} perdió {_fmt(amt)} {cur3} apostando")
                                return await inter4.response.send_message(f"❌ Perdiste **{_fmt(amt)} {cur3}**.", ephemeral=True)
                    return await interaction.response.send_modal(BetModal(self.outer))

                # ------ Slots ------
                if label.startswith("🎰"):
                    class SlotsModal(ui.Modal, title="🎰 Slots"):
                        cantidad = ui.TextInput(label="Cantidad a jugar", placeholder="Ej: 3000", required=True, max_length=12)
                        def __init__(self, outer: "Economia"): super().__init__(); self.outer = outer
                        async def on_submit(self, inter5: discord.Interaction):
                            gid4 = inter5.guild_id
                            g4 = self.outer.gdata(gid4)
                            sid4 = str(inter5.user.id)
                            cur4 = self.outer.currency
                            try:
                                amt = int(str(self.cantidad.value).replace(".", "").replace(",", ""))
                                if amt <= 0:
                                    raise ValueError
                            except Exception:
                                return await inter5.response.send_message("❌ Cantidad inválida.", ephemeral=True)
                            bal = g4["balances"].get(sid4, 0)
                            if amt > bal:
                                return await inter5.response.send_message("❌ No tienes suficiente.", ephemeral=True)

                            symbols = ["🍒", "🍋", "🔔", "⭐", "7️⃣"]
                            roll = [random.choice(symbols) for _ in range(3)]
                            if len(set(roll)) == 1:
                                gain = amt * 5
                                g4["balances"][sid4] = bal + gain
                                self.outer.add_history(gid4, f"🎰 {inter5.user.display_name} {''.join(roll)} ganó {_fmt(gain)} {cur4}")
                                return await inter5.response.send_message(f"✅ {''.join(roll)} ¡Jackpot! +**{_fmt(gain)} {cur4}**", ephemeral=True)
                            else:
                                g4["balances"][sid4] = bal - amt
                                self.outer.add_history(gid4, f"🎰 {inter5.user.display_name} {''.join(roll)} perdió {_fmt(amt)} {cur4}")
                                return await inter5.response.send_message(f"❌ {''.join(roll)} Perdiste **{_fmt(amt)} {cur4}**", ephemeral=True)
                    return await interaction.response.send_modal(SlotsModal(self.outer))

                # ------ Dados ------
                if label.startswith("🎲") and "Dados" in label:
                    class DiceModal(ui.Modal, title="🎲 Dados (1-6) x2 si >3"):
                        cantidad = ui.TextInput(label="Cantidad a jugar", placeholder="Ej: 2000", required=True, max_length=12)
                        def __init__(self, outer: "Economia"): super().__init__(); self.outer = outer
                        async def on_submit(self, interX: discord.Interaction):
                            gX = self.outer.gdata(interX.guild_id)
                            sX = str(interX.user.id)
                            curX = self.outer.currency
                            try:
                                amt = int(str(self.cantidad.value).replace(".", "").replace(",", ""))
                                if amt <= 0:
                                    raise ValueError
                            except Exception:
                                return await interX.response.send_message("❌ Cantidad inválida.", ephemeral=True)
                            bal = gX["balances"].get(sX, 0)
                            if amt > bal:
                                return await interX.response.send_message("❌ No tienes suficiente.", ephemeral=True)
                            roll = random.randint(1, 6)
                            if roll >= 4:
                                gain = amt
                                gX["balances"][sX] = bal + gain
                                self.outer.add_history(interX.guild_id, f"🎲 {interX.user.display_name} tiró {roll} y ganó {_fmt(gain)} {curX}")
                                return await interX.response.send_message(f"✅ Sacaste **{roll}**. +**{_fmt(gain)} {curX}**", ephemeral=True)
                            else:
                                gX["balances"][sX] = bal - amt
                                self.outer.add_history(interX.guild_id, f"🎲 {interX.user.display_name} tiró {roll} y perdió {_fmt(amt)} {curX}")
                                return await interX.response.send_message(f"❌ Sacaste **{roll}**. -**{_fmt(amt)} {curX}**", ephemeral=True)
                    return await interaction.response.send_modal(DiceModal(self.outer))

                # ------ Duelo ------
                if label.startswith("🤺"):
                    class DueloModal(ui.Modal, title="🤺 Duelo"):
                        target = ui.TextInput(label="Menciona al usuario", placeholder="@usuario", required=True, max_length=64)
                        cantidad = ui.TextInput(label="Apuesta", placeholder="Ej: 5000", required=True, max_length=12)
                        def __init__(self, outer: "Economia"): super().__init__(); self.outer = outer
                        async def on_submit(self, interD: discord.Interaction):
                            gD = self.outer.gdata(interD.guild_id)
                            sA = str(interD.user.id)
                            cur = self.outer.currency
                            tid = _user_id_from_mention(str(self.target.value))
                            if not tid:
                                return await interD.response.send_message("❌ Mención inválida.", ephemeral=True)
                            if tid == interD.user.id:
                                return await interD.response.send_message("❌ No puedes retarte a ti mismo.", ephemeral=True)
                            member = interD.guild.get_member(tid)
                            if not member:
                                return await interD.response.send_message("❌ Usuario no encontrado.", ephemeral=True)

                            try:
                                amt = int(str(self.cantidad.value).replace(".", "").replace(",", ""))
                                if amt <= 0:
                                    raise ValueError
                            except Exception:
                                return await interD.response.send_message("❌ Cantidad inválida.", ephemeral=True)

                            sB = str(tid)
                            balA = gD["balances"].get(sA, 0)
                            balB = gD["balances"].get(sB, 0)
                            if balA < amt or balB < amt:
                                return await interD.response.send_message("❌ Alguno no tiene suficiente para el duelo.", ephemeral=True)

                            # Probabilidades
                            pA = 0.5
                            if self.outer.has_item(gD, sA, "Espada Láser"):
                                pA += 0.15
                            if self.outer.has_item(gD, sB, "Espada Láser"):
                                pA -= 0.15
                            pA = self.outer.modify_chance(pA, 0.0)

                            winnerA = random.random() < pA
                            if winnerA:
                                gD["balances"][sA] = balA + amt
                                gD["balances"][sB] = balB - amt
                                self.outer.add_history(interD.guild_id, f"🤺 {interD.user.display_name} ganó el duelo a {member.display_name} (+{_fmt(amt)} {cur})")
                                return await interD.response.send_message(f"✅ Ganaste el duelo a **{member.display_name}**. +**{_fmt(amt)} {cur}**", ephemeral=True)
                            else:
                                gD["balances"][sA] = balA - amt
                                gD["balances"][sB] = balB + amt
                                self.outer.add_history(interD.guild_id, f"🤺 {member.display_name} ganó el duelo a {interD.user.display_name} (+{_fmt(amt)} {cur})")
                                return await interD.response.send_message(f"❌ Perdiste el duelo contra **{member.display_name}**. -**{_fmt(amt)} {cur}**", ephemeral=True)
                    return await interaction.response.send_modal(DueloModal(self.outer))

                # ------ Top ------
                if label.startswith("🏆"):
                    ranking = sorted(g["balances"].items(), key=lambda kv: kv[1], reverse=True)[:10]
                    if not ranking:
                        return await interaction.response.send_message("🏆 No hay datos aún.", ephemeral=True)
                    lines = []
                    for i, (uid2, bal2) in enumerate(ranking, start=1):
                        uo = interaction.guild.get_member(int(uid2)) or self.outer.bot.get_user(int(uid2))
                        uname = uo.display_name if isinstance(uo, discord.Member) else (uo.name if uo else f"Usuario {uid2}")
                        lines.append(f"**{i}.** {uname} — **{_fmt(bal2)} {cur}**")
                    e = discord.Embed(title="🏆 Top ricos del servidor", description="\n".join(lines), color=0xF1C40F)
                    return await interaction.response.send_message(embed=e, ephemeral=True)

                # ------ Pay ------
                if label.startswith("💸"):
                    class PayModal(ui.Modal, title="💸 Transferir"):
                        target = ui.TextInput(label="Menciona al usuario", placeholder="@usuario", required=True, max_length=64)
                        cantidad = ui.TextInput(label="Cantidad", placeholder="Ej: 5000", required=True, max_length=12)
                        def __init__(self, outer: "Economia"): super().__init__(); self.outer = outer
                        async def on_submit(self, inter6: discord.Interaction):
                            gid5 = inter6.guild_id
                            g5 = self.outer.gdata(gid5)
                            sid5 = str(inter6.user.id)
                            cur5 = self.outer.currency

                            tid = _user_id_from_mention(str(self.target.value))
                            if not tid:
                                return await inter6.response.send_message("❌ Mención inválida.", ephemeral=True)
                            if tid == inter6.user.id:
                                return await inter6.response.send_message("❌ No puedes pagarte a ti mismo.", ephemeral=True)
                            member = inter6.guild.get_member(tid)
                            if not member:
                                return await inter6.response.send_message("❌ Usuario no encontrado.", ephemeral=True)
                            try:
                                amt = int(str(self.cantidad.value).replace(".", "").replace(",", ""))
                                if amt <= 0:
                                    raise ValueError
                            except Exception:
                                return await inter6.response.send_message("❌ Cantidad inválida.", ephemeral=True)

                            bal = g5["balances"].get(sid5, 0)
                            if amt > bal:
                                return await inter6.response.send_message("❌ No tienes suficiente.", ephemeral=True)

                            g5["balances"][sid5] = bal - amt
                            g5["balances"][str(tid)] = g5["balances"].get(str(tid), 0) + amt
                            self.outer.add_history(gid5, f"💸 {inter6.user.display_name} transfirió {_fmt(amt)} {cur5} a {member.display_name}")
                            return await inter6.response.send_message(
                                f"✅ Enviado **{_fmt(amt)} {cur5}** a **{member.display_name}**.", ephemeral=True
                            )
                    return await interaction.response.send_modal(PayModal(self.outer))

                # ------ Historial ------
                if label.startswith("📜"):
                    hist = g["history"][-15:]
                    if not hist:
                        return await interaction.response.send_message("📜 Sin historial.", ephemeral=True)
                    e = discord.Embed(title="📜 Últimas acciones", description="\n".join(hist), color=0x95A5A6)
                    return await interaction.response.send_message(embed=e, ephemeral=True)

                # ------ Ayuda ------
                if label.startswith("❓"):
                    return await interaction.response.send_message(embed=self.outer._help_embed(), ephemeral=True)

        await ctx.send(embed=embed, view=EcoOpenView(self))

    def _help_embed(self) -> discord.Embed:
        return discord.Embed(
            title="❓ Ayuda de Economía",
            color=0x5865F2,
            description=(
                "`!eco` panel • `!ecohelp` ayuda\n"
                "`!balance [@user]` • `!trabajar` • `!daily`\n"
                "`!shop` • `!buy <item>` • `!inventario [@user]` • `!usar <item>` • `!vender <item> [cant]`\n"
                "`!crime [@user]` • `!apostar <cantidad>` • `!slots <cantidad>` • `!dados <cantidad>`\n"
                "`!top` • `!pay @user <cantidad>` • `!historial`\n"
                "`!depositar <cant>` • `!retirar <cant>` • `!banco`"
            )
        )

    def _shop_embed(self) -> discord.Embed:
        e = discord.Embed(title="🛒 Tienda tecnológica", color=0x00FFFF, description="Compra con `!buy <item>` o desde el menú.")
        for it in self.shop:
            e.add_field(name=f"{it['nombre']} — {_fmt(it['precio'])} {self.currency}", value=it["desc"], inline=False)
        return e

    # ========== Comandos básicos de texto ==========

    @commands.command(name="balance", aliases=["bal"])
    async def cmd_balance(self, ctx: commands.Context, member: discord.Member | None = None):
        g = self.gdata(ctx.guild.id)
        m = member or ctx.author
        sid = str(m.id)
        bal = g["balances"].get(sid, 0)
        bank = self.bank.get(sid, 0)
        e = discord.Embed(title=f"💰 Balance de {m.display_name}", color=0xFFD700)
        e.add_field(name="Cartera", value=f"**{_fmt(bal)} {self.currency}**", inline=True)
        e.add_field(name="Banco", value=f"**{_fmt(bank)} {self.currency}**", inline=True)
        await ctx.send(embed=e)

    @commands.command(name="trabajar")
    async def cmd_trabajar(self, ctx: commands.Context):
        g = self.gdata(ctx.guild.id)
        cd = self.check_cooldown(ctx.author.id, "trabajar", 3600)
        if cd > 0:
            return await ctx.send(f"⏳ Debes esperar **{format_time(cd)}** para volver a trabajar.")
        base = random.randint(600, 1200)
        inv = g["inventories"].get(str(ctx.author.id), {})
        if inv.get("Chip Neural", 0) > 0:
            base *= 2
        if inv.get("Dron Minero", 0) > 0:
            base = int(base * 1.15)
        g["balances"][str(ctx.author.id)] = g["balances"].get(str(ctx.author.id), 0) + base
        self.add_history(ctx.guild.id, f"👷 {ctx.author.display_name} trabajó y ganó **{_fmt(base)} {self.currency}**")
        await ctx.send(f"✅ Ganaste **{_fmt(base)} {self.currency}**.")

        sid = str(ctx.author.id)
        bal = g["balances"].get(sid, 0)
        if cantidad <= 0 or cantidad > bal:
            return await ctx.send("❌ No tienes suficiente.")
        g["balances"][sid] = bal - cantidad
        self.bank[sid] = self.bank.get(sid, 0) + cantidad
        self.add_history(ctx.guild.id, f"🏦 {ctx.author.display_name} depositó {_fmt(cantidad)} {self.currency}")
        await ctx.send(f"🏦 Depositaste **{_fmt(cantidad)} {self.currency}**.")

    @commands.command(name="retirar")
    async def retirar(self, ctx, cantidad: int):
        sid = str(ctx.author.id)
        saldo = self.bank.get(sid, 0)
        if cantidad <= 0 or cantidad > saldo:
            return await ctx.send("❌ No tienes suficiente en el banco.")
        self.bank[sid] = saldo - cantidad
        g = self.gdata(ctx.guild.id)
        g["balances"][sid] = g["balances"].get(sid, 0) + cantidad
        self.add_history(ctx.guild.id, f"🏦 {ctx.author.display_name} retiró {_fmt(cantidad)} {self.currency}")
        await ctx.send(f"🏦 Retiraste **{_fmt(cantidad)} {self.currency}**.")

    @commands.command(name="banco")
    async def banco_cmd(self, ctx):
        sid = str(ctx.author.id)
        saldo = self.bank.get(sid, 0)
        await ctx.send(f"🏦 Tienes **{_fmt(saldo)} {self.currency}** en el banco.")

    # ========== Tienda ==========
    @commands.command(name="shop")
    async def cmd_shop(self, ctx: commands.Context):
        await ctx.send(embed=self._shop_embed())

    @commands.command(name="buy")
    async def cmd_buy(self, ctx: commands.Context, *, item_name: str):
        g = self.gdata(ctx.guild.id)
        sid = str(ctx.author.id)
        item = next((i for i in self.shop if i["nombre"].lower() == item_name.lower()), None)
        if not item:
            return await ctx.send("❌ Ese artículo no existe.")
        bal = g["balances"].get(sid, 0)
        if bal < item["precio"]:
            return await ctx.send(f"❌ No tienes suficiente. Precio: **{_fmt(item['precio'])} {self.currency}**.")
        g["balances"][sid] = bal - item["precio"]
        inv = g["inventories"].setdefault(sid, {})
        inv[item["nombre"]] = inv.get(item["nombre"], 0) + 1
        self.add_history(ctx.guild.id, f"🛒 {ctx.author.display_name} compró **{item['nombre']}** por {_fmt(item['precio'])} {self.currency}")
        await ctx.send(f"✅ Compraste **{item['nombre']}** por **{_fmt(item['precio'])} {self.currency}**.")

    @commands.command(name="inventario", aliases=["inv"])
    async def cmd_inventario(self, ctx: commands.Context, member: discord.Member | None = None):
        g = self.gdata(ctx.guild.id)
        m = member or ctx.author
        inv = g["inventories"].get(str(m.id), {})
        if not inv:
            return await ctx.send(f"🎒 **{m.display_name}** no tiene objetos.")
        e = discord.Embed(title=f"🎒 Inventario de {m.display_name}", color=0x3498DB)
        for k, v in inv.items():
            e.add_field(name=k, value=f"×{v}", inline=True)
        await ctx.send(embed=e)

    @commands.command(name="usar")
    async def cmd_usar(self, ctx: commands.Context, *, item_name: str):
        """Usa items con efecto inmediato (si aplica)."""
        g = self.gdata(ctx.guild.id)
        sid = str(ctx.author.id)
        inv = g["inventories"].get(sid, {})
        if inv.get(item_name, 0) <= 0:
            return await ctx.send("❌ No tienes ese objeto.")
        # Efectos de ejemplo instantáneo
        if item_name == "Amuleto":
            # Buff pasivo (ya aplicado en apuestas). Usar no gasta.
            return await ctx.send("🍀 El **Amuleto** es pasivo, no se consume al usarlo.")
        if item_name == "Chip Neural":
            return await ctx.send("🧠 El **Chip Neural** es pasivo, no se consume al usarlo.")
        if item_name == "Dron Minero":
            return await ctx.send("⛏️ El **Dron Minero** es pasivo, no se consume al usarlo.")
        if item_name == "Candado":
            return await ctx.send("🔒 El **Candado** es pasivo (defensivo), no se consume.")
        if item_name == "Blindaje":
            return await ctx.send("🛡️ El **Blindaje** es pasivo, no se consume.")
        # Cosméticos / sin consumo
        if item_name in {"Maletín", "Nave Espacial", "Castillo", "Planeta", "Espada Láser"}:
            return await ctx.send(f"✨ **{item_name}** es un objeto pasivo/cosmético. ¡Luce genial!")
        # Por defecto, no se consume
        await ctx.send("ℹ️ Ese objeto no tiene uso activo o no se consume.")

    @commands.command(name="vender")
    async def cmd_vender(self, ctx: commands.Context, item_name: str, cantidad: int = 1):
        g = self.gdata(ctx.guild.id)
        sid = str(ctx.author.id)
        inv = g["inventories"].get(sid, {})
        if cantidad <= 0:
            return await ctx.send("❌ Cantidad inválida.")
        if inv.get(item_name, 0) < cantidad:
            return await ctx.send("❌ No tienes suficientes unidades de ese objeto.")
        item = next((i for i in self.shop if i["nombre"].lower() == item_name.lower()), None)
        if not item:
            return await ctx.send("❌ Ese objeto no se puede vender aquí.")
        # Valor de venta 50%
        ingreso = (item["precio"] * cantidad) // 2
        inv[item_name] -= cantidad
        if inv[item_name] <= 0:
            del inv[item_name]
        g["balances"][sid] = g["balances"].get(sid, 0) + ingreso
        self.add_history(ctx.guild.id, f"💱 {ctx.author.display_name} vendió {cantidad}× {item_name} por {_fmt(ingreso)} {self.currency}")
        await ctx.send(f"✅ Vendiste **{cantidad}× {item_name}** por **{_fmt(ingreso)} {self.currency}**.")

    # ========== Crimen ==========
    @commands.command(name="crime")
    async def cmd_crime(self, ctx: commands.Context, member: discord.Member | None = None):
        g = self.gdata(ctx.guild.id)
        cd = self.check_cooldown(ctx.author.id, "crime", 900)
        if cd > 0:
            return await ctx.send(f"⏳ Espera **{format_time(cd)}** para otro crimen.")
        sid = str(ctx.author.id)
        bal_self = g["balances"].get(sid, 0)

        if member is None:
            base_success = 0.5
            if self.has_item(g, sid, "Amuleto"):
                base_success += 0.1
            if random.random() < base_success:
                gain = random.randint(1500, 4200)
                if self.has_item(g, sid, "Nave Espacial"):
                    gain = int(gain * 1.2)
                g["balances"][sid] = bal_self + gain
                self.add_history(ctx.guild.id, f"💣 {ctx.author.display_name} crimen global: +{_fmt(gain)} {self.currency}")
                return await ctx.send(f"✅ Crimen global exitoso: +**{_fmt(gain)} {self.currency}**.")
            else:
                loss = random.randint(500, 1800)
                if self.has_item(g, sid, "Blindaje"):
                    loss = int(loss * 0.8)
                loss = min(loss, bal_self)
                g["balances"][sid] = bal_self - loss
                self.add_history(ctx.guild.id, f"🚔 {ctx.author.display_name} falló crimen global: -{_fmt(loss)} {self.currency}")
                return await ctx.send(f"❌ Te pillaron: -**{_fmt(loss)} {self.currency}**.")

        if member.id == ctx.author.id:
            return await ctx.send("❌ No puedes robarte a ti mismo.")
        tgt_sid = str(member.id)
        bal_tgt = g["balances"].get(tgt_sid, 0)
        if bal_tgt <= 0:
            return await ctx.send("❌ Esa persona no tiene dinero.")
        protected = self.has_item(g, tgt_sid, "Candado")
        base_success = 0.6 if not protected else 0.4
        if self.has_item(g, sid, "Amuleto"):
            base_success += 0.1

        if random.random() < self.modify_chance(base_success, 0.0):
            amount = random.randint(800, min(2800, bal_tgt))
            g["balances"][sid] = bal_self + amount
            g["balances"][tgt_sid] = bal_tgt - amount
            self.add_history(ctx.guild.id, f"🦹 {ctx.author.display_name} robó {_fmt(amount)} {self.currency} a {member.display_name}")
            return await ctx.send(f"✅ Robaste **{_fmt(amount)} {self.currency}** a **{member.display_name}**.")
        else:
            penalty = random.randint(500, 1300)
            if self.has_item(g, sid, "Blindaje"):
                penalty = int(penalty * 0.8)
            penalty = min(penalty, bal_self)
            g["balances"][sid] = bal_self - penalty
            self.add_history(ctx.guild.id, f"🚨 {ctx.author.display_name} falló robo a {member.display_name}: -{_fmt(penalty)} {self.currency}")
            return await ctx.send(f"❌ Te pillaron: -**{_fmt(penalty)} {self.currency}**.")

    # ========== Juegos ==========
    @commands.command(name="apostar")
    async def cmd_apostar(self, ctx: commands.Context, cantidad: int):
        g = self.gdata(ctx.guild.id)
        sid = str(ctx.author.id)
        if cantidad <= 0:
            return await ctx.send("❌ Cantidad inválida.")
        bal = g["balances"].get(sid, 0)
        if cantidad > bal:
            return await ctx.send("❌ No tienes suficiente.")
        win_chance = 0.5
        if self.has_item(g, sid, "Amuleto"):
            win_chance += 0.1
        if random.random() < win_chance:
            g["balances"][sid] = bal + cantidad
            self.add_history(ctx.guild.id, f"🎲 {ctx.author.display_name} ganó {_fmt(cantidad)} {self.currency} apostando")
            return await ctx.send(f"✅ Ganaste **{_fmt(cantidad)} {self.currency}**.")
        else:
            g["balances"][sid] = bal - cantidad
            self.add_history(ctx.guild.id, f"🎲 {ctx.author.display_name} perdió {_fmt(cantidad)} {self.currency} apostando")
            return await ctx.send(f"❌ Perdiste **{_fmt(cantidad)} {self.currency}**.")

    @commands.command(name="slots")
    async def cmd_slots(self, ctx: commands.Context, cantidad: int):
        g = self.gdata(ctx.guild.id)
        sid = str(ctx.author.id)
        if cantidad <= 0:
            return await ctx.send("❌ Cantidad inválida.")
        bal = g["balances"].get(sid, 0)
        if cantidad > bal:
            return await ctx.send("❌ No tienes suficiente.")
        symbols = ["🍒", "🍋", "🔔", "⭐", "7️⃣"]
        roll = [random.choice(symbols) for _ in range(3)]
        if len(set(roll)) == 1:
            gain = cantidad * 5
            g["balances"][sid] = bal + gain
            self.add_history(ctx.guild.id, f"🎰 {ctx.author.display_name} {''.join(roll)} ganó {_fmt(gain)} {self.currency}")
            return await ctx.send(f"✅ {''.join(roll)} ¡Jackpot! +**{_fmt(gain)} {self.currency}**")
        else:
            g["balances"][sid] = bal - cantidad
            self.add_history(ctx.guild.id, f"🎰 {ctx.author.display_name} {''.join(roll)} perdió {_fmt(cantidad)} {self.currency}")
            return await ctx.send(f"❌ {''.join(roll)} Perdiste **{_fmt(cantidad)} {self.currency}**")

    @commands.command(name="dados")
    async def cmd_dados(self, ctx: commands.Context, cantidad: int):
        g = self.gdata(ctx.guild.id)
        sid = str(ctx.author.id)
        if cantidad <= 0:
            return await ctx.send("❌ Cantidad inválida.")
        bal = g["balances"].get(sid, 0)
        if cantidad > bal:
            return await ctx.send("❌ No tienes suficiente.")
        roll = random.randint(1, 6)
        if roll >= 4:
            gain = cantidad
            g["balances"][sid] = bal + gain
            self.add_history(ctx.guild.id, f"🎲 {ctx.author.display_name} tiró {roll} y ganó {_fmt(gain)} {self.currency}")
            return await ctx.send(f"✅ Sacaste **{roll}**. +**{_fmt(gain)} {self.currency}**")
        else:
            g["balances"][sid] = bal - cantidad
            self.add_history(ctx.guild.id, f"🎲 {ctx.author.display_name} tiró {roll} y perdió {_fmt(cantidad)} {self.currency}")
            return await ctx.send(f"❌ Sacaste **{roll}**. -**{_fmt(cantidad)} {self.currency}**")

    # ========== Duelo ==========
    @commands.command(name="duelo")
    async def cmd_duelo(self, ctx: commands.Context, member: discord.Member, cantidad: int):
        if member.id == ctx.author.id:
            return await ctx.send("❌ No puedes retarte a ti mismo.")
        g = self.gdata(ctx.guild.id)
        sA = str(ctx.author.id)
        sB = str(member.id)
        if cantidad <= 0:
            return await ctx.send("❌ Cantidad inválida.")
        balA = g["balances"].get(sA, 0)
        balB = g["balances"].get(sB, 0)
        if balA < cantidad or balB < cantidad:
            return await ctx.send("❌ Alguno no tiene suficiente para el duelo.")
        pA = 0.5
        if self.has_item(g, sA, "Espada Láser"):
            pA += 0.15
        if self.has_item(g, sB, "Espada Láser"):
            pA -= 0.15
        pA = self.modify_chance(pA, 0.0)
        if random.random() < pA:
            g["balances"][sA] = balA + cantidad
            g["balances"][sB] = balB - cantidad
            self.add_history(ctx.guild.id, f"🤺 {ctx.author.display_name} ganó el duelo a {member.display_name} (+{_fmt(cantidad)} {self.currency})")
            return await ctx.send(f"✅ Ganaste el duelo a **{member.display_name}**. +**{_fmt(cantidad)} {self.currency}**")
        else:
            g["balances"][sA] = balA - cantidad
            g["balances"][sB] = balB + cantidad
            self.add_history(ctx.guild.id, f"🤺 {member.display_name} ganó el duelo a {ctx.author.display_name} (+{_fmt(cantidad)} {self.currency})")
            return await ctx.send(f"❌ Perdiste el duelo contra **{member.display_name}**. -**{_fmt(cantidad)} {self.currency}**")

    # ========== Social / Ranking / Historial ==========
    @commands.command(name="pay")
    async def cmd_pay(self, ctx: commands.Context, member: discord.Member, cantidad: int):
        if member.id == ctx.author.id:
            return await ctx.send("❌ No puedes pagarte a ti mismo.")
        g = self.gdata(ctx.guild.id)
        sid = str(ctx.author.id)
        tid = str(member.id)
        if cantidad <= 0:
            return await ctx.send("❌ Cantidad inválida.")
        bal = g["balances"].get(sid, 0)
        if cantidad > bal:
            return await ctx.send("❌ No tienes suficiente.")
        g["balances"][sid] = bal - cantidad
        g["balances"][tid] = g["balances"].get(tid, 0) + cantidad
        self.add_history(ctx.guild.id, f"💸 {ctx.author.display_name} transfirió {_fmt(cantidad)} {self.currency} a {member.display_name}")
        await ctx.send(f"✅ Enviado **{_fmt(cantidad)} {self.currency}** a **{member.display_name}**.")

    @commands.command(name="top")
    async def cmd_top(self, ctx: commands.Context):
        g = self.gdata(ctx.guild.id)
        if not g["balances"]:
            return await ctx.send("🏆 No hay datos aún.")
        ranking = sorted(g["balances"].items(), key=lambda kv: kv[1], reverse=True)[:10]
        lines = []
        for i, (uid, bal) in enumerate(ranking, start=1):
            member = ctx.guild.get_member(int(uid)) or self.bot.get_user(int(uid))
            name = member.display_name if isinstance(member, discord.Member) else (member.name if member else f"Usuario {uid}")
            lines.append(f"**{i}.** {name} — **{_fmt(bal)} {self.currency}**")
        e = discord.Embed(title="🏆 Top ricos del servidor", description="\n".join(lines), color=0xF1C40F)
        await ctx.send(embed=e)

    @commands.command(name="historial")
    async def cmd_historial(self, ctx: commands.Context):
        g = self.gdata(ctx.guild.id)
        if not g["history"]:
            return await ctx.send("📜 Sin historial.")
        e = discord.Embed(title="📜 Últimas acciones", description="\n".join(g["history"][-15:]), color=0x95A5A6)
        await ctx.send(embed=e)

    # ========== Misiones ==========
    @commands.command(name="mision")
    async def cmd_mision(self, ctx: commands.Context):
        """Misiones rápidas con recompensas y cooldown."""
        g = self.gdata(ctx.guild.id)
        cd = self.check_cooldown(ctx.author.id, "mision", 1800)
        if cd > 0:
            return await ctx.send(f"⏳ Aún en recuperación. Espera **{format_time(cd)}** para nueva misión.")
        sid = str(ctx.author.id)
        base_reward = random.randint(2200, 4200)
        if self.has_item(g, sid, "Nave Espacial"):
            base_reward = int(base_reward * 1.2)
        # Rare bonus
        if random.random() < 0.1:
            base_reward = int(base_reward * 1.8)
            bonus_text = " 🎖️ *¡Misión Épica!*"
        else:
            bonus_text = ""
        g["balances"][sid] = g["balances"].get(sid, 0) + base_reward
        self.add_history(ctx.guild.id, f"🛰️ {ctx.author.display_name} completó una misión y ganó **{_fmt(base_reward)} {self.currency}**{bonus_text}")
        await ctx.send(f"🛰️ Misión completada: +**{_fmt(base_reward)} {self.currency}**{bonus_text}")

    # ========== Admin (opcional) ==========
    @commands.command(name="logs")
    # Comando disponible para todos los usuarios
    async def logs_cmd(self, ctx):
        await ctx.send("\n".join(self.logs[-10:]) or "Sin logs.")

    @commands.command(name="additem")
    @commands.has_permissions(administrator=True)
    async def additem(self, ctx, nombre: str, precio: int, *, desc: str):
        self.shop.append({"nombre": nombre, "precio": precio, "desc": desc})
        self._debounce_save()
        await ctx.send("✅ Artículo agregado a la tienda.")

    @commands.command(name="delitem")
    @commands.has_permissions(administrator=True)
    async def delitem(self, ctx, *, nombre: str):
        before = len(self.shop)
        self.shop = [i for i in self.shop if i["nombre"].lower() != nombre.lower()]
        self._debounce_save()
        if len(self.shop) < before:
            await ctx.send("✅ Artículo eliminado de la tienda.")
        else:
            await ctx.send("❌ Ese artículo no existe.")


async def setup(bot: commands.Bot):
    _ensure_guild(0)  # asegura estructura en JSON
    await bot.add_cog(Economia(bot))
    print("✅ Cog de economía cargado.")