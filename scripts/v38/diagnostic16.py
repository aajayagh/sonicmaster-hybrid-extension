"""Attach diagnostics to a fresh CPU process without changing the registered worker."""
import ast


def diagnostic_wrapper(code):
    tree=ast.parse(code)
    call=tree.body[-1]
    suffix="runpy.run_module('scripts.v38.render16',run_name='__main__')"
    assert ast.get_source_segment(code,call)==suffix and code.endswith(suffix+'\n')
    guarded="""try:
    runpy.run_module('scripts.v38.render16',run_name='__main__')
except AssertionError as error:
    import hashlib
    trace=error.__traceback__
    while trace.tb_next:
        trace=trace.tb_next
    if trace.tb_frame.f_code.co_filename.endswith('scripts/v38/render16.py') and trace.tb_lineno==53:
        import torch
        snapshot=trace.tb_frame.f_locals
        slot=int(snapshot['j'])
        sid=snapshot['sid']
        observed=hashlib.sha256(snapshot['probe'].read_bytes()).hexdigest()
        expected=snapshot['prior'][sid]
        # Only the position and technical hashes are emitted on the private failure path.
        print('BASE_HASH',slot,observed,expected,torch.backends.cpu.get_cpu_capability(),
              torch.get_num_threads(),flush=True)
    raise
"""
    amended=code[:-len(suffix)-1]+guarded
    assert ast.dump(ast.parse(amended).body[-1].body[0])==ast.dump(call)
    compile(amended,'kernel.py','exec')
    return amended
