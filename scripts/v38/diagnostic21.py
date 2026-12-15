"""Add a failure-only hardware diagnostic around the unchanged private R21 entry point."""
import ast


def wrap(code):
    call = "runpy.run_module('scripts.v38.render21',run_name='__main__')"
    assert code.endswith(call+'\n')
    body = ast.parse(code).body
    assert ast.get_source_segment(code,body[-1]) == call
    extra = """try:
    runpy.run_module('scripts.v38.render21',run_name='__main__')
except ValueError as error:
    if str(error) == 'Paired export changed before scoring':
        import hashlib
        import torch
        import soundfile as sf
        trace=error.__traceback__
        while trace.tb_next:
            trace=trace.tb_next
        if trace.tb_frame.f_code.co_filename.endswith('scripts/v38/render21.py') and trace.tb_lineno==62:
            current=trace.tb_frame.f_locals
            # No sample names or waveform values. The original handler emits the two file hashes.
            print('BASE_ENV',torch.backends.cpu.get_cpu_capability(),torch.get_num_threads(),
                  torch.get_num_interop_threads(),sf.__libsndfile_version__,flush=True)
            print('BASE_ARRAY',int(current['j']),
                  *(hashlib.sha256(current[key].tobytes()).hexdigest() for key in ('raw','base','paired')),
                  flush=True)
    raise
"""
    wrapped = code[:-len(call)-1]+extra
    amended = ast.parse(wrapped).body
    assert len(amended)==len(body) and isinstance(amended[-1],ast.Try)
    assert [ast.dump(x) for x in amended[:-1]+amended[-1].body] == [ast.dump(x) for x in body]
    compile(wrapped,'kernel.py','exec')
    return wrapped
