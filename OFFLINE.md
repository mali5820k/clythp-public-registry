# Install official Clyth packages offline

This directory contains the V1.0.0-compatible source packages, license companions, content-addressed objects, portable dependency locks and optional native downloads. The Clyth SDK is installed separately. The versioned index and qualification manifest identify the scope and status of every release. Native TLS remains experimental. The package manager shipped with the SDK uses the qualified OpenSSL transport.

From the extracted mirror directory, verify its inventory and install the HTTP framework into a new project. Both the framework and its H2O dependency are ordinary native Clyth source.

```sh
sha256sum --strict --check SHA256SUMS
mirror="$PWD"
mkdir ../clyth-offline-app
cd ../clyth-offline-app
clythp --registry "$mirror" lock web@0.1.1 -o clyth.lock
clythp --offline --registry "$mirror" sync clyth.lock --dest .clythp
clythp verify clyth.lock --dest .clythp
clythc build-module .clythp/current/h2wire@0.1.0 --no-packages --name h2wire -o h2wire.cmod
clythc build-module .clythp/current/web@0.1.1 --no-packages --name web --module h2wire=h2wire.cmod -o web.cmod
```

The named package ZIP archives are under `releases/NAME/VERSION/`. For direct source use, extract a ZIP and copy its adjacent license companion into the source directory as `sources.txt.licenses.json` before compiling the module. Use the corresponding lock to compile dependencies in order and pass each compiled module with `--module NAME=FILE.cmod`. Keep generated module and application notices with redistributed binaries.

The archives under `supplements/` contain separately qualified tools or experiments for their declared platform. Consult each archive's manifest before use.
