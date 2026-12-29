"""
CLH-MAX: producto en R_q = Z_q[X]/Phi_257 por NTT-512 por lotes (numpy), conectado a clh_max_ref.py.
Coloca este archivo junto a clh_max_ref.py (carpeta scripts/).  NO es de tiempo constante.

Se apoya en la observacion de clh_max_ref.py: en CLH-MAX TODO producto tiene un operando pequeno
(secreto s, aleatoriedad r; coeficientes en [-2, 2]).  Entonces los coeficientes enteros exactos
del producto acumulado de k terminos cumplen |c| <= k*256*(q//2)*2, y alcanza el primo auxiliar
PA = 469762049 (29 bits) de clh_max_ref.py.  Con PA < 2^29, cada producto cabe en 58 bits y la suma
de k <= 41 productos cabe en int64: la acumulacion es REALMENTE diferida (una sola reduccion).

Uso:
    import clh_max_ref as ref, clh_max_ref_ntt as fast
    fast.install()      # reemplaza pke_keygen / pke_enc / pke_dec de ref; ref.kem_* los usan
    fast.uninstall()    # restaura los originales

    python3 clh_max_ref_ntt.py            # pruebas de equivalencia con el codigo original
    python3 clh_max_ref_ntt.py --bench    # medicion
"""
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import clh_max_ref as ref  # noqa: E402

NC, NN, PA = 256, 512, ref.PA
ETA = 2                                         # cota de los coeficientes del operando pequeno


# ------------------------------------------------------------ NTT por lotes
def _stage_tables(root):
    tabs, h = [], 1
    while h < NN:
        wl, x, t = pow(root, NN // (2 * h), PA), 1, np.empty(h, dtype=np.int64)
        for i in range(h):
            t[i] = x
            x = x * wl % PA
        tabs.append(t)
        h *= 2
    return tabs


_W = pow(3, (PA - 1) // NN, PA)
assert pow(_W, NN // 2, PA) == PA - 1                       # orden exacto 512
_TW, _TWI = _stage_tables(_W), _stage_tables(pow(_W, PA - 2, PA))
_NINV = pow(NN, PA - 2, PA)
_REV = np.array([int(format(i, "09b")[::-1], 2) for i in range(NN)])


def _transform(X, tabs):
    """X: (m, 512) int64 en [0, PA). Devuelve la NTT (sin escalar) de cada fila."""
    m = X.shape[0]
    X = X[:, _REV]
    h = 1
    for tw in tabs:
        X = X.reshape(m, NN // (2 * h), 2, h)
        u, v = X[:, :, 0, :], X[:, :, 1, :] * tw % PA
        Y = np.empty_like(X)
        Y[:, :, 0, :] = (u + v) % PA
        Y[:, :, 1, :] = (u - v) % PA
        X, h = Y.reshape(m, NN), h * 2
    return X


def forward(polys, q):
    """(m, 256) coeficientes (mod q o con signo) -> (m, 512) transformada mod PA del rep. centrado."""
    x = np.asarray(polys, dtype=np.int64) % q
    c = np.where(x > q // 2, x - q, x)
    out = np.zeros((c.shape[0], NN), dtype=np.int64)
    out[:, :NC] = c % PA
    return _transform(out, _TW)


def _from_ntt(acc, q):
    c = _transform(acc % PA, _TWI) * _NINV % PA
    c = np.where(c > PA // 2, c - PA, c)                    # enteros exactos
    p = np.zeros((c.shape[0], 257), dtype=np.int64)
    p += c[:, :257]
    p[:, :254] += c[:, 257:511]                             # X^257 = 1
    return (p[:, :256] - p[:, 256:257]) % q                 # X^256 = -(1+...+X^255)


def _check(q, k, small):
    smax = int(np.abs(np.where(small % q > q // 2, small % q - q, small % q)).max())
    if 2 * k * NC * (q // 2) * smax >= PA or k * PA * PA >= 2 ** 63:
        raise ValueError("operando 'pequeno' demasiado grande o demasiados terminos para PA")


def matvec(Ahat, small, q, transposed=False):
    """A*s (o A^T*s) con A ya transformada (k,k,512) y s pequeno (k,256)."""
    k = len(small)
    _check(q, k, np.asarray(small))
    sh = forward(small, q)
    M = Ahat.transpose(1, 0, 2) if transposed else Ahat
    return _from_ntt((M * sh[None, :, :]).sum(axis=1), q)   # acumulacion diferida


def inner(uniform, small, q):
    """sum_i uniform_i * small_i en R_q con una sola NTT inversa."""
    _check(q, len(small), np.asarray(small))
    acc = (forward(uniform, q) * forward(small, q)).sum(axis=0, keepdims=True)
    return _from_ntt(acc, q)[0]


# ---------------------------------------------------------- matriz (con cache)
_expand = ref.expand_matrix
_USE_CACHE, _CACHE = True, {}


def set_cache(flag):
    global _USE_CACHE
    _USE_CACHE = bool(flag)
    _CACHE.clear()


def _matrix(rho, k, q):
    key = (bytes(rho), k, q)
    if _USE_CACHE and key in _CACHE:
        return _CACHE[key]
    A = _expand(rho, k, q)
    Ahat = forward(A.reshape(k * k, NC), q).reshape(k, k, NN)
    if _USE_CACHE:
        if len(_CACHE) >= 16:
            _CACHE.clear()
        _CACHE[key] = (A, Ahat)
    return A, Ahat


# --------------------------------------------------------------------- PKE
def pke_keygen(k, q, d):
    rho, sigma = d[:32], d[32:64]
    _, Ahat = _matrix(rho, k, q)
    s = [ref.cbd2(sigma, j) for j in range(k)]
    e = [ref.cbd2(sigma, k + j) for j in range(k)]
    t = (matvec(Ahat, np.array(s), q) + np.array(e)) % q
    return (rho, [t[i] for i in range(k)]), s


def pke_enc(pk, m_bits, coins, k, q):
    rho, t = pk
    _, Ahat = _matrix(rho, k, q)
    r = [ref.cbd2(coins, j) for j in range(k)]
    e1 = [ref.cbd2(coins, k + j) for j in range(k)]
    e2 = ref.cbd2(coins, 2 * k)
    u = (matvec(Ahat, np.array(r), q, transposed=True) + np.array(e1)) % q
    v = (inner(np.array(t), np.array(r), q) + e2 + ((q + 1) // 2) * m_bits) % q
    return [u[i] for i in range(k)], v


def pke_dec(s, ct, k, q):
    u, v = ct
    w = (v - inner(np.array(u), np.array(s), q)) % q
    return ((4 * w >= q) & (4 * w < 3 * q)).astype(np.int64)


_ORIG = (ref.pke_keygen, ref.pke_enc, ref.pke_dec)


def install():
    ref.pke_keygen, ref.pke_enc, ref.pke_dec = pke_keygen, pke_enc, pke_dec


def uninstall():
    ref.pke_keygen, ref.pke_enc, ref.pke_dec = _ORIG


# ------------------------------------------------------------------ pruebas
def _selftest():
    rng = np.random.default_rng(11)
    for name, (k, q) in ref.PARAMS.items():
        # 1) producto matriz-vector y inner contra ring_mul del codigo original
        A = rng.integers(0, q, (k, k, NC))
        s = rng.integers(-ETA, ETA + 1, (k, NC))
        Ahat = forward(A.reshape(k * k, NC), q).reshape(k, k, NN)
        for tr in (False, True):
            got = matvec(Ahat, s, q, transposed=tr)
            for i in range(k):
                want = sum(ref.ring_mul(A[j, i] if tr else A[i, j], s[j] % q, q) for j in range(k)) % q
                assert np.array_equal(got[i], want)
        t = rng.integers(0, q, (k, NC))
        assert np.array_equal(inner(t, s, q),
                              sum(ref.ring_mul(t[j], s[j] % q, q) for j in range(k)) % q)
        # 2) peor caso de magnitud: A = q//2 en todo, s = +-2 alineado
        A = np.full((k, k, NC), q // 2)
        s = np.full((k, NC), ETA)
        Ahat = forward(A.reshape(k * k, NC), q).reshape(k, k, NN)
        got = matvec(Ahat, s, q)
        for i in range(k):
            assert np.array_equal(got[i], sum(ref.ring_mul(A[i, j], s[j] % q, q) for j in range(k)) % q)
        # 3) PKE identico al original con la misma aleatoriedad
        for _ in range(5):
            d, coins, m = os.urandom(64), os.urandom(32), rng.integers(0, 2, NC)
            (rho, t0), s0 = _ORIG[0](k, q, d)
            (rho1, t1), s1 = pke_keygen(k, q, d)
            assert rho == rho1 and all(np.array_equal(a, b) for a, b in zip(t0, t1))
            assert all(np.array_equal(a, b) for a, b in zip(s0, s1))
            c0 = _ORIG[1]((rho, t0), m, coins, k, q)
            c1 = pke_enc((rho, t1), m, coins, k, q)
            assert all(np.array_equal(a, b) for a, b in zip(c0[0], c1[0])) and np.array_equal(c0[1], c1[1])
            assert np.array_equal(_ORIG[2](s0, c0, k, q), pke_dec(s1, c1, k, q))
        # 4) KEM con el codigo parcheado, y mezclado original <-> rapido
        for use_cache in (False, True):
            set_cache(use_cache)
            install()
            try:
                pk, sk = ref.kem_keygen(name)
                ok = 0
                for _ in range(5):
                    ct, K = ref.kem_encaps(name, pk)
                    ok += ref.kem_decaps(name, sk, ct) == K
                    bad = ([x.copy() for x in ct[0]], ct[1].copy())
                    bad[1][5] = (bad[1][5] + 700) % q
                    ok += ref.kem_decaps(name, sk, bad) != K
                assert ok == 10
            finally:
                uninstall()
        pk, sk = ref.kem_keygen(name)                       # original
        install()
        ct, K = ref.kem_encaps(name, pk)                    # encapsula rapido
        uninstall()
        assert ref.kem_decaps(name, sk, ct) == K            # decapsula original
        print("CLH-MAX-%d (k=%d, q=%d): equivalencia con el codigo original OK" % (name, k, q))
    set_cache(True)
    print("TODAS LAS PRUEBAS OK")


# ---------------------------------------------------------------- medicion
def _median(f, reps):
    ts = []
    for _ in range(reps):
        t0 = time.perf_counter()
        f()
        ts.append(time.perf_counter() - t0)
    return sorted(ts)[len(ts) // 2]


def _bench():
    rng = np.random.default_rng(5)
    print("A) Solo aritmetica del anillo: una matriz-vector A*s (mediana, microsegundos)")
    print("%-14s %12s %14s %18s" % ("", "ring_mul x k^2", "NTT (A fria)", "NTT (A guardada)"))
    for name, (k, q) in ref.PARAMS.items():
        A = rng.integers(0, q, (k, k, NC))
        s = rng.integers(-ETA, ETA + 1, (k, NC))
        Ahat = forward(A.reshape(k * k, NC), q).reshape(k, k, NN)

        def orig():
            return [sum(ref.ring_mul(A[i, j], s[j] % q, q) for j in range(k)) % q for i in range(k)]

        def cold():
            return matvec(forward(A.reshape(k * k, NC), q).reshape(k, k, NN), s, q)

        def warm():
            return matvec(Ahat, s, q)

        print("CLH-MAX-%-5d %12.0f %14.0f %18.0f" % (name, _median(orig, 200) * 1e6,
                                                     _median(cold, 200) * 1e6, _median(warm, 200) * 1e6))

    print("\nB) KEM completo (mediana, milisegundos); la matriz A se memoriza en AMBAS versiones,")
    print("   de modo que la diferencia es solo el producto en el anillo")
    print("%-14s %-9s %10s %10s" % ("", "operacion", "original", "NTT-512"))
    memo = {}

    def expand_memo(rho, k, q):
        key = (bytes(rho), k, q)
        if key not in memo:
            memo[key] = _expand(rho, k, q)
        return memo[key]

    for name, (k, q) in ref.PARAMS.items():
        res = {}
        for label, patched in (("original", False), ("NTT-512", True)):
            ref.expand_matrix = expand_memo
            set_cache(True)
            if patched:
                install()
            pk, sk = ref.kem_keygen(name)
            ct, _ = ref.kem_encaps(name, pk)
            res[label] = (_median(lambda: ref.kem_keygen(name), 15),
                          _median(lambda: ref.kem_encaps(name, pk), 15),
                          _median(lambda: ref.kem_decaps(name, sk, ct), 15))
            uninstall()
            ref.expand_matrix = _expand
        for i, op in enumerate(("keygen", "encaps", "decaps")):
            print("CLH-MAX-%-5d %-9s %10.2f %10.2f" % (name, op, res["original"][i] * 1e3,
                                                      res["NTT-512"][i] * 1e3))
    print("\nTiempos de numpy/Python en esta maquina: orientativos, no extrapolables a C ni SIMD.")


if __name__ == "__main__":
    _selftest()
    if "--bench" in sys.argv:
        _bench()
