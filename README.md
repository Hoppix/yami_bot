# Yami 🌙

A Discord bot for our server, written in Python with [discord.py](https://discordpy.readthedocs.io/).
It's a pastime project, so the features are a bit all over the place. :)

![](yami_image.png)

## ✨ Features

Everything is a slash command, type `/` in Discord to see them with their options.

### Commands

| Command | What it does |
|---|---|
| `/help` | Lists all commands |
| `/play <link or search>` | Joins your voice channel and plays the audio, with a ⏹️ button to stop |
| `/stop` | Stops playback and leaves the channel |
| `/youtubesearch <query>` | Replies with the first matching video |
| `/uptime` | How long Yami has been running |
| `/giverole <role>` | Gives you a role, if it's not above your highest one |
| `/dndposts` | DnDBeyond posts from the last 7 days |

### 🎮 WhoWroteIt

`/wwi start @player1 @player2 ...` starts a game in the current channel. Yami picks an old message (more than 5 words,
no links) from one of the players and everyone guesses who wrote it with the buttons below it.
The first correct guess wins. `/wwi abort` stops a running game.

### 📝 Custom commands

| Command | What it does |
|---|---|
| `/custom add <name> <text>` | Creates a command which replies with the text |
| `/custom run <name>` | Runs it, the names autocomplete |
| `/custom delete <name>` | Deletes it again |
| `/custom list` | Lists all custom commands |

### 🐉 Monster Hunter World

| Command | What it does |
|---|---|
| `/mh weaponstrength` | Average damage per hit against a generic target |
| `/mh weaponcompare` | Which of two weapons is better, and by how much |
| `/mh motionvalues <weapon>` | Motion values for every attack of a weapon type |
| `/mh kiranico [category] [name]` | Link to [Kiranico](https://mhworld.kiranico.com) |
| `/mh armorsets` | Link to the armor set spreadsheet |

### In the background

- 🔊 Announces when someone joins, leaves or switches a voice channel
- 📜 Checks DnDBeyond every 12 hours and posts articles it hasn't posted yet
- 🩺 Health endpoint on `:8080/actuator/health`, `503` when the bot lost its Discord connection
- 📊 Records commands, errors, voice, presence and member events plus a status sample per minute in SQLite
  (`/tmp/yami/db/yami.db`), shown by the Grafana dashboard on `:3001` (`grafana/`)

## 🛠️ Development

You need Python 3.14, [uv](https://docs.astral.sh/uv/), and ffmpeg (for voice).

```bash
uv sync
uv run --env-file .env src/bot.py # run the bot
uv run pytest                     # tests
uv run ruff check src test        # lint, CI also runs ruff format --check
```

The server setup (guild and channel ids, messages, paths, health check) lives in `src/config.py`.
The token goes into a gitignored `.env` in the repo root:

```bash
DISCORDTOKEN=your discord bot token
```

In the Discord developer portal, enable the **Message Content** (WhoWroteIt reads old messages), **Server Members**
and **Presence** intents (dashboard events), and invite the
bot with the `bot` and `applications.commands` scopes. The commands are synced to `default_guild_id` on startup.
Use a separate test bot for local development.

## 🚀 Deployment

Work happens on `dev`. A PR into `main` (protected, needs green CI) deploys:

1. `publish.yml` builds the arm64 image, bumps the patch version from the last `vX.Y.*` tag and pushes it to
   `ghcr.io/hoppix/yami_bot` as `:prod`, `:<version>` and `:<commit>`
2. The Raspberry Pi pulls `:prod` every 5 minutes and restarts Yami, see `deploy/docker-compose.yml`.
   The prod token lives next to it in `config/.env`, the Grafana admin password in `config/grafana_admin_password`
3. The same run publishes the dashboard image `ghcr.io/hoppix/yami_bot-grafana`, served on `http://yami:3001`

The dashboard is code: edit `grafana/dashboards/yami.json`, the tests run every panel query against a seeded database.

Major and minor versions are bumped by hand with `uv version --bump minor` (or `major`).

## 🔗 Sources

[Kiranico](https://mhworld.kiranico.com) · [DnDBeyond](https://www.dndbeyond.com) · [yt-dlp](https://github.com/yt-dlp/yt-dlp)

## 👥 Authors

@IrateGod Irate#0002 <br />
@Rathalos93 Wolf#4328 <br />
@Hoppix Hoppix#6723
