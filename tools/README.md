# Registry maintenance tools

The registry tools use Python 3.11+ and the production Clyth V1.0.0 SDK, packaging revision 6. Run them from this repository's root. Independently checked-out package repositories live alongside this checkout and each exposes its release assets in `artifacts/vVERSION/`.

```sh
python3 -B tools/stage-official-packages.py --workspace .. \
  --cli "$(command -v clythp)" --mirror ../verified-mirror
python3 -B tools/verify-registry.py --workspace ..
```

Staging regenerates each current package with its own build script twice, checks both results agree, and computes portable dependency locks using the installed resolver. It retains verified older release assets as inputs and creates a new offline mirror. An existing published version with differing archive bytes requires a new version. The initial preparation of an explicitly unpublished draft can use `--initial-publication`, which permits updating draft bytes in the local checkouts. Reserve this option for initial preparation before a tag is published. The command performs no network writes.

The verifier checks ZIP members against the declared manifest, exact source bytes against the current checkout, license companion summaries and original texts, canonical release URLs, SHA-256 and BLAKE2b-256, full dependency closures, matching lock and manifest identities, and native supplemental bytes. An asset-only tree laid out as `REPO/vVERSION/FILE` can be checked with `--assets DIR`. Once all planned URLs are public, use `--remote` to check the files downloaded from GitHub.

```sh
python3 -B tools/test-registry-https.py --stage .. --mirror ../verified-mirror \
  --sdk /absolute/path/to/clyth-1.0.0 --out ../registry-test-receipts
```

This test needs a loopback interface and the OpenSSL command to issue a disposable test certificate. The installed package manager runs with its own temporary home directory and reads an authenticated HTTPS service. Two local test origins reproduce GitHub-style cross-origin asset redirects without any uploaded content or GitHub credentials. It resolves all root packages, verifies downloaded source and notices, rejects invalid trust and altered bytes, runs a locked application and installs every closure from the mirror after stopping both servers. Its receipt records executable hashes, tested package identities and the local origin boundary.

The earlier GitHub repository's registry validator exposed the asset-tree and remote checks. The maintained version retains both and adds checked-out source, locks and supplemental verification. The staging script now runs directly in this repository.

[The installation integrity review](../INSTALLATION-INTEGRITY.md) traces filesystem, archive, transaction and notice validation to the corresponding packaged source. The HTTPS qualification also constructs a conflicting dependency graph through the actual native publisher and exercises rejection of missing releases, malformed archives and mismatched license companions. Run the validator with `--receipt path.json` to retain a machine-readable inventory of complete per-tag assets and the direct and transitive component notices.
