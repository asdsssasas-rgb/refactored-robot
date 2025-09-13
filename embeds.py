import discord

def embedInformation(text):
    return discord.Embed(description=text, color=0x00ffe7)

def embedAdvertencia(color, user, text):
    return discord.Embed(description=f"{user}\n{text}", color=color)
