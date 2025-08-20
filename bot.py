import discord
from discord.ext import commands, tasks
from discord.ui import Button, View
import asyncio
import time
from datetime import datetime, timedelta

intents = discord.Intents.default()
bot = commands.Bot(command_prefix="!", intents=intents)

# Armazena timers ativos
timers = {}

# Configuração dos locais e duração dos timers (em segundos)
LOCATIONS = {
    "flecca": {"label": "🏦 Fleeca", "duration": 10800},      # 3h
    "joalheria": {"label": "💎 Joalheria", "duration": 10800}, # 3h
    "paleto": {"label": "💲 Paleto", "duration": 43200},       # 12h
    "hotel": {"label": "🏨 Hotel", "duration": 10800},         # 3h
}

# Mensagem fixa do painel de status
status_message = None


class TimerView(View):
    def __init__(self):
        super().__init__(timeout=None)
        for key, data in LOCATIONS.items():
            self.add_item(TimerButton(label=data["label"], custom_id=key, duration=data["duration"]))


class TimerButton(Button):
    def __init__(self, label, custom_id, duration):
        super().__init__(label=label, style=discord.ButtonStyle.primary, custom_id=custom_id)
        self.duration = duration

    async def callback(self, interaction: discord.Interaction):
        timer_name = self.custom_id

        # Se o timer já estiver rodando, avisa o usuário
        if timer_name in timers and timers[timer_name]["task"] and not timers[timer_name]["task"].done():
            await interaction.response.send_message(
                f"⏳ O timer **{LOCATIONS[timer_name]['label']}** já está rodando!",
                ephemeral=True
            )
            return

        # Define hora de término
        end_time = time.time() + self.duration
        timers[timer_name] = {
            "end": end_time,
            "task": asyncio.create_task(run_timer(interaction.channel, LOCATIONS[timer_name]["label"], self.duration, timer_name))
        }

        await interaction.response.send_message(
            f"✅ O timer **{LOCATIONS[timer_name]['label']}** foi iniciado por {interaction.user.mention}!",
            ephemeral=True
        )

        await atualizar_status()


async def run_timer(channel, label, duration, key):
    """Executa o timer e atualiza embed ao final."""
    await asyncio.sleep(duration)

    # Libera o local
    timers[key] = None

    # Envia aviso de disponibilidade
    await channel.send(f"🚨 @everyone A **{label}** está **disponível** para puxar!")

    # Atualiza embed
    await atualizar_status()


async def atualizar_status():
    """Atualiza o embed fixo com status e tempo restante."""
    global status_message

    embed = discord.Embed(
        title="📊 Painel de Status dos Locais",
        description="Controle em tempo real de todos os timers.",
        color=discord.Color.blurple()
    )

    for loc, data in LOCATIONS.items():
        timer_info = timers.get(loc)

        if not timer_info:  # Local disponível
            embed.add_field(
                name=data['label'],
                value="🟢 **Disponível**\n`Pronto para puxar!`",
                inline=True
            )
        else:
            # Calcula tempo restante
            restante = int(timer_info["end"] - time.time())
            if restante < 0:
                restante = 0

            # Calcula horário exato de liberação
            hora_libera = datetime.now() + timedelta(seconds=restante)
            hora_formatada = hora_libera.strftime("%H:%M:%S")

            embed.add_field(
                name=data['label'],
                value=f"🔴 **Em cooldown**\n⏳ `{restante // 3600}h {(restante % 3600) // 60}m {(restante % 60)}s`\n🕒 Libera: `{hora_formatada}`",
                inline=True
            )

    embed.set_footer(text="Atualizado em tempo real • Desenvolvido por Thialy")

    if status_message:
        await status_message.edit(embed=embed, view=TimerView())


@tasks.loop(seconds=1)
async def atualizar_embed_automaticamente():
    """Atualiza o embed a cada 1 segundo."""
    await atualizar_status()


@bot.event
async def on_ready():
    global status_message
    print(f"🤖 Bot conectado como {bot.user}")

    for guild in bot.guilds:
        channel = guild.text_channels[0]

        # Cria embed inicial
        embed = discord.Embed(
            title="📊 Painel de Status dos Locais",
            description="Carregando status...",
            color=discord.Color.dark_gray()
        )

        status_message = await channel.send(
            "Clique em um botão para iniciar o timer:",
            embed=embed,
            view=TimerView()
        )

        # Atualiza o embed a cada segundo
        atualizar_embed_automaticamente.start()


import os
from dotenv import load_dotenv

load_dotenv()
TOKEN = os.getenv("DISCORD_TOKEN")

bot.run(TOKEN)

