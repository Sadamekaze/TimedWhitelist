# TimedWhitelist

Give players temporary access to a Calcite server with the built-in whitelist. For example, `/twl add Alex 1 day 2 hours` grants Alex access for 26 hours. Tested with Minecraft Java 26.4.1.

## Install

[Download the latest release](https://github.com/Sadamekaze/TimedWhitelist/releases/latest)

Copy the WASM bundle `timed_whitelist.calcite` into `plugins/`. Merge this into `plugins/capabilities.toml`.

```toml
[plugins.timed_whitelist]
grant = ["commands", "events", "console", "persistence", "whole_world"]
```

Set white-list=true in server.properties. Keep your preferred empty-server pause and whitelist enforcement settings. On upgrade, add whole_world to the existing grant so the player_join handler can request console commands. Restart and confirm the plugin loads. The plugin never switches the built-in whitelist on by itself.

Use the console (omit the slash) or an operator at level 3 or above with timed_whitelist.admin.

- /twl add Alice 1 day 2 hours, 2 minutes, 2 seconds
- /twl add Bob 2 second
- /twl add Alex 1d 2h 2m 2s
- /twl check Alice
- /twl list
- /twl remove Alice

Use positive whole numbers up to 3650 days total. Names allow 1-16 ASCII letters, digits or underscores. A repeat add resets the deadline from now. Giving an already permanent member a timer converts their entry to temporary. Keep permanent members separate. Manual edits with vanilla commands do not update timers.

## Global time zone

Calcite creates plugins/timed_whitelist/config.toml on first start. The plugin reads the server clock. WASM displays deadlines in UTC by default because the server OS time zone is unavailable.

```toml
timezone = "UTC"
```

To override the setting for all players, replace the value with "UTC", "UTC+8", "UTC-5" or "UTC+05:30". Fixed offsets up to 14 hours are supported. Unknown values and the legacy "server" option use UTC. Restart after editing.

Deadlines use YYMMDD-HHMMSS (years 2000-2099). Each record stores its original offset. Existing records without an offset use their previous WITA offset of UTC+8. Changing timezone updates the display of existing grants without changing their expiry. A separate millisecond field preserves the full duration. Existing Unix millisecond entries migrate automatically. The clock continues through pauses and shutdowns. Up to 512 timers are stored. Every five active ticks and on /twl commands the plugin processes up to eight expired grants. A join also checks that player immediately. While paused or stopped, the built-in list may retain expired entries until one of these checks runs. The join check runs after admission and can briefly admit the player before the kick.

Calcite queues built-in whitelist commands without returning the result. Check /whitelist list and console output after changes, especially for unknown or renamed online accounts. /twl list shows requested timers. A failed removal, disabling the plugin or losing its data can leave a built-in whitelist entry in place. Remove timers before uninstalling.

## Build from source

Use Calx 0.1.0-nightly.202612220241 and the Calcite v1.0.0 SDK. Run these commands from the repository root with the Calcite executable on PATH.

```sh
git clone --depth 1 --branch v1.0.0 --sparse https://github.com/ellipog/calcite.git .build
git -C .build sparse-checkout set plugins/sdk
calx check src/timed_whitelist.calx
calx build --target wasm32 --release src/timed_whitelist.calx -o package/plugin.wasm
mkdir -p package/assets
cp README.md package/assets/description.md
calcite --pack-plugin package
```

Rename `package.calcite` to `timed_whitelist.calcite` before installing.

## Releases

Push a tag matching the manifest version (for example, `v0.1.0`) to publish the WASM bundle, source archive and SHA256SUMS. With the repository variable `CALCITE_STUDIO_ENABLED=true` and the `CALCITE_CREATOR_KEY` secret configured, the workflow submits the release to Studio. Retry a published tag from the Studio workflow if needed.
