# Mutual Attestation PoC Implementation

This project provides a Proof of Concept (PoC) implementation of mutual attestation, where multiple nodes attest and verify to each other.
Each node verifies attestation evidence, including measurements from its peers, *without relying on any external reference value provider*.
To achieve this, the PoC uses the [PyReflect](https://github.com/acompany-develop/PyReflect) transpiler for mutual-referencing programming.

## Overview

Consider two nodes $A$ and $B$ attesting to each other.
The attestation evidence of each node includes its *measurement*, and the other node evaluate this by comparing its reference (expected) value.
In one-way attestation, the reference values can be provided in either of the following two ways:

1. Introduce a trusted third party, a *Reference Value Provider*, that distributes reference values to the verifier.
2. Hard-code the attester's reference measurements into the verifier's code in advance.

However, in the case of mutual attestation, the second method does not work, because embedding each other's reference values ​​leads to an infinite regress.
If one hard-codes each other's measurement values ​​into $A$ and $B$, their respective source codes change, and consequently, the measurement values ​​themselves also change.
Therefore, the hard-coded values ​​no longer match those measurement values.
Let's try replacing the embedded reference values ​​with the changed measurements. Then the measurements will change again.
This continues *ad infinitum*.

This PoC avoids the infinite regress by embedding the function that generates the reference source code at runtime, rather than embedding the value itself.
This enables each node to reconstruct the precise source of the peer node and derive the measurement value from it.
The reference value is derived internally rather than being obtained from an external source (such as a file, standard input, or the registry).

**Kleene's second recursion theorem** demonstrates that such source reconstruction is theoretically possible.
[PyReflect](https://github.com/acompany-develop/PyReflect), used in this PoC, is a Python transpiler that generates mutually referencing programs based on this theorem.

The PoC demonstrates post-handshake mutual attestation backed by TPM.
Two nodes performs TPM-backed mutual attestation after ECDH key exchange.

## Setup

### Dev Container

This repository includes a [Dev Container](https://containers.dev/), where all dependencies are pre-installed.
By opening the cloned repository using the IDE's Dev Containers extension, you can execute the PoC within a sandbox isolated from the host environment.

Alternatively, you can manually build the `.devcontainer/Dockerfile` and run the PoC inside the container.

```bash
# Build the image
docker build -t mutual-ra-poc -f .devcontainer/Dockerfile .

# Start a container
docker run --rm -it -v "$PWD:/workspace" -w /workspace mutual-ra-poc bash

# Install every required Python package
uv venv
uv pip install -r requirements.txt
```

### Requirements (installed in the Dev Container)

- Python >= 3.12
- [uv](https://github.com/astral-sh/uv) >= 0.11.3
- [PyReflect](https://github.com/acompany-develop/PyReflect) == 0.1.0
- [cryptography](https://github.com/pyca/cryptography) == 50.0.0
- [tpm2-pytss](https://github.com/tpm2-software/tpm2-pytss) == 2.3.1.dev69+g9d386fca1
- [swtpm](https://github.com/stefanberger/swtpm) >= 0.10.1
- [tpm2-tools](https://github.com/tpm2-software/tpm2-tools) for pre-launch measurement

## Mutual Attestation

### Usage

```bash
# Generate fresh nodes, including when upgrading from an earlier template
pyreflect template.json .

# Measure both programs, launch the nodes and run mutual attestation
./run.sh

# Compare each peer reference with the other node's file digest
sha256sum *.py

# Compare each TPM's PCR 23 with the value its peer logged as received
tpm2_pcrread -T swtpm:path=/tmp/tpm/n0.sock sha256:23  # NODE1
tpm2_pcrread -T swtpm:path=/tmp/tpm/n1.sock sha256:23  # NODE2
```

### Example

```console
$ ./run.sh
== bring up one swtpm per node ==
n0 (re)started -> swtpm:path=/tmp/tpm/n0.sock
n1 (re)started -> swtpm:path=/tmp/tpm/n1.sock
PCR23 extended on swtpm:path=/tmp/tpm/n0.sock with SHA-256 of node___NODE1.py: 03bd9d66e424b93c2db8d0ca246f72174284949edf1ff9b3b8abeb72c14b6ec0
PCR23 extended on swtpm:path=/tmp/tpm/n1.sock with SHA-256 of node___NODE2.py: 63fbfaefb6349987dec3b293c004d8cbad03c30495212eddaaa2414e151af235
== run node 1 (listener, vTPM n0) in background ==
[__NODE1] listening on 127.0.0.1:30303
== run node 2 (connector, vTPM n1) ==
[__NODE2] peer ref (self-computed): 03bd9d66e424b93c2db8d0ca246f72174284949edf1ff9b3b8abeb72c14b6ec0
[__NODE2] peer AK hash (received) : <run-specific SHA-256>
[__NODE2] PCR23 expected          : 636024f24445db98feae9e5d8bb870907f7ca6e620e8dc12e765051981802a59
[__NODE2] PCR23 received          : 636024f24445db98feae9e5d8bb870907f7ca6e620e8dc12e765051981802a59
[__NODE1] peer ref (self-computed): 63fbfaefb6349987dec3b293c004d8cbad03c30495212eddaaa2414e151af235
[__NODE1] peer AK hash (received) : <run-specific SHA-256>
[__NODE1] PCR23 expected          : a14e87fb02aefeebeab4183da9c3ca8f137c5e6d85d2774194c1b41965489496
[__NODE1] PCR23 received          : a14e87fb02aefeebeab4183da9c3ca8f137c5e6d85d2774194c1b41965489496
[__NODE2] peer __NODE1 : ATTESTATION VERIFIED
[__NODE2] VK and SK established
[__NODE1] peer __NODE2 : ATTESTATION VERIFIED
[__NODE1] VK and SK established
[__NODE2] peer says: 'hello from __NODE1' (AES-GCM authenticated)
[__NODE1] peer says: 'hello from __NODE2' (AES-GCM authenticated)
== done ==
```

```console
$ sha256sum *.py
03bd9d66e424b93c2db8d0ca246f72174284949edf1ff9b3b8abeb72c14b6ec0  node___NODE1.py
63fbfaefb6349987dec3b293c004d8cbad03c30495212eddaaa2414e151af235  node___NODE2.py
```

### Protocol

`run.sh` calls [the TPM setup script](scripts/prepare_tpms.sh) to start a separate software TPM for each node and measure both programs before launching either one.
For each TPM, the script resets Platform Configuration Register (PCR) 23 with [`tpm2_pcrreset`](https://tpm2-tools.readthedocs.io/en/latest/man/tpm2_pcrreset.1/) and extends its SHA-256 bank once with [`tpm2_pcrextend`](https://tpm2-tools.readthedocs.io/en/latest/man/tpm2_pcrextend.1/).
The input to the extension is the SHA-256 digest of the exact Python file that the script will launch.
The nodes read PCR 23 during attestation without opening their own source files or modifying the PCR.
They reject the all-zero reset value so that an unmeasured node cannot proceed to the quote.

Both nodes act as verifiers and attesters. The following steps describe how $A$ verifies $B$.

1. $A$ reconstructs $B$'s exact source code with PyReflect and hashes it to obtain the reference digest $d_B$.
2. $A$ generates an ephemeral P-256 ECDH key and a 32-byte challenge nonce, and exchanges the public key and nonce with $B$.
3. $A$ uses $B$'s public key to compute the ECDH shared secret $Z$ and derives two keys from it.
   - $\mathit{VK}:=\mathtt{HMAC\_SHA256}\left(\mathit{key}=Z, \mathit{data}=\mathtt{"VK"}\right)$ (the *Verification Key*)
   - $\mathit{SK}:=\mathtt{HMAC\_SHA256}\left(\mathit{key}=Z, \mathit{data}=\mathtt{"SK"}\right)$ (the *Session Key*)
4. $B$ creates an ECDSA Attestation Key (AK) in its TPM and reads PCR 23.
5. $B$ asks the TPM to sign a quote with the AK.
   The quote binds the SHA-256 digest of PCR 23 (`pcrDigest`) to the session data $\mathtt{SHA256}\left(\mathit{nonce}_{A} \parallel \mathit{pub}_{B} \parallel \mathit{pub}_{A} \parallel \mathit{VK} \right)$ (`extraData`).
6. $B$ returns the AK public key, PCR 23 value, quote and signature.
7. $A$ verifies the quote signature with the AK public key, checks the quote metadata and compares `extraData` with the expected session digest.
   The test script resets PCR 23 to zero and extends it once with the file digest. Using the reference digest $d_B$, $A$ therefore expects $\mathit{PCR}_{B} = \mathtt{SHA256}(0^{256} \parallel d_B)$, where $0^{256}$ is 32 zero bytes.
   It checks that the received PCR equals $\mathit{PCR}_{B}$ and that the signed `pcrDigest` equals $\mathtt{SHA256}(\mathit{PCR}_{B})$.
8. After successful verification, $A$ and $B$ exchange messages encrypted and authenticated with AES-256-GCM under $\mathit{SK}$.

### Sequence diagram

```mermaid
sequenceDiagram
  autonumber
  participant L as run.sh
  participant ATPM as A's TPM
  participant A as __NODE2 (Connector)
  participant B as __NODE1 (Listener)
  participant BTPM as B's TPM

  Note over L, BTPM: Pre-launch measurement with tpm2-tools
  L ->> BTPM: Reset PCR 23 and extend with SHA256(B's file)
  L ->> ATPM: Reset PCR 23 and extend with SHA256(A's file)
  L ->> B: Launch listener
  L ->> A: Launch connector

  Note over A, B: Reference value derivation
  par
    A ->> A: Reproduce B's code
    A ->> A: Hash B's code
  and
    B ->> B: Reproduce A's code
    B ->> B: Hash A's code
  end

  Note over A, B: ECDH key exchange
  par
    A ->> A: Generate ECDH key pair
    A ->> A: Generate nonce
  and
    B ->> B: Generate ECDH key pair
    B ->> B: Generate nonce
  end
  A ->> B: A's pubkey and nonce
  B -->> A: B's pubkey and nonce
  par
    A ->> A: Compute shared secret Z
    A ->> A: Derive VK, SK from Z
  and
    B ->> B: Compute the shared secret Z
    B ->> B: Derive VK, SK from Z
  end

  Note over ATPM, BTPM: Mutual Attestation
  par
    A ->> ATPM: Create AK
    ATPM ->> ATPM: Generate AK key pair
    ATPM -->> A: AK pub
    A ->> ATPM: Read PCR 23
    ATPM -->> A: PCR 23
    A ->> A: qualifyingData := SHA256(n_B||pub_A||pub_B||VK)
    A ->> ATPM: Get quote with qualifyingData
    ATPM ->> ATPM: Issue quote signed by AK
    ATPM -->> A: quote, signature
  and
    Note over B, BTPM: Generate B's evidence
  end
  A ->> B: A's AK pub, PCR 23,<br>quote, signature
  B -->> A: B's AK pub, PCR 23,<br>quote, signature

  Note over A, B: Mutual Verification
  par
    A ->> A: Validate B's quote signature by AK
    A ->> A: Validate B's quote metadata
    A ->> A: Compare B's extraData<br>with SHA256(n_A||pub_B||pub_A||VK)
    A ->> A: Compare B's PCR 23<br>with B's reference PCR 23<br>derived from B's reference value
    A ->> A: Compare signed pcrDigest<br>with SHA256(B's reference PCR 23)
  and
    Note over B: Verify A's evidence
  end

  Note over A, B: Mutually authenticated<br>AES-GCM channel established
```

### Notes

This PoC uses a software TPM emulator ([swtpm](https://github.com/stefanberger/swtpm)) running in userland instead of an actual TPM. Therefore, there is no hardware Root of Trust (RoT).
Consequently, validation of the AK public key (such as verifying its association with the EK public key or validating the EK certificate) has not been implemented.

**PCR 23 is for testing only.** A user-space process with TPM access can [reset PCR 23](https://tpm2-tools.readthedocs.io/en/latest/man/tpm2_pcrreset.1/) and extend it with the expected file digest even if a different program is running.
A valid quote over PCR 23 therefore cannot establish which program actually ran.
This PoC trusts the test script to launch the file it measured. The file can change between measurement and execution, and the measurement excludes the interpreter and imported libraries.

For production on Linux, use [Linux Integrity Measurement Architecture (IMA)](https://ima-doc.readthedocs.io/en/latest/ima-concepts.html) with **PCR 10**, which user space cannot reset.
The kernel and its IMA policy are part of the trusted computing base (TCB). Configure the policy so the kernel measures the node scripts, the Python interpreter and the libraries they load, and extends PCR 10 with the corresponding measurements.
The verifier should [replay the IMA measurement log](https://ima-doc.readthedocs.io/en/latest/event-log-format.html) to check it against the signed quote, then compare the node script's recorded digest with the reference digest derived from the reconstructed source.

For comparison, see the examples using [signed reference values](comparisons/signed/) and [a shared source file](comparisons/single/).

## Historical Note

Kleene's second recursion theorem was proved in Kleene (1938), and the idea behind its proof can be traced back to Gödel (1931). It is well known that recursion theorem can be applied to programming techniques: von Neumann's self-reproducing automata, Quine (self-reproducing program named by Hofstadter), and Curry's Y-combinator in lambda calculus.

## Reference

- IETF, RFC 9334: Remote ATtestation procedureS (RATS) Architecture.
  <https://datatracker.ietf.org/doc/rfc9334/>
- S. C. Kleene (1938), On Notation for Ordinal Numbers, *The Journal of Symbolic Logic*, Vol. 3, No. 4, pp. 150–155.
  DOI: [10.2307/2267778](https://doi.org/10.2307/2267778)
- Kurt Gödel (1931), Über formal unentscheidbare Sätze der Principia Mathematica und verwandter Systeme I, *Monatsh. f. Mathematik und Physik*, Vol. 38, pp. 173–198.
  DOI: [10.1007/BF01700692](https://doi.org/10.1007/BF01700692)
- John von Neumann, edited and completed by Arthur W. Burks (1966). *Theory of Self-Reproducing Automata*, University of Illinois Press, Urbana and London.
- Douglas R. Hofstadter (1979). *Gödel, Escher, Bach: An Eternal Golden Braid*, Harvester Press.
- Haskell H. Curry, Robert Feys, William Craig (1958), *Combinatory Logic, Volume I*, North-Holland Publishing Company, Amsterdam.
