import logging
from datetime import UTC, datetime

import discord

logger = logging.getLogger(__name__)


class Moderator:
    YAMI_URL = "https://github.com/Hoppix/yami_bot"
    YAMI_NAME = "Yami"
    GAME_COLOR = 0x5D086E
    ERROR_COLOR = 0x6E000B
    GAME_TITLE = "WhoWroteIt?"

    @staticmethod
    def _game_embed(content: str, color: int, channel: discord.TextChannel) -> discord.Embed:
        embed = discord.Embed(
            color=color,
            title=Moderator.GAME_TITLE,
            description=content,
            timestamp=datetime.now(UTC),
        )
        icon_url = channel.guild.me.display_avatar.url
        embed.set_author(name=Moderator.YAMI_NAME, icon_url=icon_url, url=Moderator.YAMI_URL)
        embed.set_footer(text=Moderator.YAMI_NAME, icon_url=icon_url)
        return embed

    @staticmethod
    async def send_default_game_message(
        content: str, target_channel: discord.TextChannel, view: discord.ui.View | None = None
    ) -> discord.Message:
        logger.info(content)
        embed = Moderator._game_embed(content, Moderator.GAME_COLOR, target_channel)
        if view is None:
            return await target_channel.send(embed=embed)
        return await target_channel.send(embed=embed, view=view)

    @staticmethod
    async def send_question_message(
        content: str, message_count: int, target_channel: discord.TextChannel, view: discord.ui.View
    ) -> discord.Message:
        question = f"Who wrote this message?\n '{content}'"
        logger.info(question)
        embed = Moderator._game_embed(question, Moderator.GAME_COLOR, target_channel)
        embed.add_field(name="Game data:", value=f"{message_count} messages")
        return await target_channel.send(embed=embed, view=view)

    @staticmethod
    def start_game_embed(channel: discord.TextChannel, members: list[discord.Member]) -> discord.Embed:
        member_mentions = " ".join(member.mention for member in members)
        content = f"Starting game with members: {member_mentions} in channel: {channel.mention}"
        logger.info(content)
        return Moderator._game_embed(content, Moderator.GAME_COLOR, channel)

    @staticmethod
    async def send_result_message(
        winners: list[discord.Member | discord.User],
        answer: discord.Message,
        channel: discord.TextChannel,
        target_channel: discord.TextChannel,
    ) -> None:
        content = (
            f"{answer.author.mention} wrote this at "
            f"{answer.created_at.strftime('%a %b %d %Y')} in {channel.mention}\n"
            f"[Jump to message]({answer.jump_url})"
        )
        logger.info(content)
        if not winners:
            embed = Moderator._game_embed(f"Nobody got it! {content}", Moderator.ERROR_COLOR, target_channel)
            await target_channel.send(embed=embed)
            return

        embed = Moderator._game_embed(f"Correct! {content}", Moderator.GAME_COLOR, target_channel)
        embed.add_field(name="Winners:", value=" ".join(winner.mention for winner in winners))
        await target_channel.send(embed=embed)

    @staticmethod
    async def send_abort_game_message(target_channel: discord.TextChannel) -> None:
        content = "Game aborted!"
        logger.info(content)
        await target_channel.send(embed=Moderator._game_embed(content, Moderator.ERROR_COLOR, target_channel))

    @staticmethod
    async def send_game_error_message(content: str, target_channel: discord.TextChannel) -> None:
        logger.error(content)
        await target_channel.send(embed=Moderator._game_embed(content, Moderator.ERROR_COLOR, target_channel))
