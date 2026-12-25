"""Static import map and MainWindow inventory; does not import Qt or infer dead code."""
from pathlib import Path
import argparse, ast, collections, json
ROOT=Path(__file__).resolve().parents[1]

def inventory(root):
    base=root/'src'/'vnvoice'
    files={'.'.join(p.relative_to(base).with_suffix('').parts):p for p in base.rglob('*.py')}
    names=set(files)
    edges={}; external=collections.Counter()
    methods=[]
    for name,path in sorted(files.items()):
        tree=ast.parse(path.read_text(encoding='utf-8-sig'),filename=str(path))
        links=set()
        for n in ast.walk(tree):
            if isinstance(n,ast.ImportFrom):
                if n.level:
                    parent=name.split('.')[:-n.level]
                    head='.'.join(parent+([n.module] if n.module else []))
                    candidates=[head] if n.module else ['.'.join(filter(None,[head,x.name])) for x in n.names]
                elif (n.module or '').startswith('vnvoice.'):
                    candidates=[n.module.removeprefix('vnvoice.')]
                elif n.module=='vnvoice':
                    candidates=[x.name for x in n.names]
                else:
                    external[(n.module or '').split('.')[0]]+=1
                    continue
            elif isinstance(n,ast.Import):
                candidates=[x.name.removeprefix('vnvoice.') for x in n.names if x.name.startswith('vnvoice.')]
                for x in n.names:
                    if not x.name.startswith('vnvoice.'):external[x.name.split('.')[0]]+=1
            else:continue
            for c in candidates:
                while c and c not in names:c=c.rpartition('.')[0]
                if c and c!=name:links.add(c)
        edges[name]=sorted(links)
        if name=='main':
            for c in tree.body:
                if isinstance(c,ast.ClassDef) and c.name=='MainWindow':
                    methods=[dict(name=m.name,start=m.lineno,end=m.end_lineno,lines=m.end_lineno-m.lineno+1)
                             for m in c.body if isinstance(m,(ast.FunctionDef,ast.AsyncFunctionDef))]
    def reach(n):
        todo=[n];seen=set()
        while todo:
            x=todo.pop()
            if x in seen:continue
            seen.add(x);todo.extend(edges.get(x,[]))
        return seen
    # Strongly connected groups from mutual reachability (small graph).
    reachable={n:reach(n) for n in names}; unseen=set(names); cycles=[]
    while unseen:
        n=min(unseen);group=sorted(x for x in reachable[n] if n in reachable[x])
        unseen.difference_update(group)
        if len(group)>1:cycles.append(group)
    counts=collections.Counter(x for links in edges.values() for x in links)
    return dict(schema=1,notice='Static imports only; dynamic calls/plugin imports or reachability at runtime are not proven.',
                modules=len(files),edge_count=sum(map(len,edges.values())),edges=edges,
                cyclic_groups=sorted(cycles,key=lambda x:(-len(x),x)),
                incoming_top=counts.most_common(25),external_import_frequency=external.most_common(35),
                mainwindow_methods=methods,main_static_reachable_count=len(reach('main')),
                not_reachable_from_main=sorted(names-reach('main')),
                entrypoints={x:sorted(reach(x)) for x in ['main','api','story_narrative_v2','story_scene_ai','pipeline_recovery','gui_task_runtime'] if x in names})

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True);p.add_argument('--root',type=Path,default=ROOT)
    a=p.parse_args();result=inventory(a.root);a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    print('modules',result['modules'],'edges',result['edge_count'],'cycles',len(result['cyclic_groups']),'MainWindow',len(result['mainwindow_methods']))
