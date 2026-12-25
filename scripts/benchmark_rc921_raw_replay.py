import sys
from pathlib import Path
root=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(root/"src"),str(root/"tests")]
from tempfile import TemporaryDirectory
from pathlib import Path
from unittest.mock import patch
import numpy as np
from test_rc894_recovery_director import run
from test_rc356_deep_recall import Model
from test_rc659_strategy_dashboard import source
from vnvoice.recovery_policy import DecodeBudget
with TemporaryDirectory() as d:
 p=source(Path(d)/'a.wav'); cp=Path(d)/'cp'
 with patch('vnvoice.acoustic_intelligence.recovery_view',lambda x:(np.zeros_like(x),'unusable')):
  run(p,Model([[]]),[(1000,1500)],DecodeBudget(1,10),cp)
 m=Model([[]]); budget=DecodeBudget(2,10)
 with patch('vnvoice.acoustic_intelligence.recovery_view',lambda x:(np.cos(np.arange(len(x))*.04).astype('f'),'speech_band')):
  out=run(p,m,[(1000,1500)],budget,cp)
 print('replay_decode_calls=',len(m.calls),'audio_seconds=',budget.seconds,'remaining_ms=',out.deep_report['remaining_ms'])
