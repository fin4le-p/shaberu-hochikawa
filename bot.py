import os
from os.path import join, dirname

import discord
from discord import app_commands
from discord.ext import commands
from dotenv import load_dotenv

# =========================
# 設定
# =========================
BASE_DIR = dirname(__file__)
dotenv_path = join(BASE_DIR, ".env")
load_dotenv(dotenv_path)

TOKEN = os.environ.get("DEV_TOKEN")

# 0.mp3 ~ allSound.mp3 まで対応させる
ALL_SOUND = 220  # 必要に応じて 220 などに変えてね
VOICE_DIR = os.path.join(BASE_DIR, "voice")


class HoshikawaBot(commands.Bot):
    def __init__(self):
        intents = discord.Intents.default()
        # 音声関係のイベントを受け取るには voice_states が必要
        intents.voice_states = True

        # prefix はほぼ使わないが、何かしら必要なので "!" にしておく
        super().__init__(command_prefix="!", intents=intents)

    async def setup_hook(self) -> None:
        # スラッシュコマンドを同期
        # 開発中は guild_ids を指定した方が早いけど、ここではグローバル同期
        await self.tree.sync()
        print("スラッシュコマンドを同期しました。")


bot = HoshikawaBot()


# =========================
# /list コマンド
# =========================
@bot.tree.command(name="list", description="コマンドリストを表示するよ！使い方もわかるからね！")
async def list_command(interaction: discord.Interaction):
    msg = (
        "ボイスの一覧，利用規約は下から見てね！\n"
        "使い方：https://sara-hoshikawa.com/bot/"
    )
    await interaction.response.send_message(msg)


# =========================
# /s コマンド
# =========================
@bot.tree.command(name="s", description="ほちかわとおしゃべりできるよ！")
@app_commands.describe(no="再生したい音声の番号を入力してね！")
async def s_command(interaction: discord.Interaction, no: int):
    # 範囲外チェック
    if no < 0 or no > ALL_SOUND:
        await interaction.response.send_message("その番号は使えないよ！", ephemeral=True)
        return

    # VC に入っているかチェック
    if interaction.user.voice is None or interaction.user.voice.channel is None:
        await interaction.response.send_message("ボイスちゃんねるに接続してないよ？", ephemeral=True)
        return

    voice_channel = interaction.user.voice.channel
    guild = interaction.guild

    if guild is None:
        await interaction.response.send_message("ボイスチャンネルでしか使えないよ！", ephemeral=True)
        return

    # 既に接続しているかどうか
    voice_client: discord.VoiceClient | None = guild.voice_client

    if voice_client is None:
        # 未接続なら接続
        voice_client = await voice_channel.connect()
    else:
        # 接続済みで別チャンネルなら移動
        if voice_client.channel != voice_channel:
            await voice_client.move_to(voice_channel)

    # まだ再生中じゃないときだけ再生
    if voice_client.is_playing():
        await interaction.response.send_message("まだ喋ってるから，終わったら入力してね！", ephemeral=True)
        return

    audio_path = os.path.join(VOICE_DIR, f"{no}.mp3")
    if not os.path.isfile(audio_path):
        await interaction.response.send_message("その番号のボイスファイルが見つからないよ！", ephemeral=True)
        return

    # FFmpeg がパスに通っている前提
    source = discord.FFmpegPCMAudio(audio_path)
    voice_client.play(source)

    await interaction.response.send_message(f"{no}番再生中♪")


# =========================
# /leave コマンド
# =========================
@bot.tree.command(name="leave", description="切断するよ！")
async def leave_command(interaction: discord.Interaction):
    guild = interaction.guild
    if guild is None:
        await interaction.response.send_message("ボイスチャンネルでしか使えないよ！", ephemeral=True)
        return

    voice_client: discord.VoiceClient | None = guild.voice_client
    if voice_client is None or not voice_client.is_connected():
        await interaction.response.send_message("接続してないよ？", ephemeral=True)
        return

    await voice_client.disconnect()
    await interaction.response.send_message("またほちかわと遊んでね！")


# =========================
# メイン
# =========================
def main():
    if not TOKEN:
        raise RuntimeError("DEV_TOKEN が .env に設定されていないよ！")

    bot.run(TOKEN)


if __name__ == "__main__":
    main()
