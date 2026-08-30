import hashlib
from nomtp.integrity import (
    IncrementalHasher,
    MerkleTree,
    compute_crc32c,
    compute_sha256,
)


def test_crc32c_and_sha256():
    data = b"NOMTP high-speed data stream verification"
    crc = compute_crc32c(data)
    assert crc != 0
    assert isinstance(crc, int)

    sha = compute_sha256(data)
    assert sha == hashlib.sha256(data).hexdigest()


def test_incremental_hasher():
    hasher = IncrementalHasher("sha256")
    part1 = b"Part 1 of the transfer payload; "
    part2 = b"Part 2 of the transfer payload."
    hasher.update(part1)
    hasher.update(part2)

    assert hasher.total_bytes == len(part1) + len(part2)
    assert hasher.hexdigest() == hashlib.sha256(part1 + part2).hexdigest()


def test_merkle_tree_construction_and_verification():
    chunks = [
        b"Chunk 0 data",
        b"Chunk 1 data",
        b"Chunk 2 data",
        b"Chunk 3 data",
    ]
    leaf_hashes = [compute_sha256(c) for c in chunks]

    tree = MerkleTree(leaf_hashes)
    assert tree.root != ""

    for idx, leaf_hash in enumerate(leaf_hashes):
        proof = tree.get_proof(idx)
        assert len(proof) > 0
        valid = MerkleTree.verify_proof(leaf_hash, proof, tree.root)
        assert valid is True

    # Check that corrupt proof fails
    corrupt_hash = compute_sha256(b"Corrupted chunk data")
    assert MerkleTree.verify_proof(corrupt_hash, tree.get_proof(0), tree.root) is False
