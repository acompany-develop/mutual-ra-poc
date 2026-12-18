# Comparison with signed reference values

This example compares the [PyReflect PoC](../../README.md) with a deployment where NODE3 distributes signed SHA-256 digests.
The two attestation nodes each run a different program and trust the same signing key.

## Run

The first run prepares the two programs and their signed digests in `build/`. Subsequent runs reuse that deployment.
If you have programs from before the switch to pre-launch measurement, first run `uv run python -m comparisons.signed.prepare` from the repository root.
This replaces both programs, rotates the signing key and signs the new digests.

From the repository root in the Dev Container, run

```bash
./comparisons/signed/run.sh
sha256sum comparisons/signed/build/node{1,2}.py
```

For an installation without PyReflect, use `uv pip install -r comparisons/requirements.txt` in the [setup instructions](../../README.md#setup).

Compare each node's `peer ref` with the hash of the other file.
Both nodes should print `ATTESTATION VERIFIED` and `AES-GCM authenticated`.

## How it works

1. [prepare.py](prepare.py) generates one Ed25519 key pair and embeds the public key in both programs before hashing their final bytes.
2. It signs each node ID, a zero byte and the 32-byte digest together. It writes the records to `build/references.json` and keeps the private key in memory only during preparation.
3. Before launching either attestation node, the test script starts one software TPM per node. It uses `tpm2_pcrreset` and `tpm2_pcrextend` to reset each TPM's PCR 23 and extend it with the SHA-256 digest of that node's deployed file.
4. [NODE3](node3.py) sends the signed records to both nodes over TCP and exits. The default address is `127.0.0.1:30304`, configured by `NODE3_HOST` and `NODE3_PORT`.
5. Each node verifies the signature using its embedded public key and the expected peer ID before exchanging ECDH messages. It uses the verified digest to calculate the expected peer PCR.
6. Each node reads its own PCR 23 and obtains a TPM quote. Its peer verifies both the reported PCR value and the signed PCR digest as in the [PyReflect protocol](../../README.md#protocol).

The programs include the ECDH, TPM quote, verification and AES-GCM code from [template.json](../../template.json).
If a file changes after signing but before the launcher measures it, its peer detects a PCR mismatch.
The [limitations of pre-launch measurement](../../README.md#notes) apply here too.

Run `uv run python -m unittest -v comparisons.signed.test_signed` to test the signed references without a TPM.
