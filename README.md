# Clyth public package registry

The official source-package index for Clyth. Packages are maintained independently and distributed as versioned GitHub release assets. The index is consumed by `clythp` using schema version 1.

**Publication staging:** The initial index contains 19 releases whose source and notice SHA-256 digests match the supplied prior-release pins. Their URLs are planned public download locations, not confirmed live assets. Publish the exact matching assets before making this index available to users. Two additional packages are pending; see [pending-packages.json](pending-packages.json). Native TLS and security-sensitive packages retain their experimental status.

## Configure clythp

Merge the source entry in [clythp.config.example.json](clythp.config.example.json) into `~/.clythp.json`. Alternatively, use the explicit index URL:

```sh
registry=https://raw.githubusercontent.com/mali5820k/clythp-public-registry/main/clyth-repo-store.json
clythp --registry "$registry" search
clythp --registry "$registry" lock digest@0.1.0 -o digest.lock
clythp sync digest.lock --dest .clythp
clythp --offline sync digest.lock --dest .clythp
```

## Package index

| Package | Version | Repository | Status |
|---|---|---|---|
| `aesgcm` | 0.1.0 | [clyth-aesgcm](https://github.com/mali5820k/clyth-aesgcm) | experimental |
| `cdb` | 0.1.0 | [clyth-cdb](https://github.com/mali5820k/clyth-cdb) | experimental |
| `cdb_cli` | 0.1.0 | [clyth-cdb-cli](https://github.com/mali5820k/clyth-cdb-cli) | experimental |
| `cdb_fingerprint` | 0.1.0 | [clyth-cdb-fingerprint](https://github.com/mali5820k/clyth-cdb-fingerprint) | experimental |
| `cdb_gui` | 0.2.0 | [clyth-cdb-gui](https://github.com/mali5820k/clyth-cdb-gui) | experimental |
| `digest` | 0.1.0 | [clyth-digest](https://github.com/mali5820k/clyth-digest) | qualified |
| `gui` | 0.2.0 | [clyth-gui](https://github.com/mali5820k/clyth-gui) | experimental |
| `h2wire` | 0.1.0 | [clyth-h2o](https://github.com/mali5820k/clyth-h2o) | qualified |
| `p256` | 0.1.0 | [clyth-p256](https://github.com/mali5820k/clyth-p256) | experimental |
| `serial` | 0.1.2 | [clyth-serial](https://github.com/mali5820k/clyth-serial) | experimental |
| `sha256` | 0.1.0 | [clyth-sha256](https://github.com/mali5820k/clyth-sha256) | qualified |
| `tlsclient` | 0.3.0 | [clyth-tlsclient](https://github.com/mali5820k/clyth-tlsclient) | experimental |
| `tlsio` | 0.2.1 | [clyth-tlsio](https://github.com/mali5820k/clyth-tlsio) | experimental |
| `tlskeys` | 0.1.0 | [clyth-tlskeys](https://github.com/mali5820k/clyth-tlskeys) | experimental |
| `tlsrecords` | 0.2.0 | [clyth-tlsrecords](https://github.com/mali5820k/clyth-tlsrecords) | experimental |
| `tlsserver` | 0.1.0 | [clyth-tlsserver](https://github.com/mali5820k/clyth-tlsserver) | experimental |
| `web` | 0.1.0 | [clyth-http](https://github.com/mali5820k/clyth-http) | experimental |
| `x25519` | 0.1.0 | [clyth-x25519](https://github.com/mali5820k/clyth-x25519) | experimental |
| `x509` | 0.2.0 | [clyth-x509](https://github.com/mali5820k/clyth-x509) | experimental |

## Publishing packages

Publish each source ZIP and `.licenses.json` companion as assets of its exact `vVERSION` GitHub release. Do not use the automatically generated GitHub source ZIP in place of the named clythp archive. Verify public download bytes before merging an index entry. Never replace existing release bytes; publish a new version instead.

Run `python3 tools/verify-registry.py --remote` to verify all public download links against their SHA-256 and BLAKE2b-256 hashes. Run `python3 tools/verify-registry.py --assets ../release-assets` to validate a local asset tree. For a missing-package check, run `clythp --registry "$registry" lock does-not-exist@1.0.0 -o missing.lock` in a clean directory; expect failure and no usable lock. The installed SDK is needed to exercise clythp itself.

## Licensing & implementation provenance

| File | Description |
|---|---|
| [LICENSE](LICENSE) | MIT license for original Clyth registry contributions. |
| [UPSTREAM_PROVENANCE.md](UPSTREAM_PROVENANCE.md) | Registry format and release metadata lineage. |
| [ExternalLicenses.json](ExternalLicenses.json) | Machine-readable external licensing records for this repository. |
| [ExternalLicenses.md](ExternalLicenses.md) | Human-readable external licensing summary. |

Individual packages retain all applicable upstream licensing terms and copyright notices. Registry inclusion is not a security certification. Checksums verify bytes against trusted metadata; they do not establish that arbitrary code is safe.
