# Register and publish a package

The registry accepts reviewed metadata for independent source releases. This repository's default branch is the discovery index for ordinary users. Keep a tagged package's source ZIP and original notice companion immutable. The source ZIP generated automatically by GitHub differs from the byte-preserving package format produced by clythp.

## Build a release

From the independent package checkout, using the installed Clyth V1.0.0 SDK on PATH:

```sh
python3 -B build-release.py --cli "$(command -v clythp)" --out build/release-a
python3 -B build-release.py --cli "$(command -v clythp)" --out build/release-b
diff -qr build/release-a build/release-b
(cd build/release-a && sha256sum --strict --check SHA256SUMS)
```

Review the tag, repository, package declaration, license text, dependencies and compiler requirement. Confirm the source manifest lists the intended files in compile order. The package's resources should include the published guide, tests and attribution. Run its examples with the qualified SDK. Keep build outputs outside the source manifest. Attach the named ZIP and notice companion to the exact tag after both independent builds agree. Use the exact source commit that produced the assets. The distribution maintainer performs and authorizes the external repository and release operations.

## Review a registration

1. Propose the new package's `release.json` as `release-metadata/NAME/VERSION.json`. The release record identifies the public repo and tag, dependencies and four integrity digests for its source ZIP and license companion. The maintainer records a verified qualification scope and status in the same row.
2. Check independently reviewed releases and supplements beside the registry checkout. Run the generator and validator described in [the tools guide](tools/README.md). The generator uses the installed clythp to publish and resolve. Its outputs include the complete portable locks, updated rows, index and qualification manifest.
3. Review the proposed delta. Check that previously published release bytes, unrelated entries, public repository URLs and primary license records were preserved. The package's own `release.lock` should agree with the copy under `locks/`. Review any optional examples or platform-native dependencies separately.
4. After the package assets are published, run `python3 -B tools/verify-registry.py --remote`. Check the exact downloadable bytes over HTTPS and test the index with the SDK. Then merge through a reviewed registry pull request.

The public preliminary registry at commit `cfd6b5c` listed 19 candidate rows and two pending packages, graphics and raycore. The local initial publication now has source ZIPs, original notice companions and resolved locks for all 21. The original document history remains in Git. All four native supplements have separate platform, licensing and security qualifications. Publishing this updated index depends on the matching assets being available at their named public release URLs.

The [installation integrity review](INSTALLATION-INTEGRITY.md) describes native resolver, license, archive, extraction and recovery checks.
