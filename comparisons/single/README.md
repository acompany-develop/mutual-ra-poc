# Comparison with a shared source file

This example compares the [PyReflect PoC](../../README.md) with a deployment where both nodes run identical copies of one Python file.
Each node uses its own SHA-256 file digest as the peer reference and checks the attester's role in its signed TPM quote.

## Run

From the repository root in the Dev Container, run

```bash
./comparisons/single/run.sh
sha256sum comparisons/single/build/node.py
```

For an installation without PyReflect, use `uv pip install -r comparisons/requirements.txt` in the [setup instructions](../../README.md#setup).

The first run builds `build/node.py`. The launcher rebuilds it when the template or generator changes.
Both logged `peer ref` values should match the hash of that file.
Both nodes should print `ATTESTATION VERIFIED` and `AES-GCM authenticated`.

## How it works

[prepare.py](prepare.py) places each complete node body from [template.json](../../template.json) in its own function in `build/node.py`.
`NODE1_main()` and `NODE2_main()` each contain their own imports, configuration, connection handling, ECDH, TPM quote generation, verification and AES-GCM exchange.
The generator preserves duplicate code so that the measured file includes both implementations in full.
The generator changes how the nodes derive the peer reference and how they bind the selected role to the quote.

[run.sh](run.sh) starts the program twice with separate vTPMs.
The positional argument `NODE1` calls `NODE1_main()` (listener) and `NODE2` calls `NODE2_main()` (connector).
Each process measures its own file once and uses that digest for both its local PCR extension and its expected peer PCR.
The measurement covers the code for both roles, so both processes have the same expected PCR value.

## Role verification

The attester includes its local node ID (`ME`) in the SHA-256 input for `qualifyingData`.
The listener uses the ASCII bytes of `__NODE1` and the connector uses `__NODE2`.

```text
qualifyingData = SHA256(verifier_nonce || attester_pub || verifier_pub || VK || attester_id)
```

The verifier computes the same digest with its locally configured `PEER` as `attester_id`.
It checks this value against the signed `extraData` field. A role mismatch fails verification even when the file digests match.

The [TPM quote interface](https://tpm2-tss.readthedocs.io/en/latest/group___esys___quote.html) accepts `qualifyingData` from the calling program.
This check relies on the measured program supplying the ID of the selected role. The TPM cannot independently observe the command-line argument.

## Rebuild and test

Run `uv run python -m comparisons.single.prepare` to rebuild the shared file.
Run `uv run python -m unittest -v comparisons.single.test_single` to test this example without a TPM.
