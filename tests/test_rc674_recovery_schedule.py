from vnvoice.recovery_workspace import recovery_schedule, recovery_schedule_report, priority_indices
import pytest

def test_all_windows_retained_and_first_batch_compatible():
    rows=[(i*26000,i*26000+25000,'isolated') for i in range(25)]
    rows.append((700000,700200,'edge'))
    batches=recovery_schedule(rows)
    assert batches[0]==tuple(rows[i] for i in sorted(priority_indices(rows)))
    assert sorted(row for batch in batches for row in batch)==sorted(rows)
    assert all(len(b)<=12 and sum(y-x for x,y,_ in b)<=45000 for b in batches)
    assert 'chưa đưa vào lượt đầu: 24 vùng' in recovery_schedule_report(batches)

def test_long_range_keeps_tail():
    batches=recovery_schedule([(0,126540,'isolated')])
    spans=sorted((a,b) for batch in batches for a,b,_ in batch)
    assert spans[0][0]==0 and spans[-1][1]==126540
    assert all(a[1]==b[0] for a,b in zip(spans,spans[1:]))
    assert sum(b-a for a,b in spans)==126540

def test_empty_and_invalid():
    assert recovery_schedule([])==()
    assert '0 vùng' in recovery_schedule_report(())
    with pytest.raises(ValueError): recovery_schedule([(0,99,'edge')])
    with pytest.raises(ValueError): recovery_schedule([],max_windows=0)
