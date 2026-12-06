# Orangetheory Fitness (unofficial) for Home Assistant

[![Home Assistant Marketplace](https://img.shields.io/badge/Marketplace-custom%20repository-orange.svg)](https://contributors.home-assistant.io/marketplace/how-it-works/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Open your Home Assistant instance and open this repository inside the Marketplace.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=rfg81&repository=ha-orangetheory&category=integration)

> **Disclaimer:** This project is **not affiliated with, endorsed by, sponsored by, or connected to
> Orangetheory Fitness, LLC** or any of its studios in any way. "Orangetheory" and "Orangetheory Fitness"
> are trademarks of their respective owners and are used here only to describe what this integration
> works with. Orangetheory does not publish this API: it may stop working at any time if they change
> their app, and using it may go against their terms of service. Use at your own risk.

> **AI disclosure:** This integration was entirely "vibe coded" with AI ([Claude](https://claude.ai)).
> The code was not written or reviewed line by line by a human. Treat it as experimental, and read the
> code before installing it if that matters to you. Bug reports and pull requests are welcome.

Adds your Orangetheory workouts and bookings to Home Assistant, using a bundled copy of the
unofficial [`otf-api`](https://github.com/NodeJSmith/otf-api) library, version 0.22.0.

## Features

- Your last workout, with calories, steps, splat points, active time, and average and peak heart rate.
- Your next booked class, including coach, studio, status, and waitlist position.
- Monthly totals for classes, splat points, and calories.
- A calendar of your booked and attended classes.
- Multiple accounts: add the integration once per person, and each account gets its own device.
- Re-authentication prompt in the UI if your password changes, with no need to remove and re-add.

## Installation

### Option 1: Marketplace (recommended)

Home Assistant 2026.11 and newer include the **Marketplace** (the former HACS) under
**Settings > Marketplace**. Nothing to install first.

1. Click the button below. It opens your Home Assistant and shows this repository in the Marketplace.

   [![Open your Home Assistant instance and open this repository inside the Marketplace.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=rfg81&repository=ha-orangetheory&category=integration)

2. Accept the Marketplace warning if it's your first time (everything there comes from independent
   developers and is not tested or supported by Home Assistant), then click **Download**.
3. Restart Home Assistant.

<details>
<summary>The button doesn't work? Add the repository by hand</summary>

1. In Home Assistant, open **Settings > Marketplace**.
2. Use the **Add from link** button and paste `https://github.com/rfg81/ha-orangetheory`.
3. Find **Orangetheory Fitness (unofficial)**, click **Download**, then restart Home Assistant.

</details>

<details>
<summary>Using an older Home Assistant (before 2026.11) with HACS?</summary>

The same button works with [HACS](https://hacs.xyz). Or add the repository by hand: in HACS, open the
three-dot menu, choose **Custom repositories**, paste `https://github.com/rfg81/ha-orangetheory`,
pick the category **Integration**, click **Add**, then download it and restart Home Assistant.

</details>

### Option 2: Manual

1. Download this repository (**Code > Download ZIP**) and unzip it.
2. Copy the `custom_components/orangetheory` folder into your Home Assistant
   `/config/custom_components/`, so you end up with
   `/config/custom_components/orangetheory/manifest.json`.
3. Restart Home Assistant.

## Setup

1. Go to **Settings > Devices & services > Add integration**.
2. Search for **Orangetheory Fitness (unofficial)**.
3. Sign in with the same email and password you use in the Orangetheory app.

To track another person, repeat the steps above with their account.

## What you get

Each account creates one device, named after the member, with these entities:

| Entity | Description |
| --- | --- |
| Last workout | Date and time of your most recent workout. Details such as class, coach, studio, and zone minutes are in its attributes. |
| Last workout splat points | Splat points earned, in `pts`. |
| Last workout calories | Calories burned, in `kcal`. |
| Last workout steps | Steps recorded. |
| Last workout active time | Active time, in minutes. |
| Last workout average heart rate | Average heart rate, in `bpm`. |
| Last workout peak heart rate | Peak heart rate, in `bpm`. |
| Next class | Start time of your next booked class. Class, coach, studio, status, and waitlist position are in its attributes. |
| Classes this month | Number of classes this month. |
| Splat points this month | Total splat points this month. |
| Calories this month | Total calories this month, in `kcal`. |
| Classes (calendar) | Booked classes for the next 30 days and attended classes from the last 31 days. |

Data refreshes every 60 minutes. Orangetheory data only changes after a class, so polling more often
wouldn't help and would only add load on their servers.

## Privacy and security

- Your email and password are stored in Home Assistant's config entry, so the integration can sign
  in again when its login expires. Anyone with access to your Home Assistant configuration can read
  them, so use the same care you would for any other saved credential.
- Login tokens are cached in `/config/.storage/orangetheory/`.
- The integration talks only to Orangetheory's servers. Nothing is sent anywhere else.

## Troubleshooting

- **"Orangetheory rejected the email or password":** check that you can sign in to the Orangetheory
  app with the same details.
- **"Could not reach Orangetheory":** wait a few minutes and try again. If it keeps failing, they may
  have changed their API (see the disclaimer above).
- **Password changed:** Home Assistant will show a re-authentication prompt. Enter the new password
  and the entities will carry on as before.
- **Something else:** turn on debug logging, reproduce the problem, and include the log in a
  [new issue](https://github.com/rfg81/ha-orangetheory/issues). Remove any personal details first.

  ```yaml
  logger:
    default: warning
    logs:
      custom_components.orangetheory: debug
  ```

## How it works

The integration uses the same cloud API as the Orangetheory mobile app, through the unofficial
[`otf-api`](https://github.com/NodeJSmith/otf-api) library. On each update it reads your member
details, workout history, and bookings (31 days back, 30 days ahead).

The bundled library's `attrs<25` pin clashes with Home Assistant, which is why it is bundled
instead of installed. Only `pycognito`, `pendulum`, `platformdirs` and `tenacity` are installed as
requirements.

Changes made to the bundled library: the anonymize module and `coloredlogs` were removed, imports
were made package-relative, and the token cache folder is set through `OTF_API_CACHE_DIR`.

## Credits

This integration would not exist without **[otf-api](https://github.com/NodeJSmith/otf-api)**
("Python OrangeTheory Fitness API Client") by **Jessica Smith**
([@NodeJSmith](https://github.com/NodeJSmith)), released under the MIT license. All the work of
reverse engineering and wrapping the Orangetheory API is hers; this repository only packages it for
Home Assistant. Her original license is kept at
[`custom_components/orangetheory/otf_api/LICENSE`](custom_components/orangetheory/otf_api/LICENSE).
See [NOTICE](NOTICE) for details.

If you find this useful, please also star her project.

## Contributing

Bug reports and pull requests are welcome in the
[issue tracker](https://github.com/rfg81/ha-orangetheory/issues). Problems with the API library
itself are best reported upstream at [NodeJSmith/otf-api](https://github.com/NodeJSmith/otf-api).

## License

The integration code in this repository is released under the [MIT License](LICENSE). The bundled
`otf_api` library remains under its own MIT license and copyright, kept in
[`custom_components/orangetheory/otf_api/LICENSE`](custom_components/orangetheory/otf_api/LICENSE).
