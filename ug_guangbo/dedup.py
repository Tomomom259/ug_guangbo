from __future__ import annotations

import hashlib
import re

TOKEN_RE = re.compile(r"\w+", re.UNICODE)


def _tokenize(text: str) -> list[str]:
    tokens = [token for token in TOKEN_RE.findall(text) if len(token) > 1]
    if len(tokens) >= 3:
        return [" ".join(tokens[index : index + 3]) for index in range(len(tokens) - 2)]
    if tokens:
        return tokens

    compact = "".join(character for character in text if not character.isspace())
    if len(compact) >= 5:
        return [compact[index : index + 5] for index in range(len(compact) - 4)]
    return [compact] if compact else []


def simhash_hex(text: str, hashbits: int = 64) -> str:
    vector = [0] * hashbits
    features = _tokenize(text)
    if not features:
        return "0" * (hashbits // 4)

    for feature in features:
        digest = hashlib.blake2b(feature.encode("utf-8"), digest_size=8).digest()
        value = int.from_bytes(digest, "big")
        for bit in range(hashbits):
            if value & (1 << bit):
                vector[bit] += 1
            else:
                vector[bit] -= 1

    fingerprint = 0
    for bit, score in enumerate(vector):
        if score >= 0:
            fingerprint |= 1 << bit
    return f"{fingerprint:0{hashbits // 4}x}"


def band_keys(simhash_value: str, band_count: int = 4) -> list[str]:
    total_bits = len(simhash_value) * 4
    band_bits = total_bits // band_count
    mask = (1 << band_bits) - 1
    value = int(simhash_value, 16)
    keys: list[str] = []
    for band_index in range(band_count):
        chunk = (value >> (band_index * band_bits)) & mask
        keys.append(f"{band_index}:{chunk:0{band_bits // 4}x}")
    return keys


def hamming_distance(left: str, right: str) -> int:
    return (int(left, 16) ^ int(right, 16)).bit_count()


def is_near_duplicate(
    candidate_simhash: str,
    candidate_length: int,
    existing_rows: list[tuple[str, int]],
    threshold: int,
    min_length_ratio: float = 0.85,
) -> bool:
    for existing_simhash, existing_length in existing_rows:
        if existing_length <= 0:
            continue
        length_ratio = min(candidate_length, existing_length) / max(candidate_length, existing_length)
        if length_ratio < min_length_ratio:
            continue
        if hamming_distance(candidate_simhash, existing_simhash) <= threshold:
            return True
    return False
