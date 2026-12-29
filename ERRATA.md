# CLH-MAX — Errata and changelog

## Version 2.2.0 (December 2026) — DOI 10.5281/zenodo.25770128

Additions to version 2.1.1. **No result, table, parameter or claim of earlier versions is changed or retracted.**

1. **New file `ClhMaxFO.lean`.** Lean 4 (core library only, no `sorry`; `#print axioms` on the main theorem reports only `propext`). Formalises the deterministic part of the `FO^⊥̸` transform: correctness of decapsulation, its two branches, and that decapsulation can be simulated from the list of queried messages. The probabilistic part and the reduction to MLWE are **not** formalised. `lakefile.lean` now lists the module.
2. **Section 9, benchmark.** Version 2.1.1 stated that no implementation was benchmarked. Added `Scripts/bench_ntt512.c`, `Scripts/clh_max_ref_ntt.py` and `Results/ntt_bench_output.txt`. Result (untuned C, best of nine runs on a shared machine): the NTT-512 product is slower than a direct product that exploits the small operand unless the transform of `A` is cached; with `A` cached the gain is within the noise for `k = 2` and about 1.2 to 1.5 times for `k = 3, 4`. In the `numpy` reference the NTT variant computes the ring product more slowly than the direct convolution. No claim is made against optimised ML-KEM implementations. The bound and the 64-bit accumulation argument for `P = 469762049` were added.
3. **Section 5.** New paragraph on recent quantum algorithms for lattices (Anthropic, November 2026). The module-lattice results are stated for power-of-two cyclotomic rings and do not cover `Z[X]/Φ_257`; no claim is made about extensions.
4. **Section 4, sizes.** The tables assume 12-bit packing; the reference implementation hashes a 16-bit-per-coefficient encoding of `c` in `K = H(m‖c)`. A canonical encoding of `c` is needed for a full specification.
5. **Sections 1, 10, 11, 12.** Contributions, comparison table, artifact list and open problems (iii) to (v) updated accordingly; open problem (iv) now also asks whether the techniques of the recent quantum algorithms extend to prime-conductor rings.
6. **Paths.** File paths in the text, `README.md` and the scripts table now use the folder names of the repository (`Scripts/`, `Results/`, `paper/CLH_MAX.pdf`).

## Version 2.1.1 (2026-11-25) — DOI 10.5281/zenodo.24545562

Corrections to version 2.1.0. **No result, table, parameter or claim changes.**

1. **Section 9, "No NTT modulo q".** The factorisations of q−1 were stale values from the previous parameter family: 2530 = 2·5·11·23 is 2531−1, and 3556 = 2²·7·127 is 3557−1. Corrected to 2662 = 2·11³ (q = 2663), 3328 = 2⁸·13 (q = 3329) and 3642 = 2·3·607 (q = 3643). The conclusion is unchanged: 512 ∤ q−1 for all three moduli, so there is no NTT modulo q.
2. **Section 12, open problem (ii).** A broken sentence ("untested.g. with other …") was fixed.
3. **Section 11.** Added the DOI of version 2.1.1 and a sentence stating what changed.

Other numerical statements in Sections 3 and 9 (multiplicative orders modulo 257, the count of 1142 moduli below 20000, 3329 mod 512 and ord_512(3329), primality of P = 469762049, the bound 932,352) were re-verified by direct computation.

## v1 → v2.0.0

Version 1 of the manuscript and of `ClhMaxSecurity.lean` (Zenodo 10.5281/zenodo.22943292)
contained errors. They are listed here for transparency. **Version 2 supersedes version 1.**

## Mathematical / security claims withdrawn
1. *"Module-CLH MAX exceeds ML-KEM by 14–15 bits."* Withdrawn. With one lattice-estimator call
   and cost model for all instances, CLH-MAX-768/1024 give outputs identical to ML-KEM-768/1024
   (same `(n, q, noise)`); CLH-MAX-512 with η=2 is ~7 bits *below* ML-KEM-512 (η=3).
2. *"X^256+1 splits into 256 linear factors mod 3329."* Wrong: it splits into 128 quadratic
   factors (ord_512(3329) = 2).
3. *"No subfield structure."* Wrong: F_{q^256} has subfields F_{q^(2^j)}; only the absence of a
   ring decomposition is true. The cited attacks concern overstretched NTRU.
4. *Worst-case reduction with γ ≈ 602,613.* Withdrawn: the LPR13 reduction does not cover
   centered-binomial noise with q = 3329 at these parameters.
5. *Decryption failure probabilities (2^-2012, 2^-1340, 2^-1005).* Wrong. A product coefficient
   in Z_q[X]/Φ_257 sums 510–511 terms (not 256). Corrected values: 2^-231 / 2^-156 / 2^-117
   (η=2, no compression). The k=4 set does **not** reach 2^-128.
6. *"NTT-512 with q = 3329" and "2.25× overhead".* Withdrawn: 512 ∤ 3328.

## Lean formalisation
* Removed the axiom `drlwe_hardness` (it asserted zero advantage for *all* distinguishers, which
  is false and made `Adv_INDCPA = 0` derivable).
* Fixed simulator `B2` (it used `a*b + e2 + m` instead of a 2-sample LWE structure).
* `mul_uniform_eq` was stated for an arbitrary distribution `U`; the new development only
  assumes translation invariance of `U` and proves it for the uniform distribution.
* Several lemmas used in the main proof were missing from the listing.

## Reproducibility
* `scripts/dfp.py` — exact decryption-failure computation.
* `scripts/estimate_clh_max.py` and `results/estimator_output_<date>.txt` — estimator runs
  (record the estimator commit hash in the results file).

## v2.0.0 → v2.0.1

1. **Modulus per module rank.** Version 2.0.0 used `q = 3329` for all ranks. With the exact
   decryption-failure computation, the rank-4 set at `q = 3329` has δ ≈ 2^-117 (does not reach
   2^-128). Version 2.0.1 uses `q = 2531` (k = 2), `q = 3329` (k = 3), `q = 3557` (k = 4), all
   with δ ≤ 2^-133 (independence heuristic).
2. **Message-recovery instance.** Version 2.0.0 estimated only key recovery. For ML-KEM-512 the
   message-recovery instance is the weakest (dual hybrid 2^136.6 vs 2^139.7), so the earlier
   statement that CLH-MAX-512 (η = 2, q = 3329) was ~7 bits weaker than ML-KEM-512 is replaced:
   CLH-MAX-512 (q = 2531) is within 0.2 bits of the weakest ML-KEM-512 instance; CLH-MAX-1024
   (q = 3557) is about 1.9 bits below ML-KEM-1024.
3. **Introduction.** Removed the incorrect statement that NTRU Prime uses prime-conductor
   cyclotomic rings (its ring is `Z[x]/(x^p - x - 1)`). Added Round5 as prior use of prime-conductor
   cyclotomic rings; no novelty is claimed for the ring.
4. **Scripts.** `scripts/dfp.py` now takes `q` as a parameter; added
   `scripts/estimate_candidates.py` and `scripts/estimate_message_recovery.py`.

## v2.0.1 → v2.0.2

1. **Arithmetic.** Version 2.0.1 said that none of the moduli admits an NTT. This is true modulo
   `q`, but exact products can be computed with an NTT over an auxiliary prime (e.g.
   `469762049 = 7*2^26+1`) because every product in the scheme has one small operand. Verified
   against the explicit reduction modulo `Φ_257` (`scripts/clh_max_ref.py`). Not benchmarked.
2. **Ciphertext size.** New computation (`scripts/compression_dfp.py`): with ML-KEM's compression
   parameters the decryption failure probability is about `2^-83`, `2^-86`, `2^-100` for `k = 2, 3, 4`
   (it does not reach `2^-128`), so uncompressed ciphertexts are 50 %, 41 % and 22 % larger than
   ML-KEM's. A modulus with a native NTT (`q = 12289`) would need `η = 11` for the same security and
   gives `δ ≈ 2^-98`.
3. **Failure model.** Added a Monte Carlo validation (`scripts/validate_dfp.py`): agreement within 1 %
   up to about `3.5σ`; a possible small excess in the far tail for `k = 2` cannot be excluded.
4. **Ring-specific considerations.** New section: hypotheses of the homomorphism-based attacks
   (Eisenträger-Hallgren-Lauter, Elias-Lauter-Ozman-Stange, Chen-Lauter-Stange) checked against the
   field ring. This is not a proof of security.
5. **Lean.** Added `ClhMaxModule.lean`: the game-hopping inequality for arbitrary module rank `k`.
6. **Presentation.** Keywords added; theorem, lemma, proposition numbering is now per environment
   (the first theorem was previously numbered 7); open problems updated; a "Status" paragraph states
   that the note is unrefereed and that CLH-MAX must not be used to protect real data.

## v2.0.2 → v2.1.0

1. **Moduli.** `q = 2531` (`k = 2`) and `q = 3557` (`k = 4`) satisfied `δ < 2^-128` only under an independence
   heuristic. The rigorous bound gives `2^-121.65` and `2^-124.75`. Replaced by `q = 2663` and `q = 3643`
   (certified `2^-134.57` and `2^-131.17`); `k = 3` keeps `q = 3329` (`2^-143.95`).
2. **Decoding.** The definition of `Dec1` mixed centered and canonical representatives. It now uses canonical
   representatives with `h = (q+1)/2`, and a lemma gives the exact success regions and the exact threshold
   `t_q` (`⌊q/4⌋` for `q ≡ 1 mod 4`, `⌈q/4⌉` for `q ≡ 3 mod 4`). The scripts use `t_q`.
3. **Failure bound.** New theorem: Chernoff bound with an exact moment generating function (transfer matrix),
   no independence assumption; certified with interval arithmetic and re-checked with exact rational
   arithmetic. The statement of version 2.0.2 that a possible excess in the far tail would cost "about one
   bit" is withdrawn: the rigorous bound is 9 to 14 bits weaker than the heuristic estimate.
4. **KEM.** The KEM of earlier versions (public-key hash in `G`, `K` derived from a `G`-output and `H(c)`) is
   replaced by the exact `FO^⊥̸` of Hofheinz–Hövelmanns–Kiltz, for which an explicit IND-CCA2 bound in the
   random-oracle model is stated and proved (Theorem 2). The secret key is `(s, pk, z)`: 1600, 2368, 3136 bytes.
5. **Estimates.** Message-recovery instances were measured for the new moduli (identical to key recovery for
   symmetric noise). Weakest-instance dual-hybrid cost: `2^136.2` (`k = 2`, −0.4 bit vs. ML-KEM), `2^196.4`
   (`k = 3`, identical), `2^259.2` (`k = 4`, −3.1 bits).
6. **Asymmetric noise.** Explored with the rigorous bound and the lattice-estimator; no candidate beats the
   symmetric choice. The uSVP model used for scanning does not reproduce the estimator for asymmetric noise.
7. **Compression.** Re-evaluated with the exact threshold and the new moduli; ciphertexts remain 50 %, 41 % and
   22 % larger than ML-KEM's.
8. **New scripts:** `rigorous_dfp.py`, `certified_dfp.py`, `exact_dfp_check.py`, `asym_search.py`,
   `estimate_batch.py`; updated `dfp.py`, `compression_dfp.py`, `clh_max_ref.py`, `estimate_message_recovery.py`.
