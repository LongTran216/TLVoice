import itertools
import pytest
from vnvoice.story_global_solver import solve_paths
from vnvoice.character_director import parse_story

def test_exact_marginals():
    opts=[{None:0,'A':5},{None:0,'B':-2},{None:0,'A':3}]
    links=[{}, {('A','B'):7},{('B','A'):4}]
    ranks=solve_paths(opts,links)
    paths=list(itertools.product(*opts))
    def score(p):return sum(opts[i][a] for i,a in enumerate(p))+sum(links[i].get((p[i-1],p[i]),0) for i in range(1,len(p)))
    for i,rank in enumerate(ranks):assert dict(rank)=={a:max(score(p) for p in paths if p[i]==a) for a in opts[i]}

def test_empty():assert solve_paths([],[])==[]

@pytest.mark.parametrize('text', ['Tần Dịch hỏi Tiểu Hi: “Có không?”\n“Vâng.”','Tần Dịch nói: “Chào.”\n***\n“Vâng.”','Tần Dịch nói: “Tiểu Hi đã về.”\n“Vâng.”'])
def test_observer_preserves_default(text):
    got=[]; a=parse_story(text,known_names=['Tần Dịch','Tiểu Hi']); b=parse_story(text,known_names=['Tần Dịch','Tiểu Hi'],global_solver_observer=got.extend)
    assert a==b and ''.join(x.text for x in b)==text and got

def test_no_alternation():
    assert all(r[0][0] is None for r in solve_paths([{None:0,'A':-1},{None:0,'B':-1}],[{},{}]))
