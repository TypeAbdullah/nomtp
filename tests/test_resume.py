import tempfile
import uuid
from pathlib import Path
from nomtp.resume import ChunkMap, TransferJournal, TransferJournalState


def test_chunk_map_sparse_ranges():
    chunk_map = ChunkMap(total_chunks=10)
    assert chunk_map.missing_chunks == list(range(10))
    assert not chunk_map.is_complete

    # Mark chunks 0, 1, 2, 4, 5, 8
    for idx in [0, 1, 2, 4, 5, 8]:
        chunk_map.mark_received(idx)

    assert chunk_map.received_count == 6
    ranges = chunk_map.get_sparse_ranges()
    assert ranges == [(0, 2), (4, 5), (8, 8)]

    # New chunk map populating from ranges
    new_map = ChunkMap(total_chunks=10)
    new_map.populate_from_ranges(ranges)
    assert new_map.received_chunks == [0, 1, 2, 4, 5, 8]


def test_transfer_journal_persistence():
    with tempfile.TemporaryDirectory() as tmp_dir:
        journal = TransferJournal(state_dir=tmp_dir)
        tid = str(uuid.uuid4())

        state = TransferJournalState(
            transfer_id=tid,
            transfer_type="UPLOAD",
            local_path="/tmp/test.dat",
            remote_path="test.dat",
            total_size=1024 * 1024,
            chunk_size=64 * 1024,
            total_chunks=16,
            received_chunks=[0, 1, 2, 3],
        )

        journal.save(state)

        loaded = journal.load(tid)
        assert loaded is not None
        assert loaded.transfer_id == tid
        assert loaded.received_chunks == [0, 1, 2, 3]
        assert loaded.total_chunks == 16

        all_states = journal.list_all()
        assert len(all_states) == 1

        journal.delete(tid)
        assert journal.load(tid) is None
