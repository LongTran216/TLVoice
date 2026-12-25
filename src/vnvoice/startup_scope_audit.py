"""Static check for unresolved global references in the GUI, including nested callbacks.
Not a replacement for constructing Qt widgets or checking local assignment order.
"""
import builtins
import symtable


def unresolved_globals(source, filename='main.py'):
    root = symtable.symtable(source, filename, 'exec')
    known = {s.get_name() for s in root.get_symbols()
             if s.is_assigned() or s.is_imported() or s.is_namespace()}
    known.update(dir(builtins))
    known.update(('__file__', '__name__', '__package__', '__annotations__', '__spec__', '__loader__', '__cached__', '__builtins__'))
    def walk(scope, prefix):
        for symbol in scope.get_symbols():
            if symbol.is_global() and symbol.is_referenced() and symbol.get_name() not in known:
                yield (prefix, scope.get_lineno(), symbol.get_name())
        for child in scope.get_children():
            yield from walk(child, prefix + '.' + child.get_name())
    return sorted(set(walk(root, 'module')))
