# License and provenance inventory

No project license was supplied by the owner. This handoff does **not** invent a
copyright holder or grant an MIT/Apache license for the repository or fixtures.
Owner selection of a project/data/media license is pending before public reuse.
Code visibility alone is not a license grant. Do not copy dependency licenses onto
project-authored work as if they were the same grant.

Synthetic documents, gold expectations, replay responses and screenshot/video
content were authored/generated within this project with Codex assistance; no real
supplier data or customer records are used. Gold is separately specified, not a
baseline/model output, but human independent review is pending. Replays are scripted
and contain intentional errors. See `datasets/scenarios.json`, manifests and the
label-review record for provenance. Legacy walkthrough bytes remain unchanged.
The PDF generator uses standard Helvetica references; it embeds/distributes no font
software. No external images, logos, music or voice tracks were added to the video.

Direct installed runtime inventory (from local distribution metadata; exact versions
are locked by `uv.lock`; distribution license files remain authoritative):

| Package | Version | Metadata license |
| --- | --- | --- |
| Django | 5.2.19 | BSD-3-Clause |
| djangorestframework | 3.16.1 | BSD |
| psycopg / psycopg-binary | 3.3.9 | LGPL-3.0-only |
| gunicorn | 23.0.0 | MIT |
| pypdf | 7.1.1 | BSD-3-Clause |
| pydantic | 2.14.4 | MIT |
| openai | 2.54.0 | Apache-2.0 |

Playwright 1.65.2 has Apache-2.0 metadata. Its downloaded Chromium/FFmpeg binaries
have their own notices; they are development tools under ignored `work/` and are
not included in repository media. The local FFmpeg package supplies COPYING.LGPLv2.1.
PostgreSQL, Caddy, age, base images, native wheel libraries and transitive dependencies
also carry separate notices: preserve those when distributing a built image. This
inventory is not an exhaustive SBOM or a claim that redistribution review is complete.
No hosted subscriptions or third-party assets were purchased for this stage.
