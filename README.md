# zotero-extra-meta

Zotero 10+ plugin (`extra-meta@dotfiles.local`) that renders `Extra` metadata fields (`tex.venueabbr`, `tex.venuetag`, `tex.affiliation`, `tex.sourcecode`, `tex.projecturl`, `OpenReview`, and `arXiv`) as styled item-tree columns and editable Info-pane rows.

Venue distinctions and tracks (such as `Best Paper`, `Best Paper Finalist`, `Oral`, `Spotlight`, `Workshop`, or `Findings`) can be stored in `tex.venuetag` (with read and cleanup compatibility for `tex.venueaward` and `tex.venuetier`) or inline in `tex.venueabbr` (for example `NeurIPS 2025 (Oral)`), and render as independent venue and distinction badges in the Venue column.

## Install and update

Download the `.xpi` from the [latest stable release](https://github.com/xiaosq2000/zotero-extra-meta/releases/latest). In Zotero, open **Tools → Plugins**, choose **Install Plugin From File…** from the gear menu, and select the file.

**Upgrading from 0.1.8 or earlier:** install the first release with native updates manually over the existing plugin. Those builds cannot discover the new feed. Keep the existing plugin installed; the ID stays `extra-meta@dotfiles.local`. Subsequent updates use Zotero's plugin manager and respect its automatic update settings.

## Development

Use Node.js and Python 3 (no dependency installation required).

```sh
npm test                # JavaScript and offline release checks
npm run build           # dist/zotero-extra-meta-<version>.xpi and dist/updates.json
npm run build -- --dist /tmp/extra-meta-build  # optional isolated output
```

## Releases

Set the same stable `X.Y.Z` version in `manifest.json` and `package.json`. A matching `vX.Y.Z` tag triggers tests and publishes the two build outputs together. The workflow checks the public downloads against the build. Reruns verify existing assets instead of overwriting them; use a new version for changed bytes.

Zotero reads [updates.json](https://github.com/xiaosq2000/zotero-extra-meta/releases/latest/download/updates.json) from GitHub's latest stable release. Each feed advertises one version, copies the Zotero compatibility bounds from the plugin manifest, and binds the version-specific XPI URL to its SHA-256 digest. Keep both files on every stable release.
