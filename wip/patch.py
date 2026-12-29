"""patch.py FILE : reads pairs from stdin as python list [(old, new), ...]; every old must occur exactly once; all or nothing"""
import sys, ast
p = sys.argv[1]; s = open(p, encoding='utf8').read(); pairs = ast.literal_eval(sys.stdin.read())
for a, b in pairs:
    assert s.count(a) == 1, (s.count(a), a[:90])
    s = s.replace(a, b)
open(p, 'w', encoding='utf8', newline='').write(s); print('patched', p, len(pairs))
