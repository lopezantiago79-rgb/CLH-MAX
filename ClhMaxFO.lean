/-
  ClhMaxFO.lean
  Deterministic part of the FO^{⊥̸} transform of CLH-MAX (Hofheinz–Hövelmanns–Kiltz), as
  implemented in scripts/clh_max_ref.py:

      Encaps(pk):        m ← M ;  c = Enc(pk, m; G(m)) ;  K = H(m, c)
      Decaps(sk, z, c):  m' = Dec(sk, c) ;  if Enc(pk, m'; G(m')) = c then H(m', c) else H(z, c)

  The oracles G : M → R and H : M → C → K are arbitrary ("frozen") functions: this file contains
  NO probabilities. H(m ‖ c) is modelled as H applied to the pair (m, c) (m has fixed length, so
  the encoding is injective) and the secret seed z has the same type as m (both are 32 bytes in
  the reference implementation).

  What is proved here
    1. decaps_encaps        correctness: without a decryption error at m, Decaps(Encaps m) = K.
    2. decaps_of_valid      if c re-encrypts to itself, Decaps(c) = H(Dec c, c).
    3. decaps_of_invalid    otherwise Decaps(c) = H(z, c)  (implicit rejection).
    4. decapsSim_eq_decaps  Decaps can be SIMULATED without the secret key, using only the list L
                            of messages queried to G, provided (a) no m ∈ L has a decryption
                            error and (b) every valid ciphertext has its message in L.

  What is NOT proved here (needs an oracle/probability framework, e.g. VCVio)
    - that (a) fails with probability at most q_RO · δ,
    - that (b) fails with negligible probability (spreadness of the encryption + ROM),
    - that H(z, ·) is indistinguishable from uniform while z stays secret,
    - the final reduction to IND-CPA / MLWE.

  Status: compiles with no messages and no `sorry`; `#print axioms
  ClhMaxFO.decapsSim_eq_decaps` reports only [propext]. Uses only core Lean 4 (no Mathlib).
  Check with:   lake env lean ClhMaxFO.lean
-/

namespace ClhMaxFO

/-- PKE scheme once the coins are fixed: deterministic encryption and decryption. -/
structure DetPKE (PK SK M R C : Type) where
  enc : PK → M → R → C
  dec : SK → C → M

variable {PK SK M R C K : Type} [DecidableEq C]

/-- Deterministic part of Encaps for message `m`: returns (ciphertext, key). -/
def encaps (S : DetPKE PK SK M R C) (G : M → R) (H : M → C → K) (pk : PK) (m : M) : C × K :=
  (S.enc pk m (G m), H m (S.enc pk m (G m)))

/-- Decaps with re-encryption check and implicit rejection (secret seed `z`). -/
def decaps (S : DetPKE PK SK M R C) (G : M → R) (H : M → C → K)
    (pk : PK) (sk : SK) (z : M) (c : C) : K :=
  if S.enc pk (S.dec sk c) (G (S.dec sk c)) = c then H (S.dec sk c) c else H z c

/-- First message in `L` whose encryption (with coins `G m`) equals `c`. -/
def findPre (S : DetPKE PK SK M R C) (G : M → R) (pk : PK) (c : C) : List M → Option M
  | [] => none
  | m :: L => if S.enc pk m (G m) = c then some m else findPre S G pk c L

/-- Decaps simulated WITHOUT the secret key: uses only the list of queried messages. -/
def decapsSim (S : DetPKE PK SK M R C) (G : M → R) (H : M → C → K)
    (pk : PK) (z : M) (L : List M) (c : C) : K :=
  match findPre S G pk c L with
  | some m => H m c
  | none => H z c

/-! ### 1–3. Correctness and the two branches of Decaps -/

theorem decaps_of_valid (S : DetPKE PK SK M R C) (G : M → R) (H : M → C → K)
    (pk : PK) (sk : SK) (z : M) (c : C)
    (h : S.enc pk (S.dec sk c) (G (S.dec sk c)) = c) :
    decaps S G H pk sk z c = H (S.dec sk c) c := by
  simp [decaps, h]

theorem decaps_of_invalid (S : DetPKE PK SK M R C) (G : M → R) (H : M → C → K)
    (pk : PK) (sk : SK) (z : M) (c : C)
    (h : S.enc pk (S.dec sk c) (G (S.dec sk c)) ≠ c) :
    decaps S G H pk sk z c = H z c := by
  simp [decaps, h]

/-- Correctness: if there is no decryption error at `m`, Decaps(Encaps m) = K. -/
theorem decaps_encaps (S : DetPKE PK SK M R C) (G : M → R) (H : M → C → K)
    (pk : PK) (sk : SK) (z : M) (m : M)
    (h : S.dec sk (S.enc pk m (G m)) = m) :
    decaps S G H pk sk z (encaps S G H pk m).1 = (encaps S G H pk m).2 := by
  simp [encaps, decaps, h]

/-! ### Properties of `findPre` -/

theorem findPre_none_of (S : DetPKE PK SK M R C) (G : M → R) (pk : PK) (c : C) :
    ∀ (L : List M), (∀ m ∈ L, S.enc pk m (G m) ≠ c) → findPre S G pk c L = none
  | [], _ => by simp [findPre]
  | a :: L, h => by
      have ha : S.enc pk a (G a) ≠ c := h a (by simp)
      have hL : ∀ m ∈ L, S.enc pk m (G m) ≠ c := fun m hm => h m (by simp [hm])
      simp [findPre, ha, findPre_none_of S G pk c L hL]

theorem findPre_exists (S : DetPKE PK SK M R C) (G : M → R) (pk : PK) (c : C) :
    ∀ (L : List M) (m : M), m ∈ L → S.enc pk m (G m) = c →
      ∃ m', findPre S G pk c L = some m'
  | [], m, hm, _ => by simp at hm
  | a :: L, m, hm, hc => by
      by_cases ha : S.enc pk a (G a) = c
      · exact ⟨a, by simp [findPre, ha]⟩
      · have hmL : m ∈ L := by
          rcases List.mem_cons.mp hm with h | h
          · subst h
            exact absurd hc ha
          · exact h
        obtain ⟨m', hm'⟩ := findPre_exists S G pk c L m hmL hc
        exact ⟨m', by simp [findPre, ha, hm']⟩

theorem findPre_spec (S : DetPKE PK SK M R C) (G : M → R) (pk : PK) (c : C) :
    ∀ (L : List M) (m : M), findPre S G pk c L = some m →
      m ∈ L ∧ S.enc pk m (G m) = c
  | [], m, h => by simp [findPre] at h
  | a :: L, m, h => by
      by_cases ha : S.enc pk a (G a) = c
      · have h' : a = m := by simpa [findPre, ha] using h
        subst h'
        exact ⟨by simp, ha⟩
      · have h' : findPre S G pk c L = some m := by simpa [findPre, ha] using h
        have ih := findPre_spec S G pk c L m h'
        exact ⟨by simp [ih.1], ih.2⟩

/-! ### 4. Decapsulation can be simulated without the secret key -/

/-- If no message in `L` has a decryption error (`hgood`) and every valid ciphertext has its
decrypted message in `L` (`hcover`), the simulated Decaps equals the real one. -/
theorem decapsSim_eq_decaps (S : DetPKE PK SK M R C) (G : M → R) (H : M → C → K)
    (pk : PK) (sk : SK) (z : M) (L : List M) (c : C)
    (hgood : ∀ m ∈ L, S.dec sk (S.enc pk m (G m)) = m)
    (hcover : S.enc pk (S.dec sk c) (G (S.dec sk c)) = c → S.dec sk c ∈ L) :
    decapsSim S G H pk z L c = decaps S G H pk sk z c := by
  by_cases hv : S.enc pk (S.dec sk c) (G (S.dec sk c)) = c
  · -- c is valid: its message is in L and findPre returns an m'' that encrypts to c
    have hmem := hcover hv
    obtain ⟨m'', hm''⟩ := findPre_exists S G pk c L (S.dec sk c) hmem hv
    obtain ⟨hm''L, hm''c⟩ := findPre_spec S G pk c L m'' hm''
    have heq : S.dec sk c = m'' := by
      have h2 := hgood m'' hm''L
      rw [hm''c] at h2
      exact h2
    rw [decaps_of_valid S G H pk sk z c hv]
    simp [decapsSim, hm'', heq]
  · -- c is invalid: no m ∈ L encrypts to c
    have hnone : findPre S G pk c L = none := by
      refine findPre_none_of S G pk c L ?_
      intro m hm hmc
      apply hv
      have h2 := hgood m hm
      rw [hmc] at h2
      rw [h2]
      exact hmc
    rw [decaps_of_invalid S G H pk sk z c hv]
    simp [decapsSim, hnone]

end ClhMaxFO

#print axioms ClhMaxFO.decaps_encaps
#print axioms ClhMaxFO.decapsSim_eq_decaps
