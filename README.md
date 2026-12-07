# Clyth public package registry

This repository indexes independently versioned official source packages for Clyth V1.0.0. The compiler and core standard library work offline. An application can use a package through clythp or compile its downloaded source directly. Package versions, dependency requirements, compiler compatibility, notice companions, SHA-256 and BLAKE2b-256 digests are recorded in [the registry index](clyth-repo-store.json). The [qualification manifest](qualified-packages.json) also identifies platform-specific supplemental downloads.

## Install a package

Install the Clyth V1.0.0 SDK with packaging revision 6 or later. After the package releases and this updated index are published, run the following from the project directory:

```sh
registry=https://raw.githubusercontent.com/mali5820k/clythp-public-registry/main/clyth-repo-store.json
clythp --registry "$registry" search
clythp --registry "$registry" lock web@0.1.1 -o clyth.lock
clythp sync clyth.lock --dest .clythp
clythp verify clyth.lock --dest .clythp
```

The HTTP framework lock includes its h2wire dependency. Commit your project's lock to record its exact package sources and notices. The SDK's compiler resolves compatible imports from the verified installation. To configure a registry once, merge the source entry from [the example configuration](clythp.config.example.json) into `~/.clythp.json`. An explicit `--registry` selects one source for a single command. A reviewed commit hash can replace `main` in the index URL. [Install from an offline mirror](OFFLINE.md).

## Source releases

The catalog contains 22 source releases for 21 package IDs. Existing locks for all earlier versions, including `web@0.1.0`, keep their original digests. `web@0.1.1` adds persistent connections to the plaintext HTTP/1.1 listener. [Revision 7 registry transition](tests/qualification/registry-transition-r7.json). [Staged HTTPS and offline SDK checks](tests/qualification/installed-sdk-r6-registry-r7.json).

| Package | Repository | Qualification | Scope |
|---|---|---|---|
| `aesgcm@0.1.0` | [clyth-aesgcm](https://github.com/mali5820k/clyth-aesgcm) | experimental | Native AES-128-GCM; the candidate remains under security review. |
| `cdb@0.1.0` | [clyth-cdb](https://github.com/mali5820k/clyth-cdb) | experimental | Trace debugger engine and source-debugger helpers. |
| `cdb_cli@0.1.0` | [clyth-cdb-cli](https://github.com/mali5820k/clyth-cdb-cli) | experimental | Command-line client of the cdb engine. |
| `cdb_fingerprint@0.1.0` | [clyth-cdb-fingerprint](https://github.com/mali5820k/clyth-cdb-fingerprint) | experimental | Standalone debugger application using cdb and sha256. |
| `cdb_gui@0.2.0` | [clyth-cdb-gui](https://github.com/mali5820k/clyth-cdb-gui) | experimental | GUI debugger client using the separate window presenter. |
| `digest@0.1.0` | [clyth-digest](https://github.com/mali5820k/clyth-digest) | qualified | Unkeyed public-data BLAKE2b-256. |
| `graphics@0.1.0` | [clyth-graphics](https://github.com/mali5820k/clyth-graphics) | experimental | Raylib/raygui source integration and Linux x86-64 musl presenter rebuild kit. |
| `gui@0.2.0` | [clyth-gui](https://github.com/mali5820k/clyth-gui) | experimental | GUI event and command module. The window presenter is a separate native tool. |
| `h2wire@0.1.0` | [clyth-h2o](https://github.com/mali5820k/clyth-h2o) | qualified | SDK HTTP/2 protocol module. |
| `p256@0.1.0` | [clyth-p256](https://github.com/mali5820k/clyth-p256) | experimental | Native secp256r1 ECDH; the candidate remains under security review. |
| `raycore@0.1.0` | [clyth-raycore](https://github.com/mali5820k/clyth-raycore) | qualified | Portable native Clyth logical-pixel geometry, RGBA raster, bitmap text and explicit-state controls derived from raylib 5.5 and raygui 4.0. |
| `serial@0.1.2` | [clyth-serial](https://github.com/mali5820k/clyth-serial) | experimental | Linux serial module and native helper sources. |
| `sha256@0.1.0` | [clyth-sha256](https://github.com/mali5820k/clyth-sha256) | qualified | Public-data SHA-256. |
| `tlsclient@0.3.0` | [clyth-tlsclient](https://github.com/mali5820k/clyth-tlsclient) | experimental | Native TLS 1.3 client with an explicitly selected trust anchor. |
| `tlsio@0.2.1` | [clyth-tlsio](https://github.com/mali5820k/clyth-tlsio) | experimental | TLS client over caller-supplied stream or socket owners. |
| `tlskeys@0.1.0` | [clyth-tlskeys](https://github.com/mali5820k/clyth-tlskeys) | experimental | TLS 1.3 HKDF-SHA256 key derivation. |
| `tlsrecords@0.2.0` | [clyth-tlsrecords](https://github.com/mali5820k/clyth-tlsrecords) | experimental | ChaCha20-Poly1305 TLS 1.3 record protection. |
| `tlsserver@0.1.0` | [clyth-tlsserver](https://github.com/mali5820k/clyth-tlsserver) | experimental | Native TLS 1.3 server with a separate RSA-PSS signing helper. |
| `web@0.1.0` | [clyth-http](https://github.com/mali5820k/clyth-http) | experimental | Linux HTTP/1.1 and HTTP/2 application framework. |
| `web@0.1.1` | [clyth-http](https://github.com/mali5820k/clyth-http) | experimental | Persistent HTTP/1.1 and prior-knowledge HTTP/2 on Linux. |
| `x25519@0.1.0` | [clyth-x25519](https://github.com/mali5820k/clyth-x25519) | experimental | X25519 key agreement. |
| `x509@0.2.0` | [clyth-x509](https://github.com/mali5820k/clyth-x509) | experimental | Restricted RSA/SHA-256 certificate verification profile. |

The qualified label refers to the scope shown for that release. Review each experimental package's limitations, particularly the application-facing cryptographic and TLS profiles. The SDK retains its established TLS transport. Independently maintained native supplements and their exact checksums are listed alongside the source packages in the index.

## Native companion downloads

These Linux x86-64 musl archives are registered under `supplementalArtifacts`. Download the named release asset and verify its SHA-256 against the index. The `clythp search`, `lock` and `install` commands operate on source packages.

| Repository | Version | Release asset |
|---|---|---|
| `clyth-native-service-tools` | 0.1.0 | [clyth-native-service-tools-0.1.0-x86_64-linux-musl.tar.gz](https://github.com/mali5820k/clyth-native-service-tools/releases/download/v0.1.0/clyth-native-service-tools-0.1.0-x86_64-linux-musl.tar.gz) |
| `clyth-native-tls-preview` | 0.3.0 | [clyth-native-tls-experimental-0.3.0-x86_64-linux-musl.tar.gz](https://github.com/mali5820k/clyth-native-tls-preview/releases/download/v0.3.0/clyth-native-tls-experimental-0.3.0-x86_64-linux-musl.tar.gz) |
| `clyth-native-tls-preview` | 0.4.0 | [clyth-native-tls-experimental-0.4.0-x86_64-linux-musl.tar.gz](https://github.com/mali5820k/clyth-native-tls-preview/releases/download/v0.4.0/clyth-native-tls-experimental-0.4.0-x86_64-linux-musl.tar.gz) |
| `clyth-graphics` | 0.1.0 | [clyth-cdb-renderer-1.0.0-4-x86_64-linux-musl.tar.gz](https://github.com/mali5820k/clyth-graphics/releases/download/v0.1.0/clyth-cdb-renderer-1.0.0-4-x86_64-linux-musl.tar.gz) |

## Register and maintain releases

The [maintainer guide](REGISTRY.md) documents the reviewed pull request workflow, package asset verification, local staging and reproducibility. The [release tools](tools/README.md) work with independently checked-out package repositories. The names retained from the preliminary registry keep their original versions for initial publication. Preliminary checksums are superseded by the generated records for the final source and notices. The Git history preserves earlier proposals. Published bytes at a released tag are immutable.

Each independently maintained package preserves the copyright notices and license terms applicable to its actual upstream components. Compiled applications retain applicable transitive notices through the SDK.

## Licensing & Implementation Provenance

| File | Description |
|---|---|
| [LICENSE](LICENSE) | MIT license covering original Clyth contributions, adaptations, and modifications. |
| [UPSTREAM_PROVENANCE.md](UPSTREAM_PROVENANCE.md) | Technical provenance, pinned upstream commits, original authors, applicable licenses, adapted components, and Clyth-specific modifications. |
| [ExternalLicenses.json](ExternalLicenses.json) | Canonical machine-readable external licensing records, including applicable license texts and copyright notices. |
| [ExternalLicenses.md](ExternalLicenses.md) | Generated human-readable representation of the external licensing records. |
