"""Verify a complete R29 or R31 output block independently of policy routing."""
from pathlib import Path

from .panel_join import digest, payload_hash, require


def schema(panel, signature, fields, dtype):
    require(Path('/kaggle/working').is_dir(), 'private worker only')
    require(signature == panel.signature, 'foreign assignment')
    require(type(fields) is list and fields and all(type(k) is str and k for k in fields)
            and len(set(fields)) == len(fields), 'unique fields')
    require(dtype in ('<f4','<f8'), 'little endian floating block')
    return digest([signature, panel.arms, panel.direct, panel.order, fields, dtype])


def column_hash(arm, keys, values, layout, roster):
    """Bind at export. Keep this hash independent of the array transport."""
    return payload_hash(arm, keys, values, roster, layout)


class VerifiedOutputs:
    """Only expose lookups after every column matches a separately supplied receipt."""
    def __init__(self, panel, signature, roster, fields, dtype, columns, expected, manifest):
        layout = schema(panel, signature, fields, dtype)
        require(digest([layout, roster, expected]) == manifest, 'wrong manifest')
        require(set(expected) == set(columns) == set(panel.direct), 'coverage')
        rows = {}
        for arm in panel.direct:
            keys, values = columns[arm]
            require(type(keys) is list and len(keys) == len(panel.order)
                    and set(keys) == set(panel.order), 'incomplete key set')
            require(column_hash(arm, keys, values, layout, roster) == expected[arm], 'payload changed')
            require(values.shape[1] == len(fields) and values.dtype.str == dtype, 'shape or precision')
            position = {name:i for i,name in enumerate(keys)}
            # Advanced indexing owns a copy. Later mutations of the transport cannot change it.
            values = values[[position[key] for key in panel.order]]
            values.flags.writeable = False
            rows[arm] = values
        self._rows = rows
        self._endpoints = {arm:panel.endpoints(arm, signature) for arm in panel.arms}
        self._manifest = manifest

    def resolve(self, arm, manifest):
        require(manifest == self._manifest and arm in self._endpoints, 'lookup binding')
        import numpy as np
        result = np.stack([self._rows[target][i] for i,target in enumerate(self._endpoints[arm])])
        result.flags.writeable = False
        return result
