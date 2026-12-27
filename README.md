# Represent Me for iPhone

[Open Represent Me](https://nfmcglinchey.github.io/represent-me/)

GitHub Pages serves the web app from `docs/`. This edition uses the December 27, 2026 data and supports installation from Safari through Share → Add to Home Screen → Open as Web App. Open it online once, then look under More to check offline availability.

## Updates

After changing a reviewed dataset or UI, run `node repack.cjs` and publish the entire directory together. The app checks for a revised service worker on launch and when it comes back to the foreground. Tap Update ready to use the new copy immediately. If offline, the last downloaded edition remains available. Government websites and address lookup require a connection.

Use `node web-tests/verify.cjs` and `node web-tests/transfer.cjs` from the repository root to check the records and history import. Use the same site address for later releases. Personal choices are stored locally and do not automatically move across devices, websites, or between Safari and standalone mode. Back up your history before moving or clearing site data.

No private histories, Apple credentials, iOS source files or site credentials are required to serve the app. There is no automatic import from another host or live congressional data feed.
