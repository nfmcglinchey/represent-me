# Represent Me for iPhone

[Open Represent Me](https://nfmcglinchey.github.io/represent-me/)

GitHub Pages serves the web app from `docs/`. The installed application displays source-dated data and supports installation from Safari through Share → Add to Home Screen → Open as Web App. Open it online once, then look under More to check offline availability.

## Updates

GitHub Actions runs the supported official House/Senate and FEC feeds at 8 AM and 8 PM Eastern (UTC schedules gated for daylight saving), and on relevant pushes or manual dispatch. Failed imports are retried and retain the last valid records. See More → Data Health for actual run results. The workflow tests and deploys the complete bundle, then checks the published health digest. The app checks for a revised service worker on launch and when it comes back to the foreground. Tap Update ready to use the new copy immediately. If offline, the last downloaded edition remains available. Government websites and address lookup require a connection.

Use `node web-tests/verify.cjs` and `node web-tests/transfer.cjs` from the repository root to check the records and history import. Use the same site address for later releases. Personal choices are stored locally and do not automatically move across devices, websites, or between Safari and standalone mode. Back up your history before moving or clearing site data.

No private histories, Apple credentials, iOS source files or site credentials are required to serve the app. The official feed is separate from the reviewed ballot/roster sample. Congress.gov, GovInfo, policy implementation, new reviewed ballots and historical agreement migration are not yet automated. A successful source fetch does not imply those features are current.
