"""A whole-clip decision between frozen corrections. No scores, tags or IDs are inputs."""
import numpy as np

MEDIAN='n100k5'
INTERVAL='h100k5'
CANDIDATE='rise28'
REVERSE='reverse28'


def choose(change_db):
    """True selects the median. change_db is method08.measure(X, original_teacher)[2]."""
    shift=np.asarray(change_db,dtype=np.float64)
    if shift.ndim!=1 or not shift.size or not np.isfinite(shift).all():
        raise ValueError('Expected one finite modulation difference per clip')
    rise=shift>0.
    return {CANDIDATE:rise,REVERSE:~rise}


def constructed():
    tiny=np.finfo(np.float64).eps
    data=np.array([-2.,-.0,0.,2.,-tiny,tiny],dtype=float)
    flags=choose(data)
    assert flags[CANDIDATE].tolist()==[False,False,False,True,False,True]
    for key,mask in flags.items():
        assert mask.dtype==np.bool_ and np.array_equal(choose(data[::-1])[key],mask[::-1])
        assert np.array_equal(np.r_[choose(data[:2])[key],choose(data[2:])[key]],mask)
    assert np.all(flags[CANDIDATE]!=flags[REVERSE])
    for bad in ([],[np.nan],[np.inf],[[2.]],.5):
        try:
            choose(bad)
        except ValueError:
            continue
        raise AssertionError('Malformed cue accepted')
    return True
