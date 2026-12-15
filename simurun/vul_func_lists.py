signature_lists = {
        'os_command': [
            "sink_hqbpillvul_execFile",
            'sink_hqbpillvul_exec',
            'sink_hqbpillvul_execSync',
            'sink_hqbpillvul_spawn',
            'sink_hqbpillvul_spawnSync',
            'sink_hqbpillvul_execa_shell',
            'sink_hqbpillvul_shelljs_exec'
            ],
        'os_command_strict': [
            'sink_hqbpillvul_exec',
            'sink_hqbpillvul_execSync',
            'sink_hqbpillvul_execa_shell',
            'sink_hqbpillvul_shelljs_exec'
            ],
        'xss': [
            'sink_hqbpillvul_http_write',
            'sink_hqbpillvul_http_setHeader'
            ],
        'proto_pollution': [
            'merge', 'extend', 'clone', 'parse'
            ],
        'code_exec': [
            'Function',
            'eval',
            # "sink_hqbpillvul_execFile",
            # 'sink_hqbpillvul_exec',
            # 'sink_hqbpillvul_execSync',
            'sink_hqbpillvul_eval'
            ],
        'nosql': [
            'sink_hqbpillvul_nosql'
            ],
        'sanitation': [
            'parseInt'
            ],
        'path_traversal': [
            'pipe',
            'sink_hqbpillvul_http_write'
            ]
}

# FAST_PT_ANY_SOURCE (plus.py): the path of an fs function is a path-traversal sink too
from . import plus as _plus
if _plus.PT_ANY_SOURCE:
    signature_lists['path_traversal'] = signature_lists['path_traversal'] + _plus.PT_SINKS

def get_all_sign_list():
    """
    return a list of all the signature functions
    """
    res = []
    for key in signature_lists:
        res += signature_lists[key]

    return res

