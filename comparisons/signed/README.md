# Comparison with signed reference values

This example compares the [PyReflect PoC](../../README.md) with a deployment where NODE3 distributes signed SHA-256 digests.
The two attestation nodes each run a different program and trust the same signing key.

## Run

From the repository root in the Dev Container, run

```bash
./comparisons/signed/run.sh
sha256sum comparisons/signed/build/node{1,2}.py
```

For an installation without PyReflect, use `uv pip install -r comparisons/requirements.txt` in the [setup instructions](../../README.md#setup).

The first run prepares the two programs and their signed digests in `build/`.
Compare each node's `peer ref` with the hash of the other file.
Both nodes should print `ATTESTATION VERIFIED` and `AES-GCM authenticated`.

## How it works

1. [prepare.py](prepare.py) generates one Ed25519 key pair and embeds the public key in both programs before hashing their final bytes.
2. It signs each node ID, a zero byte and the 32-byte digest together. It writes the records to `build/references.json` and keeps the private key in memory only during preparation.
3. [NODE3](node3.py) sends these records to both nodes over TCP and exits. The default address is `127.0.0.1:30304`, configured by `NODE3_HOST` and `NODE3_PORT`.
4. Each node verifies the signature using its embedded public key and the expected peer ID before exchanging ECDH messages. It uses the verified digest directly to calculate the expected PCR value.

The programs include the ECDH, TPM quote, verification and AES-GCM code from [template.json](../../template.json).
Changing a file after signing leaves the reference unchanged, so its peer detects a PCR mismatch.

Run `uv run python -m comparisons.signed.prepare` to replace both programs, rotate the signing key and sign the new digests.
Run `uv run python -m unittest -v comparisons.signed.test_signed` to test the signed references without a TPM.
