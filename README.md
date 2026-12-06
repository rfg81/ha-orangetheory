# Orangetheory Fitness (unofficial) for Home Assistant

> **Disclaimer:** This project is **not affiliated with, endorsed by, sponsored by, or connected to
> Orangetheory Fitness, LLC** or any of its studios in any way. "Orangetheory" and "Orangetheory Fitness"
> are trademarks of their respective owners and are used here only to describe what this integration
> works with. Orangetheory does not publish this API: it may stop working at any time if they change
> their app, and using it may go against their terms of service. Use at your own risk.

Adds your Orangetheory workouts and bookings to Home Assistant, using a bundled copy of the
unofficial [`otf-api`](https://github.com/NodeJSmith/otf-api) library, version 0.22.0.

## Credits

This integration would not exist without **[otf-api](https://github.com/NodeJSmith/otf-api)**
("Python OrangeTheory Fitness API Client") by **Jessica Smith**
([@NodeJSmith](https://github.com/NodeJSmith)), released under the MIT license. All the work of
reverse engineering and wrapping the Orangetheory API is hers; this repository only packages it for
Home Assistant. Her original license is kept at
[`custom_components/orangetheory/otf_api/LICENSE`](custom_components/orangetheory/otf_api/LICENSE).
See [NOTICE](NOTICE) for details.

## Install

1. Copy the `custom_components/orangetheory` folder into your Home Assistant
   `/config/custom_components/` (so you have `/config/custom_components/orangetheory/manifest.json`).
2. Restart Home Assistant.
3. Settings > Devices & services > Add integration > "Orangetheory Fitness (unofficial)".
4. Sign in with the Orangetheory app's email and password. Add it once per person.

## What you get (per account)

- Last workout (time, class, coach, studio), with splat points (zone minutes as attributes),
  calories, steps, active time, average and peak heart rate.
- Next class (time, class, coach, studio, status, waitlist position).
- Classes, splat points and calories this month.
- A "Classes" calendar: booked classes for the next 30 days and attended classes from the last month.

Updates every 60 minutes. Login tokens are kept in `/config/.storage/orangetheory/`.

## Notes

- The bundled library's `attrs<25` pin clashes with Home Assistant, which is why it is bundled
  instead of installed; only pycognito, pendulum, platformdirs and tenacity are installed.
- Changes to the bundled library: anonymize module and coloredlogs removed, imports made
  package-relative, token cache folder set through `OTF_API_CACHE_DIR`.
