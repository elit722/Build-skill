"""Lecture et écriture NBT (Java, gros-boutiste). Les tableaux sont des tableaux numpy int8, int32 ou int64."""
import gzip
import struct
import zlib

import numpy as np


class Byte(int):
    pass


class Short(int):
    pass


class Int(int):
    pass


class Long(int):
    pass


class Float(float):
    pass


class Double(float):
    pass


class Liste(list):
    """Liste vide ou typée explicitement : Liste([], type=10)."""
    def __init__(self, contenu=(), type=0):
        super().__init__(contenu)
        self.type = type


_NUM = {1: (Byte, ">b"), 2: (Short, ">h"), 3: (Int, ">i"), 4: (Long, ">q"), 5: (Float, ">f"), 6: (Double, ">d")}
_TAB = {7: ">i1", 11: ">i4", 12: ">i8"}


def _type(v):
    if isinstance(v, bool):
        return 1
    for t, (c, _) in _NUM.items():
        if type(v) is c:
            return t
    if isinstance(v, np.ndarray):
        return {1: 7, 4: 11, 8: 12}[v.dtype.itemsize]
    if isinstance(v, str):
        return 8
    if isinstance(v, dict):
        return 10
    if isinstance(v, (list, tuple)):
        return 9
    if isinstance(v, int):
        return 3
    if isinstance(v, float):
        return 6
    raise TypeError(f"valeur NBT non gérée : {type(v)}")


def _mutf8(s):
    # Java : le zéro et les caractères hors BMP ont un codage particulier
    out = bytearray()
    for c in s:
        n = ord(c)
        if n == 0:
            out += b"\xc0\x80"
        elif n > 0xFFFF:
            n -= 0x10000
            for u in (0xD800 + (n >> 10), 0xDC00 + (n & 0x3FF)):
                out += bytes((0xE0 | u >> 12, 0x80 | u >> 6 & 63, 0x80 | u & 63))
        else:
            out += c.encode("utf-8", "surrogatepass")
    return struct.pack(">H", len(out)) + out


def _ecrire(out, t, v):
    if t in _NUM:
        out.append(struct.pack(_NUM[t][1], v))
    elif t in _TAB:
        out.append(struct.pack(">i", len(v)))
        out.append(np.asarray(v).astype(_TAB[t]).tobytes())
    elif t == 8:
        out.append(_mutf8(v))
    elif t == 9:
        te = _type(v[0]) if len(v) else getattr(v, "type", 0)
        out.append(struct.pack(">bi", te, len(v)))
        for e in v:
            if _type(e) != te:
                raise TypeError("une liste NBT ne mélange pas les types")
            _ecrire(out, te, e)
    elif t == 10:
        for k, e in v.items():
            te = _type(e)
            out.append(bytes((te,)))
            out.append(_mutf8(k))
            _ecrire(out, te, e)
        out.append(b"\0")


def ecrire(racine, nom="", compresser=True):
    out = [b"\x0a", _mutf8(nom)]
    _ecrire(out, 10, racine)
    brut = b"".join(out)
    return gzip.compress(brut, 6, mtime=0) if compresser else brut


class _Lecteur:
    def __init__(self, b):
        self.b, self.i = b, 0

    def pris(self, n):
        if n < 0 or self.i + n > len(self.b):
            raise ValueError("fichier NBT tronqué")
        r = self.b[self.i:self.i + n]
        self.i += n
        return r

    def texte(self):
        o = self.pris(struct.unpack(">H", self.pris(2))[0])
        if o.isascii():
            return o.decode("ascii")
        s = o.replace(b"\xc0\x80", b"\0").decode("utf-8", "surrogatepass")
        return s.encode("utf-16-le", "surrogatepass").decode("utf-16-le", "replace")

    def valeur(self, t):
        if t in _NUM:
            c, f = _NUM[t]
            return c(struct.unpack(f, self.pris(struct.calcsize(f)))[0])
        if t in _TAB:
            n = struct.unpack(">i", self.pris(4))[0]
            d = np.dtype(_TAB[t])
            return np.frombuffer(self.pris(n * d.itemsize), d).astype(d.newbyteorder("="))
        if t == 8:
            return self.texte()
        if t == 9:
            te, n = struct.unpack(">bi", self.pris(5))
            return Liste((self.valeur(te) for _ in range(n)), te)
        if t == 10:
            d = {}
            while True:
                te = self.pris(1)[0]
                if te == 0:
                    return d
                k = self.texte()
                d[k] = self.valeur(te)
        raise ValueError(f"type NBT inconnu : {t}")


def lire(octets):
    """Renvoie (nom de la racine, contenu). Accepte brut, gzip ou zlib."""
    if octets[:2] == b"\x1f\x8b":
        octets = gzip.decompress(octets)
    elif octets[:1] == b"\x78":
        octets = zlib.decompress(octets)
    l = _Lecteur(octets)
    if l.pris(1) != b"\x0a":
        raise ValueError("ce n'est pas un fichier NBT")
    nom = l.texte()
    return nom, l.valeur(10)
