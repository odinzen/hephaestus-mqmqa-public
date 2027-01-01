# Fluent, bundled

The interface text is kept in Project Fluent files (`web/i18n/*.ftl`) and formatted in the page
by Fluent's browser library, copied here so the page makes no third-party requests and works
offline and in the desktop app.

- `@fluent/bundle` version 0.19.1, from the npm registry tarball
  `https://registry.npmjs.org/@fluent/bundle/-/bundle-0.19.1.tgz`, whose SHA-512 matched the
  registry's published integrity value when it was fetched (2026-12-31).
- `fluent-bundle.js` is the tarball's `index.js` (the build that defines the global
  `FluentBundle` for a classic script), unmodified.
  SHA-256 `08fc26d9b0d7e43c8c96eeb4757a94cc48ce2b4c36b5547ebc415dc7dc94f39c`.
- `LICENSE` is the Apache License 2.0 from the projectfluent/fluent.js repository at the tag
  `@fluent/bundle@0.19.1` (the npm tarball carries none).
  SHA-256 `cfc7749b96f63bd31c3c42b5c471bf756814053e847c10f3eb003417bc523d30`.

The library is used as a dependency only; `web/i18n.js` calls its public API.
