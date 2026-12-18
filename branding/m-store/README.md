# M_STORE native launcher migration

This fork preserves the original application ID, entry-point UUIDs, UI, permissions and runtime code. The built-in catalog mirrors the official catalog's other components without replacing or rebuilding their packages. Its custom Store release is based on the exact published 0.9.61 source archive; only the approved launcher PNG and four version metadata fields change. Version 0.9.63 uses a native 140 × 140 RGBA image with a 124 px maximum visible extent; the high-resolution artwork remains unchanged as the master in M_STORE. This corrects the oversize 0.9.62 launcher. GPL-3.0 source and credits remain in this fork.

## Before touching the head unit

- Verify the custom release workflow passed and the complete catalog and artifact are available.
- Read the actual installed Store version, updater version, deploy version, renderer version and built-in source. Do not downgrade any component. The candidate requires the original minimum versions from the published catalog. Do not proceed if the Store is newer than the qualified release (0.9.63) or has an unexpected origin, or an install is running.
- Do not use the official full uninstall command. Do not add this fork as a separate app source: the updater may rename a source-built app to a second ID.
- The documented persistent override is `/var/opt/mgu-updater/updater.local.conf`. The built-in source ID stays `mgu-store`; only `builtin_repo` would change from `robertnisipeanu/mgu-store` to `nunovelasco-creator/MGU-Manager`. The migration needs a backup of the existing override and a working root/SSH recovery path. Preserve every other key. Restart only the updater after verifying it is idle, check the exact new Store update and original requirements in its state, and explicitly approve that one app update. Do not use Update all. Confirm the same installed ID, sources, installed apps and service health. The UI test must be done parked.
- Rollback: restore the exact original override (or remove only the new key if no override existed), restart the updater, and verify the original built-in source. The upstream documented version handling may then offer the original release; do not use full uninstall or blindly downgrade dependencies. Physical migration remains untested.

## Updates

The fork workflow discovers the official catalog every 12 hours. It fails closed if the official Store version changes, instead of publishing an unqualified new binary or overwriting an immutable version. A fresh exact source qualification and a monotonically increasing fork version are required. No runtime code modifications are made.
