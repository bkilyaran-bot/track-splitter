"""Recover app.py from compiled .pyc bytecode"""
import dis, marshal, struct, sys

pyc_file = r'__pycache__\app.cpython-314.pyc'

# Try to decompile using uncompyle6 or decompile3 if available
try:
    import decompile
    print("decompile available")
except ImportError:
    pass

# Use marshal to read bytecode and try to extract source via dis
try:
    with open(pyc_file, 'rb') as f:
        magic = f.read(16)  # header (magic + flags + timestamp + size)
        code = marshal.loads(f.read())

    # Get all string constants (these include source-like info)
    def get_consts(code_obj, depth=0):
        results = []
        for const in code_obj.co_consts:
            if isinstance(const, str) and len(const) > 20:
                results.append(('  '*depth, const[:200]))
            elif hasattr(const, 'co_consts'):
                results.extend(get_consts(const, depth+1))
        return results

    print("Code object name:", code.co_filename)
    print("Constants sample:")
    for indent, c in get_consts(code)[:20]:
        print(f"{indent}{repr(c[:80])}")

except Exception as e:
    print("Error:", e)

# Try using py_compile / importlib approach
print("\n--- Trying to get source via co_filename ---")
try:
    with open(pyc_file, 'rb') as f:
        f.read(16)
        code = marshal.loads(f.read())
    print("co_filename:", code.co_filename)
    print("co_name:", code.co_name)
    print("First few names:", code.co_names[:20])

    # Get all function names defined
    def get_funcs(code_obj, path=""):
        funcs = []
        for const in code_obj.co_consts:
            if hasattr(const, 'co_name') and const.co_name != '<lambda>':
                fname = f"{path}/{const.co_name}" if path else const.co_name
                funcs.append(fname)
                funcs.extend(get_funcs(const, fname))
        return funcs

    print("\nFunctions defined:")
    for f in get_funcs(code):
        print(" ", f)
except Exception as e:
    print("Error:", e)
