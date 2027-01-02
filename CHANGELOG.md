# Changelog

## [Unreleased]

### Internal

- The quality scale check reads `quality_scale.yaml` with PyYAML instead of its own small parser, so a file that isn't valid YAML fails it.
- The maintainer docs say which security alerts a session can read, and the upstream compatibility table shows its Portainer row again.
- After a release, `dev` is reset only if nobody pushed to it in the meantime.

## [2.3.2] - 2026-12-31

One fix, for the links on schedules. Nothing to do before upgrading.

### Fixed

- The **Visit** link on schedules, and on the devices that group them, opens Dockhand's Schedules page. It went to an address Dockhand doesn't have.

### Internal

- CI's hassfest action updated to its newest commit; hassfest itself is unchanged.

## [2.3.1] - 2026-12-30

Links for a Dockhand that runs as a Home Assistant app. Nothing to do before upgrading; update Dockhand Cards to 2.3.1 alongside it.

### Fixed

- When Dockhand runs as a Home Assistant app that opens inside Home Assistant, the devices' **Visit** links open the app's page there instead of its internal address, which no browser can reach. Home Assistant opens an app at its start, so they land on Dockhand's dashboard rather than the exact page.

### Internal

- The README's badge row gains a **Downloads** badge (release downloads, which is how the Marketplace installs it), and the build badge is named **Build**; the quality scale badge links in full.
- The tests run with Home Assistant's own `pytest-homeassistant` package, on Home Assistant 2026.12 (2026.10 until now).

## [2.3.0] - 2026-12-19

A Dockhand **Version** sensor and Dockhand's own icon, Basque translations, clearer messages when setup can't reach Dockhand, and support for what Dockhand 1.0.61 changed. Entities no longer look deleted while the integration starts, and Home Assistant 2026.12's deprecation warnings are gone. Nothing to do before upgrading.

### Added

- Basque (Euskara) translations for the integration, thanks to @jokinzengotita ([#138](https://github.com/raetha/ha-dockhand/pull/138)).
- **Version** sensor on the Dockhand device: the Dockhand version running, for every install (the update entity needs an admin token and Docker access to Dockhand's own container). The cards' dashboard shows it as a badge.
- A Dockhand icon, `dockhand:logo`, drawn from Dockhand's own ship: the Version sensor uses it, and you can give it to any entity, card or badge that takes an icon. The integration loads it on every page of Home Assistant; the phone apps' native widgets, which don't use Home Assistant's web pages, can't show it.

### Changed

- When setup can't reach Dockhand, the message says why (host name not found, connection refused, a certificate problem, a timeout, or the HTTP status, such as 403 Forbidden from a proxy in front of Dockhand), and it's logged as a warning, since debug logging can't be turned on before setup ([#136](https://github.com/raetha/ha-dockhand/issues/136)).
- Sharper Dockhand icon and logo in Home Assistant, made from Dockhand's own SVG logo. The icon now shows the ship alone, which stays readable at the small sizes Home Assistant shows it.

### Fixed

- A container's State sensor has its own icon when the container is created, being removed or dead, and a stack's Status sensor when the stack is restarting or created, instead of the plain Docker or stack icon.
- Setup asks for the API token when the address answers 403 Forbidden without one, not only 401: a proxy in front of Dockhand, such as a Dockhand app in Home Assistant, may refuse a request without a token itself ([#114](https://github.com/raetha/ha-dockhand/issues/114)).
- A stack's Network in/out and Disk read/write sensors no longer log "state is not strictly increasing" or put false spikes in long-term statistics when one of its containers restarts ([#135](https://github.com/raetha/ha-dockhand/issues/135)). They're now state class `total`, so a restart shows as a dip; existing statistics carry on, with nothing to fix.
- No more deprecation warnings on Home Assistant 2026.12 about `DeviceInfo.get('identifiers')`, `UNDEFINED` and `UndefinedType`, which would stop the integration working in 2027.12 ([#133](https://github.com/raetha/ha-dockhand/issues/133), [#134](https://github.com/raetha/ha-dockhand/issues/134)). Older Home Assistant releases keep working.
- After a restart or reload, entities built from the 10-minute data (images, volumes, networks, schedules, git stacks, environment settings, and each container's vulnerability counts) no longer show as no longer provided, offering to delete them, until that data first arrives. The integration keeps a copy of the last complete fetch and starts from it, so they're there from the start, unavailable until the live data lands a few seconds later; Home Assistant's startup still doesn't wait for it, and the copy never causes anything to be removed.
- Docker event entities are unavailable, and the live feed isn't held open, where Dockhand doesn't send events. From Dockhand 1.0.61 that's any environment with **Activity collection** off, Hawser Edge ones included; **Metrics collection** alone no longer counts.
- With Dockhand 1.0.61 or later, an environment whose Docker host can't be reached is reported as a failed fetch (a log warning and a repair notice) instead of being read as having no containers, stacks or images, so its devices are kept however long the host stays down.

### Internal

- The registry cleanup (what Dockhand still reports, and removing the rest) moved out of `__init__.py` into its own module, `registry_cleanup.py`, unchanged.
- The README links its own files relatively again, so the Marketplace shows them from the version you're looking at (a test build included), not only once they reach `main`.
- ruff 0.17.8 and mypy 2.5.0 (Home Assistant core's), and unused imports removed from the tests, which the lint settings no longer skip outside the one file that needs it.

## [2.2.0] - 2026-12-01

### Added

- Build cache pruning (Dockhand 1.0.60 or newer), alongside the other prune controls: a **Prune build cache** button on each environment (disabled by default, like the other prune buttons), **Build cache pruning** and **Build cache prune mode** settings for Dockhand's scheduled pruning, and `build_cache` (with `all_build_cache`) in the `dockhand.prune` action.
- A **State since** sensor on each container: when it started, or when it stopped if it isn't running, so a dashboard can show how long it has been up ("3 hours ago"), and it stays right when Home Assistant restarts. Disabled by default: turn it on for every container with **State since** under **Container entities** in Configure. Dockhand's container list doesn't include these times, so they're read from each container's details, only when its state changes.
- Vulnerabilities sensors on each container, the total and each severity like the environment's, with Dockhand 1.0.59 or later and vulnerability scanning on, so you can see which containers to update first. Disabled by default: turn them on for every container with **Vulnerabilities** under **Container entities** in Configure.

### Changed

- Ready for Home Assistant 2026.12, which deprecates the way device details were put together here: no deprecation warnings about Dockhand's devices in its log.
- The Dockhand device takes the integration entry's name once you rename the entry (for example `dockhand1`), rather than always its address; Dockhand Cards use that name for global schedules and the dashboard's choice of instance.
- The entity lists under Environment, Container and Stack entities in Configure are in alphabetical order, in your language.
- No more repair while Dockhand polls for Docker events: from Dockhand 1.0.59 polling only delays them, by the poll interval (a minute by default). An ignored one is cleared too. The Data Updates docs explain the trade-off.
- Italian and Dutch use Dockhand's own words for the same things (Dockhand 1.0.60 added both languages), such as *image*, *network*, *deploy* and *prune*, so names match what you see in Dockhand.

### Fixed

- Short-lived containers (a `docker run --rm` job, a `compose run` task, the copy Dockhand keeps of a container while updating it) no longer get a device and entities that disappear moments later, each time leaving orphaned long-term statistics. A newly created container now shows up once it has been there for a minute; containers recreated under the same name, as updates and redeploys do, still show at once.
- The **Untagged** image sensor stays when an environment has no untagged images, showing 0, instead of disappearing after each image prune and coming back with the next update. Each disappearance left its long-term statistics orphaned (Spook reports these as "Orphaned long-term statistics found").
- Setup no longer accepts an address that answers with something other than Dockhand, such as Home Assistant's own page for a Dockhand app (`/app/...`), which used to leave an instance that looked set up but never showed any data. It now says the address isn't Dockhand's API, and the debug log shows what answered and why setup refused it.
- When Dockhand answers with something that isn't its API (a login page, a proxy error), the entities show as unavailable and the error says what answered, instead of everything quietly showing nothing.
- Dockhand 1.0.60's build cache prune schedules get a translated type and an Enabled switch, like image prune schedules, alongside their Run button.
- The repair for data Dockhand couldn't provide names what failed in your language (for example "Git stacks, container runtime settings") rather than internal names like `git_stacks`.

### Internal

- Type checking follows Home Assistant core's newer `truthy-bool` setting.
- The quality scale check reads Home Assistant's rule list through GitHub's API with the workflow's token in CI, and retries a rate-limited or failed download twice before failing.
- Development tools updated: Ruff 0.17.6 and Home Assistant's hassfest check.
- The manifest declares the integration's quality scale tier (Platinum, by our own assessment of `quality_scale.yaml`), shown as a badge in the README; the quality scale check fails if the declared tier stops matching the rules.
- The license names the copyright holder as Elias Hunt (raetha).

## [2.1.0] - 2026-11-20

Each container and stack now carries only its own Dockhand tags, and the Dockhand cards 2.1.0, released alongside, show a stack's tags on its containers. Update both together.

### Changed

- A stack's `tags` are now only the ones assigned to it in Dockhand. Tags its services name in their `dockhand.tags` labels stay on those containers, instead of also rolling up to the stack as in Dockhand's stacks list; compose has no labels for a whole stack. Automations or filters that matched a stack by one of its services' label tags no longer will.
- Diagnostics count each environment's tag assignments as Dockhand reports them (no names), to help with tag reports.

### Internal

- A container's tags stay its own: Dockhand Cards 2.1.0, released alongside, shows a stack's tags on its containers ([ha-dockhand-cards#108](https://github.com/raetha/ha-dockhand-cards/issues/108)), reading them from the stack.

## [2.0.1] - 2026-11-19

A fix for a regression in 2.0.0: with **Enable update entities** turned off, container devices, with their switches and buttons, kept disappearing and coming back.

### Fixed

- Container devices and their switches and buttons no longer disappear and reappear on every poll when **Enable update entities** is off ([#105](https://github.com/raetha/ha-dockhand/issues/105)).

### Internal

- A test sets the integration up under each option on its own, on and off, and checks that cleanup keeps everything setup created.
- After a release, CI resets `dev` to `main` also when the release pull request came from a release branch off `dev`, as 2.0.0's did.

## [2.0.0] - 2026-11-18

Dockhand for Home Assistant 2.0 follows Home Assistant's standards more closely and puts more of Dockhand in your hands.

- **Counts and sizes are sensors**, with history and long-term statistics, states are translated, and nothing writes to the database on every poll without reason.
- **Control Dockhand from Home Assistant**: an environment's settings, running and pausing schedules, pausing containers, pruning, recreating, and Dockhand's own event collection.
- **Live updates**: container changes show within seconds through Dockhand's live feed, with fewer requests to Dockhand overall.
- **A Dockhand device** with Dockhand's own update entity, and a Docker event entity for each container.
- **Checked feature by feature against Home Assistant's own Portainer integration**: this release brings its live updates, Docker event entities, and pause, prune and recreate, its volume devices and sizes, and goes further on updates, vulnerabilities, schedules and Git stacks. What Portainer still has is either something Dockhand doesn't offer (killing a container, pruning the build cache) or a smaller detail (a container's start time).

**Before you upgrade:** some changes are breaking. Read the entries marked **Breaking** under **Removed** and **Changed**, check automations and dashboards that use attributes or the settings' binary sensors (a repair lists the automations and scripts to change), and update [ha-dockhand-cards](https://github.com/raetha/ha-dockhand-cards) to 2.0.0 at the same time. Home Assistant 2026.8 or later is required.

### Removed

- **Breaking: counts and sizes are sensors now, not attributes** — Home Assistant keeps history and long-term statistics, and offers automation triggers, for entity states only, so values that change are their own sensors, as its guidance asks:
  - New sensors: running, stopped, paused, restarting and unhealthy containers; running, partially running and stopped stacks; pending, installable, system container and newer version tag updates; memory used and total; a container's memory cache; a stack's pending updates and running containers. Disabled by default: pinned digest and held updates, Hawser last seen, and the sensors that come with Vulnerabilities, Disk usage and Activity events (each severity and scanned images, each part of disk usage, today's events).
  - The attributes they replace are gone: `running`, `stopped`, `paused`, `restarting`, `unhealthy` and the `pending_*` counts on Containers; `running`, `partial` and `stopped` on Stacks; `memory_used_bytes` and `memory_total_bytes` on Memory usage; `total_size_bytes` on Images and Volumes; the `*_size_bytes` parts of Disk usage; `today` on Activity events; the severity counts, `images_scanned` and `total_images` on Vulnerabilities; `memory_cache_bytes` on a container's Memory usage; `running_containers` on the stack stats; `update_count` on a stack's Updates available; `last_seen` on Hawser agent version.
  - No more `name` attributes (environment Online, container State and update entity, stack Status, schedule Last status): the device carries the name. A container's `image_version` is now its device's version.
  - A container's State no longer has Docker's `status` text ("Up 3 hours"), which changed every minute and wrote a new state to the database each time; a stack's Status no longer repeats the `container_count` and `container_names` its Containers sensor has.

  Update templates and automations that read them. **ha-dockhand-cards 2.0.0 is needed**: earlier cards read these attributes.
- **Breaking: the environment's Activity collection, Metrics collection, Update checks, Auto update and Image pruning binary sensors are now switches**, enabled by default, so their entity IDs change from `binary_sensor.…` to `switch.…`: update automations and dashboards that use them. The old entities are removed, and each automation or script that still uses them, templates in it included, gets a repair with a link to its editor and the new entities to use, until it's changed (dashboards and template entities aren't checked). Vulnerability scanning stays a sensor.
- **Breaking: polling intervals can no longer be set.** Home Assistant doesn't allow integrations to offer polling-interval settings, so the Fast poll interval, Slow poll interval and Precise update check interval options are gone, and any values you set are no longer used. Dockhand now refreshes container and stack data every minute, images, volumes, networks and schedules every 10 minutes, and precise update versions once a day: the old defaults. If you'd raised or lowered an interval, see "Controlling when data refreshes" in [Data updates](https://github.com/raetha/ha-dockhand/blob/main/docs/data-updates.md) to turn polling off and refresh from an automation on your own schedule instead. Downgrading to 1.11.x still works and keeps the intervals you'd set.
- **Breaking: Home Assistant 2026.8 or later is required** (was 2026.3). HACS and the Marketplace won't install this release on older versions; 1.11.3 keeps working there.

### Added

- **Volume sizes** — with volumes enabled, each volume gets a size sensor on its device, from the same disk usage Dockhand shows. Dockhand 1.0.58 and later serve it from a 5-minute cache, so it adds no work for Docker.
- **Change an environment's settings from Home Assistant** — switches for activity and metrics collection, update checks, auto-update and image pruning, and selects for the vulnerability scanner and the image prune mode. The Dockhand device gets a select for the default vulnerability scanner. Each appears once the token can read the setting. Changing an environment's scanner turns its **Vulnerability scanning** sensor on or off straight away, rather than at the next poll.
- **Run schedules now, and pause them** — each schedule gets a **Run now** button and, where Dockhand allows it, an **Enabled** switch, so schedules are no longer read-only in Home Assistant. While a run is queued or running, its schedule is checked every 10 seconds, so the result shows soon after it ends.
- **Pause button** for each container (disabled by default); turning the container's switch on resumes it.
- **Pruning** — the `dockhand.prune` action deletes stopped containers and unused images, volumes or networks in an environment, and reports how much space it freed (administrators only). Each environment also gets **Prune** buttons for each kind, disabled by default since pruning deletes; the image one follows the environment's Image prune mode.
- **`dockhand.recreate_container` action** — recreates a container from its current settings, optionally pulling its image again first, like saving it in Dockhand's editor. Administrators only.
- **Live updates** — while any environment has Dockhand collecting activity or metrics (metrics are on by default), a container stopping, starting, turning unhealthy or being recreated shows in Home Assistant within seconds instead of at the next poll. An environment whose containers change without pause (one stuck restarting, a large deploy) is refreshed at most every 15 seconds. Polling continues as before and catches anything missed; the feed reconnects on its own after Dockhand restarts or its host loses power. Needs the `activity: view` permission on Dockhand Enterprise.
- **Docker event entity per container**, like Home Assistant's Portainer integration: fires when a container starts, stops, dies (with its exit code), is killed, runs out of memory, restarts, pauses, resumes, is updated, or its health check passes, fails or starts, for automations. It comes from the live feed, so it's only available for environments Dockhand sends events for. Disabled by default.
- **Dockhand device** — a device for the Dockhand server itself, named **Dockhand (*host*)**, showing its version (updated after an upgrade). Environments and the Schedules hub now appear connected through it. It has:
  - an **update** entity saying whether a newer Dockhand release exists, from Dockhand's own check. It's there only while that check works: it needs an admin token when authentication is on, and Docker access to Dockhand's own container, which Hawser-only setups don't give it.
  - a diagnostic **Live updates** sensor showing whether Dockhand's live feed is connected.
  - **Event collection mode** and **Event poll interval** selects. While Dockhand polls for Docker events instead of streaming them, live updates and Docker event entities arrive late and some never do, so a repair says so; ignore it if you prefer polling, and it comes back only if the mode changes. Needs `settings: view` on Dockhand Enterprise to appear, and `settings: edit` to change.
- **A container's version on its device** — the image's `org.opencontainers.image.version` label, or its tag, shown where a device shows its firmware, and kept up to date when the container moves to a new image.
- **New container and stack attributes** — `system_container` (`true` for Dockhand's own container and Hawser agents) on the container State and stack Status sensors; Dockhand's tags (1.0.49+) there too, as `tags` and `tag_colors`, from tags assigned in Dockhand and from containers' `dockhand.tags` labels, merged the way Dockhand's own lists show them; and `exit_code` on a stopped container's State.
- **Turn on an entity type for every environment, container or stack** — **Configure** has collapsed **Environment entities**, **Container entities** and **Stack entities** sections listing the entities that are disabled by default. Checking one turns it on everywhere, including on devices added later, except where you turned it off yourself; unchecking it turns it off everywhere again, including any you turned on by hand. **All of these** checks or unchecks a whole section.
- **Repair issues go with the integration** — on Home Assistant 2026.11 and later, removing a Dockhand entry also removes its repair issues.
- **Listed under Computers & network → NAS & servers, connecting over the network**: the category and connectivity Home Assistant uses to group integrations, as its Portainer integration does. Earlier Home Assistant versions ignore them.
- **Docs: the cards' Dockhand dashboard**, which lays out every environment, stack and container without placing a card; **which Dockhand Enterprise permissions each feature needs**, what a Docker socket proxy in front of Dockhand has to allow, and why Dockhand's event collection should stay on Stream ([Configuration](https://github.com/raetha/ha-dockhand/blob/main/docs/configuration.md), [Data updates](https://github.com/raetha/ha-dockhand/blob/main/docs/data-updates.md)).

### Changed

- **Faster startup** — setup waits only for each environment's containers and stacks; images, volumes, networks, schedules, host details, precise update checks and Dockhand's version load right after, all at the same time, instead of one after another while Home Assistant's startup waits for every image's registry to be checked. Their entities show as unavailable for those first moments after a restart.
- **Breaking: each volume is a device**, like containers and stacks, under its environment's Volumes group, with its driver as its model (**Local Volume**). Its entities are **Containers** (how many use it, the volume's old entity, which keeps its entity ID and history) and **Size**. Automations that use the volume entity's device, and device-based dashboards, need the new device.
- **Breaking: one image entity per repository, as Dockhand's Images page shows them**, and its state is how many containers use it, like volumes and networks, rather than its tag. A pull updates the repository's entity instead of replacing it, so it keeps its history and now has long-term statistics. `jellyfin/jellyfin:latest` and `jellyfin/jellyfin:10.9` are one `jellyfin/jellyfin` entity, its containers counted once; its `tags` attribute holds the tags alone (`latest`, `10.9`), a new `containers` attribute names the containers, and `containers_using` is gone. Untagged images share one **Untagged** entity. Existing image entities become their repository's, keeping their entity IDs and history (where the old state, the tag, was a number such as `16`, it shows in the history graph up to the upgrade); where a repository had several, the others are removed, as are the old entities of untagged images.
- **Breaking: networks are keyed by name**, so a network Compose recreates keeps its entity, history and statistics instead of getting a new one. Its `connected_containers` attribute is now `containers` (the names) and `addresses` (each container's address, empty rather than `""` while the container is stopped).
- **Breaking: every list of container names is called `containers`** — on a stack's Containers sensor (was `container_names`), an image and a network, as on a volume. A stack Status's `type` attribute holds `internal`, `git` or `untracked` (was capitalised), shown translated, like the schedule Last status's `triggered_by`.
- **Fewer requests to Dockhand** — an action re-reads only its own environment, actions on several containers at once share their refreshes, and the live feed skips a refresh a poll has already made. Installs that start together (Home Assistant's "update all", the cards' Update all, a script) go to Dockhand as one update job, followed by one precise update check instead of one per container. Scripts acting on several containers finish sooner and Dockhand does less work. Each update entity still shows its own progress and result, and Update all now shows progress on each container's update entity too. A container the job didn't update (blocked by findings, skipped, failed, or never reached) fails its own Install and is logged with Dockhand's reason, so it's still on record after the dashboard's error message is gone.
- **Less work in Home Assistant on each poll** — entities find their container or stack without searching the whole list, a container's or stack's entities skip writing a state that hasn't changed, and the check for removed containers and stacks runs only when something changed. A host with a few hundred containers spends about a third as long on each poll as before.
- **States are translated and listed** — container State and Health, stack Status and schedule Last status offer their states in automation editors and history, in your language; the schedule type attribute is translated too. A state Docker or Dockhand adds later shows as unknown until the integration knows it.
- **Everything the integration shows is translated** — attribute names and values in the more-info dialog, units, error messages from actions, setup and polling, and the notes in update entities' release notes (pinned digests, held updates, newer tags, skipped versions). Release notes themselves are shown as Dockhand gives them.
- **Attributes are always there** — an image's version, vendor, title and source, a schedule's last-run details, the Hawser agent's name and ID and the host's architecture are present even when empty, rather than coming and going. A container's `restart_count` is empty unless it's restarting, since Dockhand only counts restarts then; it used to read 0.
- **Runtime controls are enabled when you turn their option on** — the memory, CPU and process limits and the restart policy were created disabled even with **Enable runtime controls** on. Ones you disabled yourself stay off.
- **Update all is always there while update entities are on** — unavailable while nothing is pending, rather than appearing and disappearing, so automations and dashboards can rely on its entity ID.
- **A stack's Running containers is 0 while nothing in it runs**, rather than unavailable, so automations and charts can compare it like any number. Its other resource sensors stay unavailable then, as Dockhand reports nothing for the stack.
- **Uptime shows as a duration** — an environment's Uptime sensor uses Home Assistant's uptime device class, so tile cards and badges show "1 week" by default instead of "Last week". Its state is still the time of the last boot. Its icon is a clock (`mdi:clock-start`, as UniFi Network's uptime sensors use) rather than the restart icon the restart buttons use.
- **Versions show without a leading "v"** — HACS shows release tags, which from this release are plain version numbers (`2.0.0`, test builds such as `2.0.1-dev.42`), like most other HACS repositories. Earlier releases keep their `v` tags.

### Fixed

- **A Git stack's Deploy / Sync from Git button was named in English only** — both names are now translated, Sync from Git in Dockhand's own wording where it has one. New buttons get an entity ID from "Deploy" whatever the stack's state when they're added, and the name and icon follow a deploy within a minute instead of ten.
- **Diagnostics leave out more of what identifies your setup**, since they get attached to public bug reports: container labels repeated in Docker events (which can hold secrets such as reverse-proxy passwords), schedule logs, git repository URLs, host names and addresses (Docker networks' subnets, gateways and container addresses too), containers' command lines (which can hold passwords), mount paths, and the host part of the Dockhand address.
- **An environment's Uptime sensor changed every 10 minutes** by a fraction of a second, adding a row to Home Assistant's database each time; it now changes only when the host reboots.
- **An offline environment's Online sensor kept the online icon** — it now shows the Wi-Fi-off icon.
- **Stacks and images could disappear while Docker was briefly unreachable** — Dockhand reports an empty list rather than an error when it can't reach Docker, so a short outage could remove an environment's stacks or images. Anything that disappears now has to still be missing on the next refresh before its device is removed, which also covers containers for an outage that starts mid-poll and a container briefly missing while it's recreated.
- **Reconfiguring to a new URL** — the entry now takes on the new URL as its identity, so the old URL can be added again, and a URL already used by another Dockhand entry is refused. The entry's name follows the URL unless you've renamed it.
- **Turning a paused container's switch on** now resumes it; it used to fail, since Docker can't start a paused container.
- **Clear error when Dockhand denies an action** — with Dockhand Enterprise roles, an action the API token's user isn't allowed to do now says so, instead of showing a raw "API error 403".
- **No deprecation warning in the log from Dockhand actions** on Home Assistant 2026.10 and later (`DeviceEntry.config_entries`).
- **Runtime-change warnings from two Dockhand instances no longer replace each other** in Repairs when both have a container with the same name in an environment with the same number.
- **An update entity could stay off for a newer version tag** when the image's version label and its tags number differently (a label `v2026.11.0`, tags like `4.0`): Home Assistant's version comparison called the newer tag older. Any newer tag or pending update Dockhand reports now turns the entity on.

### Internal

- The 1.8.0 migration that removed the separate containers and build cache disk size sensors is gone: 2.0.0 brings them back under the same unique IDs, and it was removing them again at every startup.
- With debug logging on, each poll logs how long updating the entities and the registry cleanup took, beside Home Assistant's own fetch timing, so a slow install can show where the time goes without a profile; `docs/troubleshooting.md` says how.
- Reviewed Dockhand 1.0.58: nothing to change; its 5-minute disk usage cache answers Finsys/dockhand#1885 (`docs/development.md` → Upstream compatibility).
- `docs/backlog.md` tracks the requests filed with Dockhand: per-container vulnerability counts (Finsys/dockhand#1916), the poll-mode event fix (#1886) and hiding Dockhand's helper containers from its container list (#1911, so a vulnerability scan stops adding a device for a minute), all merged for Dockhand's next release, and the fix offered for #1501.
- The debug log says why a container or stack device is kept when it's missing from a poll, including that it isn't confirmed gone yet, as while it's recreated.
- `docs/backlog.md` records why images and networks have no devices of their own.
- A push to `dev` publishes a test build only when something users install changed; running the Build workflow by hand on `dev` publishes one anyway. Test builds are numbered by test build, not by workflow run, so the numbers go up by one.
- `docs/backlog.md` records why the cards aren't shipped inside the integration.
- A poll benchmark (`tests/test_poll_benchmark.py`, skipped unless `DOCKHAND_BENCH` is set) for the performance item of a full review.
- Upstream reviews also follow Home Assistant's Portainer integration (`docs/development.md` → Upstream compatibility).
- `docs/backlog.md` records what the Portainer comparison left out (container start time and OOM flag, choosing environments), `UpdateFailedUnreachable` for when Home Assistant 2026.12 is the minimum, and specific action errors.
- Test build notes link the changelog's docs and images on `dev`, where they are until the release puts them on `main`.
- Release and test build notes say to install from Home Assistant's Marketplace (HACS on older versions) and how to turn on pre-releases there, instead of adding a HACS custom repository.
- The full review checklist (`docs/audits.md`) covers tests, tooling and comments.
- Tests share their coordinator, config entry and sample data helpers (`tests/conftest.py`), with sample containers and stacks shaped like Dockhand's own, and their docstrings say what each test protects rather than how bugs were found.
- A test sets the integration up from one real Dockhand environment (sanitized, from a diagnostics download) and checks every entity gets a state.
- Volume sensors read only Dockhand's own field names (the Docker-style `Name`/`UsedBy`/`Created` fallbacks never matched anything Dockhand sends), and test data for dashboard stats and volumes now has the shape Dockhand's API returns.
- `docs/backlog.md`: the bulk-update entry, long since built (Update all), is gone.
- The README is shorter: requirements, installation, setup and use cases, with configuration, devices and entities, actions and automations, data updates, and troubleshooting each on a page of its own under `docs/`.
- Markdown is written one line per paragraph or list item, so GitHub's release pages and other renderers wrap it instead of breaking lines where the source did; CI checks it.
- Docs: installing through Home Assistant's Marketplace (2026.11+), with its install link, and HACS for older versions.
- The generated Dockhand API index (`docs/dockhand-api.md`) and its generator are gone: Dockhand now publishes `static/openapi.json`, and upstream reviews diff that between release tags.
- Code comments trimmed to explain why, not how the code got here.
- Percentage sensors use Home Assistant's `PERCENTAGE` unit constant (the same `%`).
- Devices are described with `DeviceInfo(...)`, which Home Assistant 2026.11 made a dataclass; plain dictionaries are due to be deprecated.
- Dead code found by CodeQL removed; ruff 0.17.5.
- Fallbacks for Home Assistant before 2026.8's device registry calls removed.
- Two tag tests no longer move the event loop's clock, which made one fail at random.
- CI checks that released changelog sections are unchanged from `main`: two 2.0.0 entries had landed in 1.11.3's section on `dev`, and are back under Unreleased.
- The full review checks the entity model against Home Assistant's current guidance (`docs/audits.md`, architecture §12).
- `docs/architecture.md` and `docs/development.md` rewritten to state each rule and its reason without the development history (architecture from about 90 KB to 40 KB); the stale device class matrix, duplicated by the README's entity tables, is gone. The README names the **Check for image updates** button and the count sensors as Home Assistant shows them.
- `docs/backlog.md` has a "Waiting on Dockhand" section: the requests filed with Dockhand, and what to change here when each is accepted or turned down.
- `retired.py`: entities a release replaces are listed in one place (`RETIRED_ENTITIES`), which drives both their removal and the repair, so a later replacement only adds lines there (architecture §2).

## [1.11.3] - 2026-11-03

### Added

- **Test builds** — upcoming changes are now published as test builds
  (pre-releases such as `v1.11.3-dev.42`) that HACS can install once
  Dockhand's **Pre-release** switch is turned on; the README's new "Test
  builds" section explains how, and how to go back. A test build shows its
  own version in Home Assistant and in diagnostics.

### Changed

- **The README's build badge works again** — HACS shows the README of the
  latest release, whose badge pointed at a workflow that no longer exists
  and so showed as failing.
- **Manual installs use `dockhand.zip`'s contents directly** — the
  release zip now holds the integration's files at its root (for every
  release, old ones included), so extract it into
  `custom_components/dockhand/`. HACS installs from this zip too.

### Internal

- **CI hardening** — a single `CI passed` check gates releases, and no job
  keeps the workflow token on disk unless it pushes with git
  (`persist-credentials: false`); `tests/test_workflows.py` checks both.
- **Test builds are numbered as the release they lead to** — `dev` now
  carries the expected next version, and CI only requires a dated
  changelog section for pull requests into `main`.
- **New development workflow** — work lands on a `dev` branch and each
  release is one pull request into `main`, after which CI tags and
  publishes the release itself (no more pushing tags by hand). Every push
  to `dev` publishes a test build as a GitHub pre-release, which HACS
  offers once the repository's Pre-release switch is on. One `build.yml`
  replaces `ci.yml` and `release.yml`; every action is pinned to a commit,
  ruff is pinned, and Dependabot proposes updates into `dev`.
- **HACS installs from the release's `dockhand.zip`** instead of the
  repository's files (`hacs.json`'s `zip_release`), so HACS can show how
  often each release is downloaded. Every earlier release's zip was rebuilt
  from its tag with the same files at the zip's root.
- **Developer docs reorganised** — `docs/development.md` is the guide
  (testing, upstream compatibility, code style, translations, changelog,
  branches and releases), `CONTRIBUTING.md` is a short entry point for
  contributors, `docs/` file names are lowercase (`docs/architecture.md`,
  `docs/semver.md` and so on), and `CLAUDE.md` and `docs/audits.md` were
  added. This file now follows Keep a Changelog throughout: version
  headings use a hyphen before the date, and older sections' Tests,
  Maintenance, Documentation and Migration headings were folded into its
  standard ones, with no entry changed.

## [1.11.2] - 2026-11-02

### Changed

- **Diagnostics list system container update results** — the update
  section now shows what Dockhand last reported for Dockhand's own container
  and any Hawser agents (`system_containers`), and what its release check
  found (`self_update`).

### Fixed

- **No update shown for a version-pinned Dockhand** (#48) — Dockhand never
  reports a newer version tag for its own container, so a Dockhand running a
  pinned tag such as `v1.0.53` never showed an update in Home Assistant, even
  while Dockhand's own "update available" notice did. With **Enable precise
  update versions** on, the integration now also asks that same release
  check, and the Update entity on Dockhand's container turns on with the
  newest release as `latest_version` and `newer_version`, Install
  unavailable. Needs an admin API token, and Dockhand able to inspect its own
  container — its own Docker socket, or a socket or direct environment that
  lists it; when it only reaches its hosts through Hawser, the check isn't
  made. Re-checked by that environment's **Check for updates** button too.
  Hawser has no equivalent check in Dockhand; the README now explains why
  floating tags are the reliable way to get update notices for Dockhand and
  Hawser.

### Internal

- **Test dependencies** — pytest-homeassistant-custom-component 0.13.373 →
  0.13.375 (tests now run against Home Assistant 2026.10.4) and mypy 2.4.0 →
  2.4.1, matching Home Assistant core's own pin (Dependabot #49, #50).

## [1.11.1] - 2026-10-29

### Fixed

- **Update entities missing when Dockhand's scheduled update check is off**
  (#42) — container update entities were only created for environments
  with Dockhand's scheduled update check turned on. With it off, updates
  found by a manual check in Dockhand, the **Check for updates** button or
  **Enable precise update versions** still showed in Dockhand and turned on
  the stack's Updates available sensor, but no update entity appeared.
  Update entities now exist for every container whenever **Enable update
  entities** is on, and turning that option off still removes them all.

## [1.11.0] - 2026-10-19

### Added

- **New `newer_version` attribute on container update entities** (#39) — the
  newer version tag Dockhand found for the container, whenever there is one.
  The entity's own latest version still shows an update that can be installed
  first, so until now a newer version tag available at the same time was only
  mentioned in the release notes dialog. Alongside it, `newer_version_bump`
  (`major`, `minor` or `patch`) and `newer_versions_count` (how many newer
  versions there are, including that one). ha-dockhand-cards 1.5.0's Updates,
  Containers and Stack cards use these to show both.
- **Stack CPU, memory, network and disk I/O sensors** (Dockhand 1.0.52+) —
  each stack's totals exactly as Dockhand reports them, the same numbers its
  own Stacks page shows: CPU, memory usage, memory limit, network in/out and
  disk read/write, with how many running containers they cover. Created by
  the **Enable container and stack stats** option (see Changed), and only
  when Dockhand is new enough to provide them; ha-dockhand-cards 1.5.0's
  Stack card shows them.
- **Digest-pinned images whose tag has moved on, and updates held by the
  minimum image age**, both shown as updates you can't install from Home
  Assistant, the way a newer version tag already is. The update entity
  turns on with Install unavailable, so both appear in Home Assistant's own
  list of updates:
  - An image pinned to a digest (`image:tag@sha256:…`) whose tag has moved
    to a new image (Dockhand 1.0.54+): the update is changing the pin. It
    has a `pinned_digest_moved` attribute, and the release notes say what
    to do.
  - An update Dockhand is holding until the new image reaches its minimum
    image age (Dockhand 1.0.52+): an `update_held_hours` attribute counts
    down from Dockhand's check, reaching 0 when the wait is over; Dockhand's
    next update check then offers it as a normal update.

  Both turn off again as soon as Dockhand stops reporting them. The
  environment's Containers sensor counts them in `pending_updates_total`,
  and separately as `pending_pinned_digest_updates` and
  `pending_held_updates`. ha-dockhand-cards 1.5.0 shows them on the
  Updates, Containers and Stack cards.
- **Leftover devices can be deleted by hand.** Devices are still removed
  automatically once Dockhand confirms a container, stack or environment is
  gone, and kept while it can't (the environment is offline, or a fetch
  failed). A device that's left behind that way — an environment deleted
  while it was offline, say — can now be deleted from its device page.
  Deleting is refused for anything Dockhand still reports, since it would
  only come back on the next poll.

### Changed

- **"Enable container stats" is now "Enable container and stack stats"**,
  since it now also creates the stack sensors above, and **"Update check
  interval" is now "Precise update check interval"**, since it only ever
  applied to precise update versions.
- **Settings are stored under clearer names and in one place.** Three
  settings have new internal names (`enable_resource_stats`,
  `poll_interval_fast` and `poll_interval_precise_updates`), and installs
  first set up before 1.7.1 have their settings moved from where the
  connection details are kept to where the Configure dialog keeps them.
  Your existing choices carry over automatically when you upgrade, and
  nothing changes in the Configure dialog beyond the two labels above.
- **Downgrading keeps working, settings included.** Going back to 1.8.0 or
  any later release loads your existing configuration with every setting as
  you left it (the renamed ones are also saved under their old names for
  exactly this), and anything you change while downgraded carries over when
  you upgrade again. Only features newer than the release you go back to
  are, naturally, missing there. From now on, a downgrade is supported back
  to the releases before the most recent change to how settings are stored;
  going further back is refused with a message in the log, instead of
  quietly putting renamed settings back to their defaults.

### Fixed

- **Install isn't offered for a digest-pinned image whose tag has moved
  on** (Dockhand 1.0.54+). Dockhand 1.0.54 reports these as updates in
  its precise check, but pulling a pinned reference
  (`image:tag@sha256:…`) returns the same image, so Install couldn't do
  anything, and **Update all** would have included them. They're now shown
  as advisory instead (see Added).
- **Install isn't offered for Dockhand or Hawser when Docker lists its image
  by ID.** Dockhand decides whether a container is one of its own system
  containers from the image name. When Docker shows the container's image
  as a bare ID (`sha256:…`) instead, Dockhand's containers list doesn't
  recognize it, so Install, the update entity's warning, and **Update all**
  treated it as an ordinary container. Dockhand still skipped the actual
  update. The integration now also uses the answer from Dockhand's update
  check, which reads the image the container was configured with.
- **Install no longer reports success when Dockhand skipped the container.**
  Since Dockhand 1.0.53, an update can be skipped inside a job that still
  finishes normally — for example the container Dockhand reaches the
  environment through, or one already updated outside Dockhand. Install now
  shows Dockhand's reason as an error instead of appearing to have worked.
- **No more device registry deprecation warning in the log on Home Assistant
  2026.8 and later.** Device lookups use HA's newer per-config-entry lookup
  when it's available, and the older one on earlier releases, so the
  minimum Home Assistant version stays 2026.3.

### Internal

- Ready for Home Assistant 2026.11, which changes an entity's ID in place when
  you rename it instead of removing and re-adding it — but only for entity
  classes that declare they can. The one entity class that needed to (the
  memory limit control) now does, and a test fails if a future entity
  class would fall back to removing and re-adding. The fallback ends in
  2027.11.
- A standard for the stored configuration's schema version, now in
  `docs/ARCHITECTURE.md` §4 and `docs/SEMVER.md`: downgrades are supported
  to the previous schema version only, so stored entries only keep the old
  setting names of the latest schema change and drop them at the next one;
  ordinary releases only bump the minor version, and the major version only
  changes in a major release, which retires old rename code. The rules are
  built into the code (`RENAMED_OPTIONS` in `const.py`), so nothing has to
  be retired by hand at the right release. Entity and device registry
  migrations now follow the same rule (`REGISTRY_MIGRATIONS` in
  `migration.py`) instead of each carrying its own "retire after" version.
- `scripts/bump_version.sh` takes an optional release date, makes all its
  checks before changing anything, and writes both files before printing,
  so it can no longer stop halfway (for example when its output is piped
  into `head`). It no longer needs `jq`.
- Tests now run against Home Assistant 2026.10.2
  (pytest-homeassistant-custom-component 0.13.373).
- `docs/DOCKHAND_API.md` regenerated from Dockhand 1.0.54, and the
  compatibility table in `CONTRIBUTING.md` updated after reviewing Dockhand
  1.0.49–1.0.54 and Home Assistant 2026.8–2026.10.
- The README's logo is now centered, matching the ha-dockhand-cards README, and its pointer to
  ha-dockhand-cards lists all nine cards instead of the original five. It
  also gained Use cases, more example automations and a Known limitations
  section, and its existing example now uses a real entity ID.
- Quality scale re-audit (`docs/QUALITY_SCALE.md`, which now records how
  and when it's reviewed). Home Assistant's two new Bronze rules
  (docs-triggers, docs-conditions) don't apply. Strict typing was marked
  done but mypy had never been run: `mypy.ini` now carries Home Assistant
  core's own strict settings, and the code passes them (explicit
  `@override`, typed API responses, and a typed options flow entry). The
  shared container and stack entity bases moved to `entity.py`. An API
  response of the wrong shape is now a failed fetch instead of an error
  further on, and a cancelled environment fetch is no longer mistaken for
  data.
- Tests now cover every line of the integration (from about 96%), which
  turned up a little dead code, now removed: a reauth branch in the token
  step that no flow could reach, error handling the precise update
  coordinator could never hit, and two checks that could never fail.
- CI and `scripts/run_tests.sh --full` now also run mypy, fail on any line
  the tests don't run, and compare `quality_scale.yaml` with Home Assistant's
  current rule list (`scripts/check_quality_scale.py`), so new rules and
  regressions show up without waiting for a manual review.

## [1.10.2] - 2026-09-24

### Added

- **New `pending_version_updates` attribute on each environment's Containers
  sensor** — the number of containers whose only pending update is a newer
  version tag (one that needs the pinned tag changed, so it can't be
  installed from Home Assistant).

### Fixed

- **Reloading the integration no longer fails with "DeviceIdentifierCollisionError
  ... already registered" when runtime controls are enabled** (#40). The memory,
  CPU and process limit entities were still being attached to containers using the
  device identifier format from before 1.9.1, which left a duplicate container
  device behind after each setup and made the next reload fail. They now use the
  current format, and any duplicate devices already left behind are merged back
  into the real container device automatically, keeping their entities.
- **An environment's pending update count now matches its update
  entities.** `pending_updates_total` on the Containers sensor now also
  counts containers whose only pending update is a newer version tag. Those
  containers' update entities already showed as having an update, so the
  count used by ha-dockhand-cards (and any dashboards or automations built
  on it) came up short whenever a newer version tag was available.
  `pending_updates` still counts only updates that can be installed in bulk.
- **Updates for Dockhand itself and Hawser agents no longer disappear about
  a minute after "Check for updates" finds them.** Dockhand's own scheduled
  update check skips these system containers, so the result of a manual
  check was being overwritten by the next regular poll. It's now kept until
  the container is recreated or the next check runs. With **Enable precise
  update versions** on, these updates were already kept.

## [1.10.1] - 2026-09-22

### Changed

- **A container update entity with an update ready to install now also
  mentions a newer version tag when one exists.** On a pinned-version image
  where both a same-tag image update (installable) and a newer version tag
  (which needs the pin changed) are available, the "What's new" dialog still
  describes the installable update, but now opens with a one-line note naming
  the newer tag and explaining that moving to it means updating the tag in
  your compose file or container config. Once the installable update is
  applied, the dialog switches to the newer tag's full details as before.

### Fixed

- **The "View release notes" link no longer disappears when an installable
  update and a newer version tag are available at the same time.**
- **An installable update now always takes precedence over a newer version
  tag suggestion.** In some cases, when Dockhand's own pending-updates cache
  flagged an update that the opt-in precise update check hadn't caught up
  with yet, the entity showed the newer tag as its target version while
  Install would actually re-pull the current tag.

## [1.10.0] - 2026-09-21

### Added

- **Container update entities now show a real application version** (e.g.
  `v3.1.0`) as the installed version, read from the image's own
  `org.opencontainers.image.version` label when the image author set one —
  instead of the raw image reference or a digest.
- **Container update entities now surface Dockhand's "newer version tag"
  detection** (Dockhand 1.0.43+, opt-in in Dockhand's own Settings) as a real
  target version (e.g. `16.4-alpine`) on pinned-version images, even when the
  image's digest itself hasn't changed — a case a plain digest comparison can
  never catch. The entity's "What's new" dialog shows that version's real
  release notes (resolved and fetched by Dockhand itself, from GitHub or a
  self-hosted Gitea/Forgejo) plus a link to the full changelog. This is
  advisory only, matching Dockhand's own UI: the container stays pinned to
  its current tag, so Install isn't offered on this signal alone — moving to
  the suggested version means updating the tag in your compose file or
  container config yourself.
- **Update entities show accurate status whether or not "Enable precise
  update versions" (the opt-in real registry check) is turned on.** Dockhand's
  own cheap, always-polled pending-updates cache carries the same
  update-available flag and "newer version tag" suggestion the opt-in check
  provides, so a pending update — or a semver suggestion — now surfaces
  immediately without needing the opt-in check enabled at all; enabling it
  additionally layers real image digests on top of the same entities. An
  update entity showing "update available" with no precise digest yet now
  displays the container's own image tag as the target version, instead of
  looking like nothing is available.
- **A "What's new" changelog link now appears for a pending update even when
  Dockhand has no specific "newer version tag" suggestion for it** — resolved
  from the image's declared source (a GitHub/Gitea/Forgejo label, or a
  `ghcr.io/<owner>/<repo>` image name) the same way the semver suggestion's
  own release notes are, just without a specific version target.
- Semver-only "newer version tag" suggestions (advisory only, no actionable
  digest update) are no longer counted as a pending update anywhere in the
  integration — the stack "pending updates" list, the bulk "Update all"
  button's eligibility, and entity cleanup gating all now agree on
  "pending" meaning an actual, actionable update.

## [1.9.4] - 2026-09-08

### Fixed

- **Duplicate device / entity errors ~60 s after Docker daemon recovery** (issue #34).
  When the Hawser agent is online but the Docker daemon is temporarily unreachable,
  the containers API returns an empty list with HTTP 200 and no fetch exception. The
  previous logic treated that "silent empty" as confirmed ground truth and removed all
  container devices for the environment via `_cleanup_stale_registry`; when Docker
  recovered ~60 s later the devices were re-added, producing
  `"unique ID … already registered"` errors in the log.

  Fixed with a stats cross-validation gate in `_build_live_sets`: before adding an
  environment to `containers_fetch_ok_env_ids`, the code now checks whether
  `stats.containers.total > 0` while the containers list is empty. That combination
  is the fingerprint of the Hawser-online / Docker-unreachable scenario (a genuinely
  empty environment has `stats.containers.total == 0` as well). When the mismatch is
  detected, the environment is excluded from `containers_fetch_ok_env_ids` for that
  cycle — preventing cleanup — and a DEBUG log entry is emitted. When Docker recovers
  and the API returns actual containers, the cross-validation passes and normal
  operation resumes. Environments that truly have no containers (stats confirms zero)
  are still cleaned up correctly.

### Internal

- Five new tests covering the issue #34 fix: the root-cause Hawser scenario
  (`stats.total > 0`, containers list empty), entity-level preservation, genuine empty
  environment (stats confirms zero → cleanup proceeds), missing `containers` stats key,
  and a non-empty list that overrides any stats mismatch.

- **PHCC bumped to 0.13.363** (tracks HA 2026.7.8). Updated deprecated test-side
  registry API calls that became hard failures under this release:
  - `reg.devices.get_devices_for_config_entry_id(…)` → `dr.async_entries_for_config_entry(dr.async_get(hass), …)`
    in the `_identifiers()` helper (`test_init.py`), two helpers (`_device_ids`,
    `_device_by_id_suffix`) in `test_helpers.py`, and five inline test functions.
  - `reg.async_update_device(…, add_config_entry_id=…)` removed from
    `test_removing_images_group_device_cascades_entity_removal`; devices belong to a
    single config entry in the new registry model and the call was already redundant.
  - `mock_dr` fixture updated to mock `async_get_device` (single entry or None return)
    matching the signature used in production.

## [1.9.3] - 2026-09-08

### Fixed

- **HA deprecation warning for `via_device` parameter eliminated** (detected by HA's
  integration audit: `"calls device_registry.async_get_or_create with a deprecated
  via_device parameter; use via_device_id instead"`). All device-hierarchy parent links
  previously expressed as `via_device=(DOMAIN, identifier_string)` tuples have been
  migrated to `via_device_id=<registry_uuid>`. A new `_device_entry_id()` helper
  performs the registry lookup; when the parent device is not yet registered (including
  unit-test contexts where `hass` is not available), `via_device_id` is simply omitted
  rather than falling back to the deprecated form. Parent devices are always registered
  before children in `_ensure_env_devices` / `_ensure_hub_devices`, so the lookup
  succeeds in all real (non-test) scenarios. This suppresses the deprecation warning
  that would have become a hard failure in HA 2027.8.0.

- **Duplicate update entity registration errors after applying container updates**
  (issue observed in 1.9.1/1.9.2 logs: `"Platform dockhand does not generate unique
  IDs. ID … already exists — ignoring …"`). These errors appeared immediately after
  updating 2+ containers whose entities had previously been briefly removed from the
  HA entity registry mid-session (the normal effect of a container disappearing during
  its own pull-and-recreate). The root cause was a race in `already_registered()`: when
  cleanup removed an entity from the registry, the guard discarded its key from
  `known_ids` and returned False — allowing the caller to schedule a re-add task via
  `async_add_entities`. But `async_add_entities` is fire-and-forget (HA schedules the
  work as an asyncio task that hasn't run yet). If a second coordinator refresh fired
  before that task completed — the common case when multiple concurrent
  `async_install()` calls each trigger `coordinator.async_refresh()` after their
  install finishes — the second firing saw the key absent from `known_ids`, added it,
  and scheduled a second re-add for the same entity. Both tasks eventually ran; the
  second found the entity already loaded in the platform and HA logged the error.

  Fixed by adding a dedicated `pending_readd_entity_ids: set[str]` field to
  `DockhandData` (runtime_data) and an optional `pending_readd_ids` parameter to
  `already_registered()`. When cleanup detects a registry gap for an entity this
  session has previously added, the key is marked in `pending_readd_entity_ids` and
  the re-add proceeds; subsequent calls during the same coordinator cycle that see the
  same gap return True immediately (one re-add is already in flight — skip). The key
  is cleared from pending once the entity is confirmed live in the registry again. The
  primary `known_ids` key is never discarded — it accurately tracks "this session
  added this entity" throughout — preventing the loss of the deduplication guard that
  caused the original race. All platform call sites (`update.py`, `sensor.py`,
  `switch.py`, `button.py`, `binary_sensor.py`, `number.py`, `select.py`) pass the
  new set.

## [1.9.2] - 2026-09-01

### Fixed

- **Transient Dockhand 401 responses no longer immediately trigger a re-authentication
  prompt** (issue #18). Previously, a single 401 on the fast coordinator's first API
  call would surface `ConfigEntryAuthFailed` right away — prompting the user to
  re-enter credentials that hadn't actually changed. The integration now retries up to
  twice (waiting 5 s then 25 s) before concluding the token is genuinely invalid and
  surfacing the re-auth dialog. If the token recovers — as it reliably does when the
  cause is a brief Dockhand restart or Hawser connectivity hiccup rather than a
  revoked token — the failure is logged and the poll continues normally without
  disturbing the user. If all three attempts return 401, re-auth is surfaced as before.
  Non-auth failures (network errors, 5xx, etc.) still propagate immediately and are
  unaffected by this change.

- **The specific endpoint and response body are now logged when a 401 is received**,
  making future occurrences easier to diagnose — the log now shows which API call
  returned 401 and what Dockhand said in the response body, rather than only "token
  invalid or revoked."

## [1.9.1] - 2026-08-31

**ha-dockhand-cards users:** the device identifier format change below requires
ha-dockhand-cards 1.2.1 or later. Install it before (or immediately after)
upgrading ha-dockhand to restore card functionality.

### Fixed

- **Device identifier collisions when two Dockhand instances are configured in the same
  Home Assistant installation** (issue #28). Each Dockhand config entry now scopes its
  device identifiers with its own `entry_id` prefix (e.g. `env_1` becomes
  `abc12345-..._env_1`), so two entries that each manage an environment numbered `1`
  no longer merge into the same device in HA's device registry. This pattern matches
  how unique entity IDs have been scoped since v1.7.3 — the device identifier side was
  simply missed at the time.

  A one-time migration runs automatically on upgrade: every device belonging to this
  config entry that still has the old bare identifier is renamed to the new
  `{entry_id}_…` form. No action needed; existing devices and their entity_ids are
  unchanged — only the internal registry key updates.

  The migration runs before device pre-registration in the setup sequence, so
  the registry is already in the correct state by the time `async_get_or_create`
  is called — no `DeviceIdentifierCollisionError` on first boot after upgrade.

## [1.9.0] - 2026-07-30

### Added

- **Environment-scoped Schedules devices.** Schedules tied to a specific environment
  (container auto-update, git stack sync, environment update check, image prune,
  backup) now group under that environment's own "Schedules" device, the same way
  Stacks/Images/Networks/Volumes already do — instead of every schedule sitting flat
  under the single "Dockhand – Schedules" hub regardless of which environment it
  belongs to. Each env-scoped schedule device's name is prefixed with that
  environment's own name too (e.g. "Aurora – Schedules – nightly-backup"), not
  "Dockhand". Genuinely global schedules (system cleanup jobs, and any
  destination-level maintenance jobs Dockhand may expose) still live under the hub,
  keeping the "Dockhand" prefix, since they have no environment to group under. No
  action needed — existing schedule entities keep their same `entity_id`; only where
  they show up in the device list (and their device's display name) changes, and it
  corrects itself automatically on the next reload.
- The "Next run" schedule sensor now also exposes `name`, `description`, and
  `is_system` attributes, sourced directly from Dockhand's own schedule data.
- **A Home Assistant Repair issue (Settings → System → Repairs) now appears whenever
  Dockhand can't fetch part of its data** — one for schedules/environments-level
  failures, one per affected environment listing whichever of its own resources
  (images, networks, volumes, runtime controls, vulnerabilities, etc.) are currently
  failing to fetch. Previously the only trace of this was a warning logged and easy to
  miss; existing devices and entities are always left untouched while this is
  happening (see the Fixed section below), but there was no obvious place to actually
  go check *why* something looked stale or unavailable. Clears itself automatically
  the moment a fetch succeeds again — nothing to dismiss or clean up by hand.

### Changed

- **The "Last status" schedule sensor is no longer a diagnostic entity.** It now
  shows in the main section of a schedule device rather than tucked under
  "Diagnostic," matching how every other "current status" sensor in this
  integration is treated (stack status, git stack sync status). It's also now the
  more complete of the two schedule sensors: alongside its existing execution
  details, it carries `name`, `description`, `is_system`, `cron_expression`,
  `enabled`, `environment`, and `schedule_type` — the last four duplicated from
  "Next run" (which keeps them too, unchanged) rather than moved, so nothing
  already depending on them there is affected.

### Fixed

- **A transient API failure fetching containers, stacks, schedules, images, networks,
  volumes, or git stacks could silently look identical to "this is genuinely empty
  now," causing the corresponding entities and devices to be wrongly removed as
  confirmed-deleted.** Reported directly: schedule entities disappearing with no
  clear cause, suspected to follow a DNS resolution failure or similar transient
  network issue. Root cause: several per-resource fetches were gathered with
  `return_exceptions=True` and any failure silently defaulted to an empty
  list/dict, with the overall poll still reporting success — meaning cleanup logic
  had no way to distinguish "the fetch actually failed" from "there's really
  nothing here anymore." Fixed by tracking which specific resource failed to
  fetch each cycle (not just whether the poll as a whole succeeded), and having
  cleanup logic check that signal before trusting an empty result as grounds for
  removal — for containers, stacks, schedules, images, networks, volumes, and git
  stacks (every
  resource whose data determines entity/device existence via cleanup, not just
  displayed values on already-existing entities). See `docs/ARCHITECTURE.md` §9.
- **A device removed by cleanup — correctly or incorrectly — could permanently
  lose its entities, surviving even a restart.** The device itself would come
  back correctly (device creation is idempotent), but entity creation was gated
  by an in-memory "have I already added this" cache that was never cleared when
  something removed the entity out from under it — so once an ID was ever marked
  "known," nothing ever tried to recreate it again. Fixed by scoping that cache
  to the current session (`entry.runtime_data`, reset fresh on every reload or
  restart) rather than letting it persist indefinitely, and by having it
  double-check a cache hit is still actually present before trusting it — a
  device/entity removed during a session reappears correctly the next time its
  data is confirmed genuinely back, without needing a reload or restart at all.
  Affects every dynamically-created entity type (containers, stacks, images,
  networks, volumes, schedules, git stacks, update entities, and the
  per-environment sensors) — same underlying mechanism, all fixed together. Also
  fixed one related latent gap this surfaced: turning on "Enable container
  stats" for a container that already existed before that point would never
  create its stats sensors until a restart, since they were incorrectly nested
  inside the container's own already-registered check rather than tracked
  independently. If you were already missing entities because of the bug above
  before upgrading, reloading the integration (or restarting Home Assistant)
  after upgrading will bring them back.
- **The Stacks group device (the "Stacks" device an environment's individual
  stack devices live under) had no cleanup path at all** — unlike every other
  group device (Containers/Images/Networks/Volumes/Schedules), which all do. Not
  related to the fetch-failure or entity-recreation bugs above — the opposite
  problem, actually: an empty, no-longer-needed group device just never got
  removed once an environment's last stack was genuinely deleted. Fixed the same
  way as the Containers group device it was always meant to mirror.
- **Disabling "Enable schedules" could leave individual schedule devices behind
  permanently**, un-parented from the hub that had just been removed, instead of
  being cleaned up. Existing installs will see these disappear automatically on the
  next reload after upgrading, if any were left over from before.
- **The Images/Networks/Volumes group devices had no cleanup path at all** — toggling
  the corresponding option off correctly removed the individual entities but left an
  empty, useless group device behind indefinitely. These are now removed correctly,
  whether the option is off or the resource list is simply confirmed empty.
- **A swallowed fetch failure for `runtime_config`, `vulnerabilities`, `host`,
  `auto_update_settings`, or `recent_events` used to show a stale or misleadingly
  empty value with no indication anything was wrong** — e.g. a vulnerability count
  reading 0 when the real answer was unknown, or a container's memory limit number
  showing its last-known value (or nothing at all) indefinitely if that one fetch kept
  failing. These five don't determine entity/device *existence* the way schedules/
  images/networks/volumes/git stacks do (nothing gets deleted), so this is the
  companion fix for the other half of the same root cause: the runtime-control
  number/select entities, the vulnerabilities and Hawser-agent-version sensors, and
  the container auto-update switch now correctly report unavailable instead of a
  possibly-wrong value while their specific data can't be fetched — and the
  environment activity sensor's `recent_events` attribute reports unknown rather than
  an empty list, without affecting the sensor's own (unaffected, fast-data-derived)
  state. See `docs/ARCHITECTURE.md` §9.

### Internal

- **A container/stack lookup-by-name helper was duplicated across seven and four
  platform files respectively** (`_container()`/`_stack()` in `sensor.py`,
  `binary_sensor.py`, `button.py`, `number.py`, `select.py`, `switch.py`,
  `update.py`) — one copy (`update.py`'s) had already drifted to bypass the
  existing `_coordinator_env()` helper and reimplement its equivalent manually,
  functionally identical but a real example of exactly the kind of silent
  divergence that let the entity-recreation bug above go unnoticed in one file
  while already fixed in the others. Consolidated into `helpers.py`'s new
  `_find_container()`/`_find_stack()`, same move this file's own `_coordinator_env()`
  already made once before for the same reason. See `CONTRIBUTING.md`'s Code
  style section for the resulting guideline.

## [1.8.2] - 2026-07-28

### Fixed

- **The "containers" sensor's pending-updates reporting is now split into three attributes**:
  `pending_updates` (containers eligible for a bulk update — excludes system containers, which
  Dockhand's own bulk-update action was never meant to touch), `pending_system_updates` (system
  containers only), and `pending_updates_total` (both combined). Previously a single
  `pending_updates` attribute undercounted real pending updates on system containers, matching a
  quirk of Dockhand's own dashboard tile. **If you have an automation or template using
  `pending_updates` to mean "any container needs an update," switch it to `pending_updates_total`**
  — `pending_updates` now specifically means "eligible for the bulk-update button."
- **A configured API URL with incidental leading/trailing whitespace** (e.g. from copy-pasting)
  could produce a malformed link, silently breaking every "open in Dockhand" link the companion
  cards set. Existing configurations are corrected automatically — no need to re-enter anything.
- Identifiers used in Dockhand API requests are now properly encoded, fixing a rare bug for
  stacks/containers with spaces or other special characters in their names, and adding defense in
  depth against a maliciously crafted identifier from a compromised Dockhand instance.

## [1.8.1] - 2026-07-24

### Added

- **New "Enable update entities" option** (Settings → Configure, on by default). Turn it off if
  you manage container updates another way and don't want Dockhand's containers showing up in
  Home Assistant's own update management. The "Update all" button disappears when this is off;
  "Check for updates" and "Enable precise update versions" keep working regardless, since
  checking for updates on its own doesn't change anything.
  ([#23](https://github.com/raetha/ha-dockhand/issues/23))
- The "Check for updates" button now always appears on every environment device and no longer
  needs "Enable precise update versions" turned on to work. Pressing it forces an immediate
  check against Dockhand and updates whatever's enabled locally right away, instead of waiting
  for the next scheduled poll.

### Fixed

- Update entities could keep showing "update available" for up to 24 hours after the update had
  already been applied, when "Enable precise update versions" is on. The "Update all" button
  could also disagree with what the individual update entities showed, for the same reason.
- The very first setup screen (shown once, when adding the integration) had been out of date
  since before 1.8.0 — missing a couple of options that the later Configure screen already had.

## [1.8.0] - 2026-07-21

### Added

- **New "Enable container stats" option** (Settings → Configure) — creates the per-container
  CPU, memory, network, and block I/O sensors, instead of not creating them at all until you turn
  it on. Off by default since it's a lot of entities most people don't need. Genuinely gates the
  underlying stats API call too, not just entity creation — when off, that call isn't made at all
  (previously it ran unconditionally regardless of the option; fixed to actually skip it, since
  nothing consumes the result when it's off). A container that's stopped, or drops out of the
  stats response for any other reason, reports these sensors as unavailable rather than a stale
  or zero reading. Turning the option off now correctly removes any previously-created stats
  entities via the existing cleanup system, the same way enable_images/enable_volumes/
  enable_networks already do — they weren't being cleaned up before because they were always
  being created (just disabled-by-default) regardless of the option. If you'd already manually
  enabled any of these sensors on an earlier release, a one-time migration turns this option on
  automatically so you don't lose them.

- **CPU usage sensor now includes a `top_containers` attribute** (top 5 by CPU, with name/CPU%/
  memory%) when "Enable container stats" is on — same underlying data as the per-container
  sensors, just ranked and attached to one entity instead of needing all of them individually
  enabled. Lets a dashboard show "top containers by CPU" with one entity instead of many.

- **Stack status, container state, and container update entities now include a `name`
  attribute** — the raw Docker name (e.g. `traefik`), not the full device display name (e.g.
  "Forseti – Containers – Traefik") — for dashboards that want to show just the name. Stack
  status also gained a `type` attribute (`Internal`/`Git`/`Untracked`).

- **New companion repo: [ha-dockhand-cards](https://github.com/raetha/ha-dockhand-cards)** —
  Lovelace dashboard cards (environment, environment overview, vulnerability, stack, and
  container) built on top of this integration's entities. Separate HACS install (category:
  Dashboard/Plugin), since a card is a frontend resource, not part of this integration.

- **New "Connection type" sensor per environment** — socket / direct / Hawser (standard or
  edge), matching Dockhand's own connection-type indicator, with a matching icon per type.
  Enabled by default.

- **New consolidated "Disk usage" sensor per environment** (disabled by default), replacing the
  earlier separate "Containers disk usage" and "Build cache size" sensors — one sensor now
  covers images, volumes, containers, and build cache size together, matching Dockhand's own
  disk-usage breakdown. A one-time migration removes the two retired sensors' registry entries
  automatically, rather than leaving them to orphan.

- **Stack status and "Containers in stack" sensors now include a `container_names` attribute**
  (sorted alphabetically), and the "Updates available" sensor gained a `pending_container_names`
  attribute (also sorted) listing just the containers with a pending update — useful for a
  dashboard that wants the container list at a glance without navigating away.

- **New: "Redeploy" button on internal stacks** — pulls the latest image
  for each service and redeploys, recreating only what actually
  changed. Named and behaves exactly like Dockhand's own Redeploy
  popover, including its own literal button title. Not created for
  git-tracked or Untracked stacks (git stacks already have their own
  Deploy/Sync from Git button, with different mechanics — see the
  README for why they aren't identical) or for a stack containing a
  system container.

- **New: bulk "Update all" button per environment**, appearing only
  while at least one container has a pending update — matching
  Dockhand's own "Update all" button, including its name and the fact
  that it doesn't exist at all when there's nothing to update, not just
  disabled. Updates every pending container in one batch (with
  vulnerability scanning, same as individual updates) instead of one
  API call per container.

- **New: "Updates available" sensor on each stack**, showing whether any
  container in the stack has a pending image update, with an update
  count attribute. Requires Dockhand 1.0.37 or later — automatically
  skipped on older versions rather than requiring any configuration.

- **Update entities now appear automatically** for every container in an
  environment where update-check is enabled in Dockhand — no setup
  required. They show the current image tag, flip to "update-pending" as
  soon as Dockhand notices an update is available, and Install works
  right away.

  The old **Enable container updates** option is renamed **Enable
  precise update versions**. It's no longer required to get update
  entities at all — turning it on now just upgrades them to show exact
  image versions (digests) via periodic registry checks. Your existing
  setting is carried over automatically.

- **New git stack entities** for git-tracked stacks: sync status, last
  sync time, and sync error, plus a Deploy/Sync from Git button (its
  name and icon match Dockhand's own equivalent exactly, including
  switching between the two depending on whether the stack is currently
  running) and an Auto-deploy switch.

- **New container Auto-update switch** — toggle Dockhand's own scheduled
  auto-update check for a container directly from Home Assistant.

- **New runtime controls** (opt-in via **Enable runtime controls**) for
  containers not managed by a Compose stack: adjust memory limit, CPU
  limit, process limit, and restart policy without recreating the
  container. Includes an automatic safety check that reverts a
  memory-limit change and raises a repair issue if it causes the
  container to stop running.

- **Stack devices now show their type** (Internal, Git, or Untracked) so
  you can tell at a glance why a stack does or doesn't have the git sync
  entities above.

- **Activity events sensor now includes a `recent_events` attribute**
  (last 10 events, when activity collection is on for that environment)
  alongside the existing today/total counts — useful for dashboards that
  want to show a live feed without a separate integration.

- **Online sensor now includes a `labels` attribute** listing the tags
  you've assigned to the environment in Dockhand.

- **New "Vulnerabilities" sensor per environment** (disabled by default —
  enable it in **Settings → Entities**), showing the total finding count
  from Dockhand's own vulnerability scanner with a severity breakdown
  (critical/high/medium/low) and scan coverage as attributes. Only polled
  when vulnerability scanning is enabled for that environment.

- **New sensors, disabled by default** (enable what you want in
  **Settings → Entities**): host platform (with an `architecture`
  attribute), Docker version, and last boot time; an "Image pruning"
  sensor; and Hawser agent identity details as attributes on the Hawser
  version sensor (edge-mode connections only).

- **A few existing sensors gained useful attributes** instead of new
  entities: CPU count on CPU usage, and environment name/connection
  details on the Online sensor.

### Changed

- **The "Updates available" sensor on each stack no longer uses the "Problem" device class**,
  which made a routine available update look like something was wrong. It now shows as a plain
  on/off sensor instead.

- **Changing an option now takes effect immediately** (a reload happens automatically) instead of
  waiting for the next poll or requiring a manual reload of the integration.

- **"Update all" button no longer includes a live count in its name**
  (was "Update all (3)") — now a plain "Update all containers". A changing
  friendly_name on a persistent entity read as confusing churn; the count
  is still visible via the button's own state/attributes if needed.

- **"Host last boot" renamed to "Uptime"**, matching Dockhand's own API
  field name. Still a timestamp under the hood (boot time) — set the
  entity's own "Display as: Relative time" option in Home Assistant if you
  want it to read "2 days ago" rather than a fixed date/time; that's a
  native HA display option for any timestamp sensor, not something this
  integration needs to compute itself.

- **Environment sub-devices (Containers, Stacks, Networks, Images, Volumes)
  now show as model "Environment Group"** instead of "Environment" — makes
  it clear at a glance which device is the actual environment versus one of
  its groupings, in Home Assistant's own device list as well as when
  picking a device for a dashboard card.

- **The environment device's settings link now opens that specific
  environment's edit form** (`/settings?tab=environments&edit=<id>`) instead
  of the generic environments list — matches what Dockhand's own dashboard
  settings gear does.

- **Installing a container update now runs vulnerability scanning** (if
  configured on the environment) and **honors your configured blocking
  policy** — matching what Dockhand's own UI does. Install progress is
  also more accurate.

- **"Activity logging" renamed to "Activity collection"**, to match
  "Metrics collection".

- **The container/stack Start-Stop switch, Restart button, container
  Auto-update switch, and runtime controls (memory/CPU/process limits,
  restart policy) are no longer created for Dockhand's own
  infrastructure** (its management container, or a Hawser agent) — or,
  for the switch and button, for a stack containing one. This prevents
  accidentally restarting, updating, or reconfiguring the very thing
  that lets Home Assistant manage your containers in the first place.

- **Reduced how often the integration touches your Dockhand connection
  credentials** during normal polling, and added a second layer of
  redaction in diagnostics exports as a safety net.

- **Several entity icons now match Dockhand's own** (online status,
  image/volume counts, activity/metrics/scanning/update-check status) so
  they're easier to recognize across both UIs.

### Fixed

- **Several sensors could log an `AttributeError` and fail to update instead of just going
  unavailable**, when Dockhand's API sent certain optional fields as an explicit `null` rather
  than omitting them — most visibly CPU/memory usage sensors (both the per-container ones
  originally reported in #20, and an environment-level one found during this fix), but the same
  underlying gap affected roughly two dozen call sites across nearly every entity type. Fixes
  #20.

- **A total failure to reach Dockhand (e.g. DNS resolution failure to the configured hostname)
  no longer looks like every stack and container disappearing.** It was being caught and logged
  as a warning, then quietly treated as "zero environments right now" — which fed through every
  safety check that assumes present-but-empty coordinator data is trustworthy, and could trigger
  the cleanup system to remove devices for environments that were actually just temporarily
  unreachable. Now correctly fails the update instead: entities go unavailable, nothing gets
  cleaned up, and reloading the integration while the outage persists surfaces a real "not ready"
  failure instead of a misleading success.

- **Hawser agent version now reports correctly for standard-mode
  (port-bind) connections** — it previously always showed unavailable
  for this connection type.

- **Image sensors no longer pick up a stray "_2" in their entity ID after
  a container update.** When a container is updated, Docker briefly has
  two images claiming the same name — the new one just pulled, and the
  old one not yet cleaned up. Image sensors now wait for that to settle
  before creating a new entity, so the correct one gets the clean name
  instead of a manual "recreate entity IDs" being needed afterward.

- **Health sensor is now removed if a container loses its healthcheck**
  — if an image update dropped a container's `HEALTHCHECK` instruction,
  its Health sensor previously stuck around permanently showing stale
  data instead of being cleaned up.

## [1.7.4] - 2026-07-06

### Changed

- **Poll intervals now enforce minimum values** — the options flow rejects
  intervals below 10 s (fast), 30 s (slow), and 300 s (update checks).
  Zero or negative values previously caused the coordinator to refresh in
  a tight loop, hammering the Dockhand API. Existing stored values are
  unaffected until the options form is next submitted.

- **Diagnostics redact container and image labels** — Docker labels can
  carry secrets (e.g. reverse-proxy basic-auth hashes), and diagnostics
  are commonly attached to public bug reports. The compose-vs-freestanding
  summary counts are unaffected.

### Fixed

- **Health sensor now appears without a restart when a container gains a
  healthcheck** — previously, if a container was recreated from an image
  that added a `HEALTHCHECK` instruction after the integration was set up,
  its Health sensor was not created until Home Assistant restarted or the
  integration was reloaded.

- **Duplicate Docker hosts get complete network entities** — when two
  environments point at the same Docker host (e.g. a direct connection and
  a Hawser agent during migration), they report identical network IDs.
  Network entities were previously only created for the first environment
  seen; each environment now gets its own set.

### Internal

- `bump_version.sh` now inserts the dated release heading beneath
  `## [Unreleased]` (so drafted notes become the release notes) and
  maintains the compare links at the bottom of this file automatically.
  Previously it prepended an unbracketed heading above `[Unreleased]`,
  which is how earlier releases ended up with `— TBD` headings. It also
  no longer requires a clean working tree — the version bump can be
  committed together with the release's other changes in a single commit
  (a warning is printed if `manifest.json` or `CHANGELOG.md` themselves
  have uncommitted edits, since the script rewrites both).
- Removed hardcoded test counts from `quality_scale.yaml` and hardcoded
  HA versions from `run_tests.sh` — CI and `requirements_test.txt` are
  authoritative.

## [1.7.3] - 2026-06-23

### Fixed

- **Multiple Dockhand instances now supported** — entity unique IDs were
  previously scoped only to environment and container name, causing collisions
  when two Dockhand integrations shared the same environment or container
  names (e.g. both having an environment `1` with a container named
  `dockhand`). Unique IDs are now prefixed with the config entry ID, making
  them globally unique regardless of how many Dockhand instances are
  configured. Closes #14.

  **Automatic migration:** existing installations are migrated automatically
  on first startup after upgrade. No manual action is required for single-
  instance users. Users with multiple Dockhand instances configured
  simultaneously should reduce to one instance before upgrading, then add
  the others back afterward.

### Internal

- Unique ID format changed from `dockhand_{type}_{env_id}_{discriminator}`
  to `{entry_id}_{env_id}_{type}_{discriminator}`, placing the config entry
  ID first and the environment ID before the object type for a consistent
  instance → environment → object hierarchy.

## [1.7.2] - 2026-06-12

### Changed

- **Update entity ID simplified** — update entity IDs no longer include the
  `_image_update` suffix (e.g. `update.myenv_containers_mycontainer` instead
  of `update.myenv_containers_mycontainer_image_update`). This aligns with
  the standard HA pattern for devices that have a single update entity, used
  by ESPHome, UniFi, and others. **Action required:** if you reference the
  old entity ID in automations, dashboards, or scripts, update them after
  upgrading. HA will show the old entity as unavailable until reassigned; use
  **Settings → Devices & Services → Entities** to find and update references.

- **Update warning styling** — warnings in the update entity release notes
  (vulnerability scanner notice, system container notice, updates-disabled
  notice) now use the native `<ha-alert>` component instead of plain emoji
  text, matching the visual style used by HACS and other integrations. The
  scanner and system container warnings use `warning` style; the
  updates-disabled notice uses `info` style. The `release_summary` field is
  no longer populated (consistent with HACS).

- Added guidance to the README on how to exclude containers from HA using
  the existing `dockhand.hidden=true` Docker label, HA's device disable
  feature, and bulk device selection for larger installs.

### Internal

- **Migration functions extracted to `migration.py`** — the two one-time
  registry migration functions (introduced in 1.4.1 and 1.5.0) have been
  moved from `__init__.py` into a dedicated `migration.py` module. Functions
  are now named by the version they target (`migrate_1_4_0_*`,
  `migrate_1_5_0_*`) to make future retirement straightforward. No behaviour
  change.

- **Test suite converted to pure pytest** — `test_api.py`, `test_entities.py`,
  and `test_workflows.py` have been converted from `unittest.TestCase` to
  standard pytest functions and fixtures, consistent with the rest of the
  suite. Test count unchanged at 356.

## [1.7.1] - 2026-06-05

### Fixed

- **Container update timeout too short** — the `batch-update` API call used the
  same 30-second timeout as read endpoints. A pull-and-recreate can take
  considerably longer for large images or slow connections, causing HA to report
  failure even when Dockhand completed the update successfully (Fixes #11).
  The timeout for this operation is now 300 seconds.
- **Update action errors not logged** — when `async_install` raised a
  `HomeAssistantError` the underlying exception was only surfaced in the HA
  frontend string, not in the log. The full exception type and message are now
  logged at `ERROR` level, making timeout vs. API error vs. network failure
  distinguishable from the HA log.
- **Container stat sensor icons missing** — the eight container resource sensors
  added in 1.7.0 (CPU %, memory usage/percent/limit, network rx/tx, disk
  read/write) were not assigned icons in `icons.json`. They now have distinct
  icons matching their environment-level counterparts.
- **Reconfigure flow corrected** — the Reconfigure step now shows only
  connection settings (URL, SSL, API token), matching standard HA convention.
  Previously it duplicated the full options form including poll intervals and
  feature flags, which belong in **Configure** instead.
- **API token missing from Reconfigure** — users can now update, rotate, or
  clear their API token directly from the Reconfigure step without needing to
  delete and re-add the integration. The token field is pre-populated and
  masked — clear it to disable authentication (you will be prompted again if
  the server still requires it), or enter a new value to rotate credentials.
- **API token fields masked** — token entry fields across all flow steps now
  render as password inputs, preventing shoulder-surfing and accidental exposure
  of credentials in screenshots.
- **Options step added to initial setup** — poll intervals and optional feature
  flags (schedules, images, volumes, networks, container updates) are now
  presented as step 3 of the setup wizard, so new users can configure everything
  without needing to find the Configure button afterwards. Options are stored in
  `entry.options` from the start, consistent with the existing Configure flow.

## [1.7.0] - 2026-06-01

### Added

- **Container resource stats sensors** — eight new diagnostic sensors are now
  created for every container, all disabled by default. Enable only the ones
  you care about; enabled/disabled state survives container recreation
  (entity registry is keyed on `env_id` + container name, both stable).
  - **CPU usage** (`%`) — current CPU as a percentage of total host capacity
  - **Memory usage** (bytes, displayed in MiB) — effective memory in use
    (cache excluded); includes `memory_cache_bytes` as a state attribute
  - **Memory usage %** — memory used relative to the configured limit (or host
    RAM when no limit is set)
  - **Memory limit** (bytes, displayed in MiB) — configured container memory
    limit, or host RAM when unconstrained; useful when explicit limits are set
  - **Network in / Network out** (bytes, displayed in MiB) — cumulative bytes
    received/transmitted; resets to zero on container restart
    (`TOTAL_INCREASING` state class)
  - **Disk read / Disk write** (bytes, displayed in MiB) — cumulative block
    I/O; resets on restart (`TOTAL_INCREASING` state class)

  Stats are fetched via a single bulk API call per environment
  (`GET /api/containers/stats?env=N`) on every fast-coordinator cycle (60 s
  default), rather than one call per container. Stopped, exited, or created
  containers are absent from the stats response and show as unavailable until
  running again.

  Resolves https://github.com/raetha/ha-dockhand/issues/10

### Internal

- Migrate test suite from `ha_stubs.py` to `pytest-homeassistant-custom-component`
  (PHCC 0.13.333, pinned to HA 2026.5.4). Eliminates 700-line hand-rolled stub
  layer; all tests now run against real HA internals. `test_api.py` and
  `test_workflows.py` remain HA-independent unit tests runnable anywhere.
  `pytest.ini` updated with `asyncio_mode = auto`. Full suite requires Python
  3.14.2+ — run locally via `pytest tests/` in a PHCC venv (see
  `docs/development.md`), or rely on CI for authoritative results.

## [1.6.0] - 2026-05-22

> **Action recommended for all existing users:** After upgrading to 1.6.0,
> go to **Settings → Entities**, filter by the Dockhand integration, select
> all entities, open the **⋮ menu**, and choose **"Recreate entity IDs of
> selected"**. This refreshes all entity_ids to the new naming convention
> (see *Entity naming redesign* below). Without this step, new entities
> (e.g. from new containers or stacks) will use the new convention while
> existing entities keep their old ids, causing inconsistency.
>
> **Note:** Recreating entity_ids will temporarily break any dashboards,
> automations, or templates that reference the old entity_ids. Update those
> references after running the recreate step. The change is a one-time
> migration — entity_ids are stable after this point.

**Additional breaking changes** — see full notes below.

### Changed

- **Device registration consolidated.** All `async_get_or_create` calls
  previously duplicated between `__init__.py` and `sensor.py` are now
  exclusively in `helpers.py` via `_ensure_env_devices` and
  `_ensure_hub_devices`. A side-effect of the duplication was the
  environment hub device being registered without `entry_type=SERVICE` in one
  path, causing it to appear as physical hardware in the HA device registry.
- **Compose label check centralised.** The inline `com.docker.compose.project`
  label extraction appeared in six places across five files. Replaced with a
  single `_compose_project(container)` helper in `helpers.py`.
- **Container health sensor** is now enabled by default. It is only ever created
  when the container has a Docker healthcheck, so it is never
  permanently unavailable.
- **Containers group device** (`<Environment> – Containers`) is now removed when
  all containers in an online environment are Compose-managed. Previously the
  empty group device persisted indefinitely.
- `docs/device_class_matrix.md` fully updated: correct model names, all entity
  types, enabled/disabled defaults, three-coordinator architecture.

#### Migration

**Container image sensor removed.** If you had manually enabled the per-container
`Image` sensor (disabled by default), it will disappear after upgrading. The same
value is available as the `image` attribute on the container's `State` sensor:

```yaml
{{ state_attr('sensor.mycontainer_state', 'image') }}
```

**Container health sensor now enabled by default.** Containers with a Docker
healthcheck configured will now have their `Health` sensor enabled. Note: if
you upgraded from an earlier version, already-registered health sensors will
not be auto-enabled — enable them once manually in Settings → Entities. New
installations and new containers will have the sensor enabled automatically.

**Activity events sensor state class changed.** Changed from `TOTAL_INCREASING`
to `MEASUREMENT` (disabled by default). Existing long-term statistics may show
a chart discontinuity at the upgrade point.

**Restart button entity_ids renamed** ([#8](https://github.com/raetha/ha-dockhand/issues/8)).
Container restart buttons are now `button.<env>_containers_<name>_restart` and
stack restart buttons are `button.<env>_stacks_<name>_restart`. See **Entity
naming redesign** below for full details and migration instructions.

#### Entity naming redesign ([#8](https://github.com/raetha/ha-dockhand/issues/8))

All container, stack, image, network, and volume entity_ids now include the
object type as a segment, making them unambiguous without looking up which
device they belong to.

**New convention: `<platform>.<env>_<type>_<name>_<attribute>`**

| Entity | Old entity_id | New entity_id |
|---|---|---|
| Container state | `sensor.myenv_mycontainer_state` | `sensor.myenv_containers_mycontainer_state` |
| Container health | `sensor.myenv_mycontainer_health` | `sensor.myenv_containers_mycontainer_health` |
| Container switch | `switch.myenv_mycontainer` | `switch.myenv_containers_mycontainer` |
| Container restart | `button.myenv_mycontainer_restart` | `button.myenv_containers_mycontainer_restart` |
| Container update | `update.myenv_mycontainer_image_update` | `update.myenv_containers_mycontainer_image_update` |
| Stack status | `sensor.myenv_mystack_status` | `sensor.myenv_stacks_mystack_status` |
| Stack count | `sensor.myenv_mystack_containers` | `sensor.myenv_stacks_mystack_containers` |
| Stack switch | `switch.myenv_mystack` | `switch.myenv_stacks_mystack` |
| Stack restart | `button.myenv_mystack_restart` | `button.myenv_stacks_mystack_restart` |
| Image | `sensor.mycontainer` | `sensor.myenv_images_mycontainer` |
| Network | `sensor.mynetwork` | `sensor.myenv_networks_mynetwork` |
| Volume | `sensor.myvolume` | `sensor.myenv_volumes_myvolume` |

Env-level entities (CPU, memory, container count, etc.) and schedule entities
are unchanged.

**What drives the change:** Container and stack devices are now named
`""{Env} – Containers – {name}""` and `"{Env} – Stacks – {name}"`. HA slugifies
these device names to form the entity_id prefix. Image/network/volume sensors
now use `has_entity_name = True` so their group device names
(`"{Env} – Images"`, etc.) prefix their entity_ids. Container and stack switches
are now primary entities with no name suffix — the device name carries full
context (`switch.myenv_containers_mycontainer` rather than
`switch.myenv_mycontainer`), following HA convention for the principal
on/off entity of a device.

**Migration:** Entity_ids are not automatically migrated — unique_ids are stable
so no data is lost. To refresh entity_ids to the new convention: go to
**Settings → Entities**, filter by the Dockhand integration, select all
entities, open the **⋮ menu**, and choose **"Recreate entity IDs of selected"**.
Update any automations or templates that reference old entity_ids after the
refresh.

### Removed

- **Container image sensor** (`DockhandContainerImageSensor`). The image name
  is already the `image` attribute on each container's `State` sensor.
- Dead helpers `_container_group_device()` and `_stack_group_device()` from
  `helpers.py` (defined but never called).
- `image` translation key from `strings.json`, all translation files, and
  `icons.json`.

### Fixed

- **Action exception handling:** all action methods in `button.py`, `switch.py`,
  and `update.py` now raise `HomeAssistantError` with a translatable message on
  failure. Previously, raw API exceptions propagated unhandled. Two exception
  translation keys added to `strings.json`: `action_failed` and
  `container_not_found`.
- **Environment deletion left container and stack devices orphaned**
  ([#9](https://github.com/raetha/ha-dockhand/issues/9)). When a Dockhand
  environment was deleted, the env hub and group devices were correctly removed
  but container and stack child devices and their entities were left behind. The
  cleanup guard `env_id in online_env_ids` evaluated to false for deleted
  environments (which are absent from both `env_ids` and `online_env_ids`), so
  cleanup was skipped. The fix checks `env_id not in env_ids` first (deleted →
  remove unconditionally) before applying the offline guard (exists but offline →
  preserve). The same two-case logic is applied to image, network, volume, and
  update entity cleanup, and the `slow_valid` guard no longer blocks
  deleted-environment entity removal.
- **Restart button entity_id collision when container and stack share a name**
  ([#8](https://github.com/raetha/ha-dockhand/issues/8)). When a container and
  stack shared the same name, both restart buttons produced the same entity_id
  (e.g. `button.myenv_mycontainer_restart` for both), with HA assigning `_2` to
  the second. Resolved by the entity naming redesign — container and stack devices
  now carry the type in their name (`myenv – Containers – mycontainer` vs
  `myenv – Stacks – mycontainer`), so the entity_ids are inherently distinct
  (`button.myenv_containers_mycontainer_restart` vs
  `button.myenv_stacks_mycontainer_restart`) without any translation key changes.
- **Activity events sensor** used `TOTAL_INCREASING`, causing HA to log errors
  when the Docker daemon restarted and the event count reset. Changed to
  `MEASUREMENT`.
- **Schedule device naming.** Schedule devices were previously named only by
  their task name, so they did not group together visually in the HA device
  list. Now named `"Dockhand – Schedules – {task name}"` so all schedule
  devices sort and group together. Entity_ids become
  `sensor.dockhand_schedules_{name}_next_run` etc. HA intentionally displays
  the integration icon for all update entities — custom icon entries have no
  effect and are contrary to HA quality scale guidance.
- `icons.json` was missing an entry for the `check_updates` button. Added
  `mdi:cloud-search`.
- Five sensor classes had docstrings placed after a class attribute, so Python
  did not treat them as class docstrings. Corrected.
- README: model names in device diagram corrected (`Container`, `Stack`);
  stale credential wording removed; `dockhand.hidden=true` container note added;
  `Health` entity description updated.

### Internal

- `test_entities.py` refactored: 8 classes → 15, 89 tests → 119. Logically
  unrelated tests moved out of `TestSlowSensors` into their own classes.
- New coverage: `HomeAssistantError` propagation for all action methods,
  `_compose_project` helper (6 cases), `_container_has_healthcheck` (7 cases),
  container state `image` attribute, stack status `container_count` attribute.
- Test count: 222 → 254.

## [1.5.1] - 2026-05-19

### Fixed

- Container devices, sensors, switches, and buttons now persist across image
  updates and container recreation. Container devices previously used the
  Docker hash ID as their identifier — this changed on every container
  recreation, removing all container entities and losing historical data,
  automation history, and area assignments. Devices are now keyed on
  `container_{env_id}_{name}`, which is stable. Docker enforces unique
  container names per host, making this a safe key.
- Update entities no longer disappear after triggering an image update. With
  container devices now name-based and stable, update entities correctly
  remain attached to their container device across recreation.
- All API calls that act on a container (start, stop, restart, update) now
  look up the current container ID from coordinator data at call time, rather
  than using the ID stored at entity creation time.
- Automatic migration of existing container device identifiers and entity
  unique_ids from all pre-1.5.1 formats. No manual action required.

## [1.5.0] - 2026-05-15

### Added

- Container device identifiers now include the environment ID
  (`container_{env_id}_{docker_hash}`), enabling precise per-environment
  cleanup. Previously the identifier was `container_{docker_hash}` with no
  env scoping, which required a conservative "any env offline = skip all
  container cleanup" rule. Now only containers belonging to an offline
  environment are protected — containers on other online environments are
  cleaned up normally.
- Automatic migration of existing container device identifiers from the old
  format to the new format on first load. No manual action required.
- Update entity release notes now display in full via HA's more-info dialog.
  The `release_summary` attribute has a 255-character limit; all content is
  now in `async_release_notes` (full Markdown, no length limit) with a brief
  one-liner kept in `release_summary`.

### Changed

- Removed legacy network and volume *device* cleanup code that handled
  pre-1.2.0 installs.

### Fixed

- Schedule devices and entities are no longer removed ~60 seconds after a
  reload or HA restart. Two bugs: (1) the live set used `schedule_{id}` as
  the device identifier, but devices are registered as `schedule_{id}_{type}`
  — so every schedule always appeared stale; (2) when `enable_schedules=False`,
  the empty schedule list was treated as "all schedules deleted."
- Container, stack, image, network, volume, and update entities are no longer
  removed when a Docker host is temporarily offline (e.g. during a reboot).
  The fix checks the `online` field from each environment's dashboard stats
  and skips cleanup for any offline environment. Permanently deleting an
  environment from Dockhand still triggers a full cleanup.
- The `schedules_hub` device is now removed when `enable_schedules` is
  disabled, closing a cleanup gap where it had no removal path.

## [1.4.1] - 2026-05-08

### Added

- Update entities display a warning when vulnerability scanning is enabled on
  the environment. The `batch-update` API endpoint does not apply scanning —
  that workflow is only available through the Dockhand UI.

### Fixed

- Update entities no longer disappear after triggering an image update.
  Container IDs (Docker hashes) change on every container recreation, so
  update entities keyed on container ID were removed by the cleanup routine
  after each update. Entity identity is now keyed on `(env_id,
  container_name)` which is stable across recreation.
- Update entity unique_ids are automatically migrated from the 1.4.0
  container-ID-based scheme on first load.

## [1.4.0] - 2026-05-06

### Added

- **Container update entities** — an optional `update` platform adds one
  [`UpdateEntity`](https://developers.home-assistant.io/docs/core/entity/update/)
  per container. Enable via **Configure → Enable container update entities**.
  - Update availability is checked on a configurable interval (default 24 h)
    via `POST /api/containers/check-updates`
  - Installed and latest versions shown as short digest hashes
  - **Install** triggers a pull-and-recreate via `batch-update`. Note:
    vulnerability scanning is not applied by this endpoint
  - Install is suppressed for system containers and containers with the
    `dockhand.update=false` label
- **"Check for image updates" button** on each environment device, for
  on-demand update checks without waiting for the scheduled poll.

### Changed

- Dashboard stats are now fetched in a single `GET /api/dashboard/stats` call
  per poll cycle instead of one call per environment.
- Registry cleanup consolidated into a single function covering all resource
  types, replacing three separate functions with inconsistent guard logic.
  Environment, group, and schedule devices are now properly removed when
  permanently deleted from Dockhand.
- The update coordinator reuses the fast coordinator's environment list
  instead of making a redundant `GET /api/environments` call.

### Fixed

- Entity names now correctly use translated strings in all supported languages.
  26 entity classes had a hardcoded `_attr_name` overriding the translation
  system, so non-English users always saw English names.

## [1.3.1] - 2026-05-03

### Changed

- Storage sensors now use bytes as the native unit. `Containers disk usage`
  and `Build cache size` previously converted to MiB before storing. They now
  store the raw byte value with `suggested_unit_of_measurement = MiB`, letting
  HA handle display conversion and allowing users to change the unit per-entity.
  **Note:** automations comparing raw sensor state values in MiB need updating
  to use byte values.

### Fixed

- CPU usage sensor reported values up to 100× too high. `cpuPercent` from the
  API is already a percentage; the sensor was incorrectly multiplying by 100.

## [1.3.0] - 2026-05-01

### Added

- Machine-generated translations for 10 languages: German, Spanish, French,
  Italian, Norwegian Bokmål, Dutch, Polish, Portuguese, Swedish, and
  Simplified Chinese. All translatable strings are covered.
- `CONTRIBUTING.md` with guidance for correcting translations and submitting
  new languages.

## [1.2.0] - 2026-04-28

**Breaking change** — session-cookie authentication has been removed. The
integration now uses Dockhand API tokens exclusively.

Requires **Dockhand ≥ 1.0.26**.

### Changed

- Token authentication via `Authorization: Bearer dh_...` replaces session
  cookies. Tokens do not expire, eliminating periodic re-auth prompts.
- Setup flow probes the server first; a token is only requested on 401.
- Stack start/stop/restart actions now send `Accept: application/json`,
  causing Dockhand to execute synchronously and return real results.
- Minimum Python version raised to 3.14 (matching HA 2026.3).

#### Migration

Existing installations will be flagged for re-authentication on the next HA
restart. Go to **Settings → Devices & Services → Dockhand →
Re-authenticate**, generate a token under **Profile → API tokens** in
Dockhand, and paste it in.

No-auth installations are unaffected.

## [1.1.0] - 2026-03-19

### Added

- No-auth support for Dockhand instances with authentication disabled. The
  setup flow probes the server first and skips credentials if no 401 is
  returned.

### Fixed

- Setup called `async_login()` even for no-auth installs, causing 400 errors.
- MFA token submission failed after the config flow rewrite.

## [1.0.1] - 2026-03-19

### Fixed

- Stack devices pre-registered with bare name instead of environment-prefixed
  name, causing entity ID collisions across environments.
- Stale cleanup listeners registered after platform setup, allowing old and
  new devices to briefly coexist and trigger `_2` suffixes.
- Stale image, network, and volume entities not cleaned up until the next slow
  poll; cleanup now runs immediately on setup.
- `icons.json` entries never applied due to missing `entity` section in
  `strings.json` and missing `_attr_translation_key` on entities.

## [1.0.0] - 2026-03-08

Initial stable release.

[Unreleased]: https://github.com/raetha/ha-dockhand/compare/2.3.2...HEAD
[2.3.2]: https://github.com/raetha/ha-dockhand/compare/2.3.1...2.3.2
[2.3.1]: https://github.com/raetha/ha-dockhand/compare/2.3.0...2.3.1
[2.3.0]: https://github.com/raetha/ha-dockhand/compare/2.2.0...2.3.0
[2.2.0]: https://github.com/raetha/ha-dockhand/compare/2.1.0...2.2.0
[2.1.0]: https://github.com/raetha/ha-dockhand/compare/2.0.1...2.1.0
[2.0.1]: https://github.com/raetha/ha-dockhand/compare/2.0.0...2.0.1
[2.0.0]: https://github.com/raetha/ha-dockhand/compare/v1.11.3...2.0.0
[1.11.3]: https://github.com/raetha/ha-dockhand/compare/v1.11.2...v1.11.3
[1.11.2]: https://github.com/raetha/ha-dockhand/compare/v1.11.1...v1.11.2
[1.11.1]: https://github.com/raetha/ha-dockhand/compare/v1.11.0...v1.11.1
[1.11.0]: https://github.com/raetha/ha-dockhand/compare/v1.10.2...v1.11.0
[1.10.2]: https://github.com/raetha/ha-dockhand/compare/v1.10.1...v1.10.2
[1.10.1]: https://github.com/raetha/ha-dockhand/compare/v1.10.0...v1.10.1
[1.10.0]: https://github.com/raetha/ha-dockhand/compare/v1.9.4...v1.10.0
[1.9.4]: https://github.com/raetha/ha-dockhand/compare/v1.9.3...v1.9.4
[1.9.3]: https://github.com/raetha/ha-dockhand/compare/v1.9.2...v1.9.3
[1.9.2]: https://github.com/raetha/ha-dockhand/compare/v1.9.1...v1.9.2
[1.9.1]: https://github.com/raetha/ha-dockhand/compare/v1.9.0...v1.9.1
[1.9.0]: https://github.com/raetha/ha-dockhand/compare/v1.8.2...v1.9.0
[1.8.2]: https://github.com/raetha/ha-dockhand/compare/v1.8.1...v1.8.2
[1.8.1]: https://github.com/raetha/ha-dockhand/compare/v1.8.0...v1.8.1
[1.8.0]: https://github.com/raetha/ha-dockhand/compare/v1.7.4...v1.8.0
[1.7.4]: https://github.com/raetha/ha-dockhand/compare/v1.7.3...v1.7.4
[1.7.3]: https://github.com/raetha/ha-dockhand/compare/v1.7.2...v1.7.3
[1.7.2]: https://github.com/raetha/ha-dockhand/compare/v1.7.1...v1.7.2
[1.7.1]: https://github.com/raetha/ha-dockhand/compare/v1.7.0...v1.7.1
[1.7.0]: https://github.com/raetha/ha-dockhand/compare/v1.6.0...v1.7.0
[1.6.0]: https://github.com/raetha/ha-dockhand/compare/v1.5.1...v1.6.0
[1.5.1]: https://github.com/raetha/ha-dockhand/compare/v1.5.0...v1.5.1
[1.5.0]: https://github.com/raetha/ha-dockhand/compare/v1.4.1...v1.5.0
[1.4.1]: https://github.com/raetha/ha-dockhand/compare/v1.4.0...v1.4.1
[1.4.0]: https://github.com/raetha/ha-dockhand/compare/v1.3.1...v1.4.0
[1.3.1]: https://github.com/raetha/ha-dockhand/compare/v1.3.0...v1.3.1
[1.3.0]: https://github.com/raetha/ha-dockhand/compare/v1.2.0...v1.3.0
[1.2.0]: https://github.com/raetha/ha-dockhand/compare/v1.1.0...v1.2.0
[1.1.0]: https://github.com/raetha/ha-dockhand/compare/v1.0.1...v1.1.0
[1.0.1]: https://github.com/raetha/ha-dockhand/compare/v1.0.0...v1.0.1
[1.0.0]: https://github.com/raetha/ha-dockhand/releases/tag/v1.0.0
