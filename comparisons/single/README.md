# Comparison with a shared source file

This example compares the [PyReflect PoC](../../README.md) with a deployment where both nodes run identical copies of one Python file.
Each node uses its local PCR 23 value as the expected peer PCR and checks the attester's role in its signed TPM quote.

## Run

From the repository root in the Dev Container, run

```bash
./comparisons/single/run.sh
sha256sum comparisons/single/build/node.py
```

For an installation without PyReflect, use `uv pip install -r comparisons/requirements.txt` in the [setup instructions](../../README.md#setup).

The first run builds `build/node.py`. The launcher rebuilds it when the template or generator changes.
The file digest printed by `sha256sum` is the input to each TPM's PCR extension. Both nodes should report the same PCR 23 value.
Both nodes should print `ATTESTATION VERIFIED` and `AES-GCM authenticated`.

## How it works

[prepare.py](prepare.py) places each complete node body from [template.json](../../template.json) in its own function in `build/node.py`.
`NODE1_main()` and `NODE2_main()` each contain their own imports, configuration, connection handling, ECDH, TPM quote generation, verification and AES-GCM exchange.
The generator preserves duplicate code so that the measured file includes both implementations in full.
The generator changes how the nodes derive the peer reference and how they bind the selected role to the quote.

[run.sh](run.sh) starts two software TPMs before launching either role.
The launcher uses `tpm2_pcrreset` and `tpm2_pcrextend` to reset each TPM's PCR 23 and extend it once with the SHA-256 digest of the shared file.
This measurement covers both role implementations.

The launcher starts the program twice with separate vTPMs.
The positional argument `NODE1` calls `NODE1_main()` (listener) and `NODE2` calls `NODE2_main()` (connector).
Each process reads PCR 23 from its TPM during attestation and compares the peer's reported PCR directly with that local value.
It also checks that the signed `pcrDigest` equals SHA-256 of the local PCR value.
The [limitations of pre-launch measurement](../../README.md#notes) apply here too. If both copies change identically, the PCRs will still match.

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
