import logging
import math
import time
from datetime import UTC, datetime
from importlib.metadata import version as package_version

import aiohttp
import discord
from discord import app_commands
from discord.ext import commands, tasks

from cogs.custom_commands import CustomCommands
from cogs.dndbeyond import DndBeyond
from cogs.general import General
from cogs.monster_hunter import MonsterHunter
from cogs.music import Music
from cogs.who_wrote_it import WhoWroteIt
from config import CONFIG
from event_handler import voice_handler
from healthcheck import server
from storage import database
from utility import machine, utility

utility.configure_logging()
logger = logging.getLogger("yami")

version = package_version("yami-bot")
default_guild = discord.Object(id=CONFIG.default_guild_id)
start_message = f"v{version} {CONFIG.start_message}"


class Yami(commands.Bot):
    def __init__(self) -> None:
        intents = discord.Intents.none()
        intents.guilds = True
        intents.voice_states = True
        intents.message_content = True  # WhoWroteIt reads the content of old messages
        # privileged, for the dashboard: member joins/leaves and online/offline
        intents.members = True
        intents.presences = True
        super().__init__(
            command_prefix=commands.when_mentioned,
            intents=intents,
            activity=discord.Game(CONFIG.play_message),
        )
        self.started_date = datetime.now(UTC)
        self.started_time = time.monotonic()
        self.default_channel: discord.TextChannel | None = None

    async def login(self, token: str) -> None:
        # the home router drops many DNS queries, a single slow lookup (5-10s) misses
        # Discord's 3s interaction window, so resolve discord.com once and keep it
        self.http.connector = aiohttp.TCPConnector(limit=0, ttl_dns_cache=None)
        await super().login(token)

    async def setup_hook(self) -> None:
        """runs once before connecting, unlike on_ready which fires again after reconnects"""
        for cog in (General(self), Music(), CustomCommands(), MonsterHunter(), WhoWroteIt(), DndBeyond(self)):
            await self.add_cog(cog)
        self.tree.on_error = on_app_command_error

        database.open_database(CONFIG.database_path)
        database.record_event("startup", detail=version)
        self.record_status.start()

        await server.start_healthcheck(self)
        self.loop.create_task(self.sync_commands())
        self.loop.create_task(self.announce_start())

    async def sync_commands(self) -> None:
        """in the background, because discord rate limits syncs and startup should not wait for that"""
        # guild commands show up instantly, global ones can take an hour
        self.tree.copy_global_to(guild=default_guild)
        try:
            synced = await self.tree.sync(guild=default_guild)
            logger.info("Synced %s commands", len(synced))
        except discord.HTTPException:
            logger.exception("Could not sync commands, is the bot invited with the applications.commands scope?")

    async def announce_start(self) -> None:
        await self.wait_until_ready()
        channel = self.get_channel(CONFIG.default_channel_id)
        if not isinstance(channel, discord.TextChannel):
            logger.error("No channel with id %s found!", CONFIG.default_channel_id)
            return
        self.default_channel = channel
        logger.info("defaultChannel: %s", channel.name)

        await channel.send(start_message)
        logger.info("Bot has started, with %s users in %s guilds.", len(self.users), len(self.guilds))
        logger.info("Startup time: %sms", round((time.monotonic() - self.started_time) * 1000))

    @tasks.loop(seconds=CONFIG.status_interval_seconds)
    async def record_status(self) -> None:
        """a sample per interval, the dashboard shows the bot as offline when samples stop"""
        if not self.is_ready():
            return
        latency_ms = self.latency * 1000 if math.isfinite(self.latency) else None
        database.record_status(latency_ms, len(self.guilds), len(self.users), machine.read_machine_stats())

    async def on_presence_update(self, before: discord.Member, after: discord.Member) -> None:
        # fires once per shared guild, only count the default one
        if after.guild.id != CONFIG.default_guild_id:
            return
        was_online = before.status != discord.Status.offline
        is_online = after.status != discord.Status.offline
        if was_online == is_online:
            return
        database.record_event("presence_online" if is_online else "presence_offline", user=after.name)

    async def on_member_join(self, member: discord.Member) -> None:
        logger.info("Member %s joined %s", member.name, member.guild.name)
        database.record_event("member_join", user=member.name, detail=member.guild.name)

    async def on_member_remove(self, member: discord.Member) -> None:
        logger.info("Member %s left %s", member.name, member.guild.name)
        database.record_event("member_leave", user=member.name, detail=member.guild.name)

    async def on_voice_state_update(
        self, member: discord.Member, old_voice_state: discord.VoiceState, new_voice_state: discord.VoiceState
    ) -> None:
        """Event for logging voiceChannel updates"""
        if self.default_channel is None:
            return
        await voice_handler.handle_event_logging(member, old_voice_state, new_voice_state, self.default_channel)

    async def on_app_command_completion(
        self, interaction: discord.Interaction, command: app_commands.Command | app_commands.ContextMenu
    ) -> None:
        """command logging for error trace"""
        logger.info("Event trigger command: </%s> by %s", command.qualified_name, interaction.user.name)
        database.record_event("command", user=interaction.user.name, detail=command.qualified_name)

    async def on_error(self, event: str, *args: object, **kwargs: object) -> None:
        logger.exception("An generic error haz okuued in %s", event)
        database.record_event("error", detail=f"An generic error haz okuued in {event}")


async def on_app_command_error(interaction: discord.Interaction, error: app_commands.AppCommandError) -> None:
    command = interaction.command.name if interaction.command else "unknown"
    logger.error("Error in command /%s", command, exc_info=error)
    database.record_event("error", user=interaction.user.name, detail=f"Error in command /{command}: {error}")

    message = "Something went wrong :("
    try:
        if interaction.response.is_done():
            await interaction.followup.send(message, ephemeral=True)
        else:
            await interaction.response.send_message(message, ephemeral=True)
    except discord.NotFound:
        # the interaction already expired, nobody to tell anymore
        logger.warning("Could not report error for /%s, interaction expired", command)


if __name__ == "__main__":
    logger.info("PreLogin")
    # log_handler=None: keep our logging configuration instead of discord.py's default
    Yami().run(CONFIG.discord_token, log_handler=None)
