from vnvoice.subtitle_completion import completion_commands
from itertools import combinations

KEYS = ('mixed_auto','mixed_continue','mixed_start','mixed_review','mixed_cancel','recover','auto','deep','full','timing','audit','export','pipeline','custom')

def test_all_available_commands_exactly_once():
    for n in range(len(KEYS)+1):
        for keys in combinations(KEYS,n):
            actions=[(k,k,'description') for k in keys]
            for recommended in (None,'recover','mixed_auto','mixed_cancel','export','absent'):
                primary, export, groups=completion_commands(actions,recommended)
                flat=[a for a in (primary,export) if a]+[a for _,items in groups for a in items]
                assert sorted(a[0] for a in flat)==sorted(keys)
                assert (primary[0] if primary else None)==(recommended if recommended in keys and recommended!='export' else None)
                assert (export[0] if export else None)==('export' if 'export' in keys else None)

def test_recommended_session_action_has_priority():
    actions=[(k,k,'') for k in ('mixed_review','mixed_continue','mixed_cancel','recover','export')]
    for key in ('mixed_review','mixed_cancel','mixed_continue'):
        primary,_,_=completion_commands(actions,key)
        assert primary[0]==key

def test_no_implicit_recognition():
    primary,_,groups=completion_commands([('mixed_auto','auto','')],None)
    assert primary is None and groups
