"""Check biquad gradients, identity, stability and exact rendering agreement."""
import numpy as np
import torch
from scipy.signal import freqz

from guided_parametric_eq import design, render, response_db

torch.set_num_threads(1)
rate = 44100
grid = torch.from_numpy(np.geomspace(30, 18000, 200))
center = torch.tensor([320., 2200.], dtype=torch.float64)
q = torch.tensor([1., 2.], dtype=torch.float64)
gain = torch.tensor([4., -6.], dtype=torch.float64)
level = torch.tensor(0., dtype=torch.float64)
values = (center,q,gain,level)
impulse = np.zeros((rate,2))
impulse[0] = 1
y, info = render(impulse, values, rate)
_, h = freqz(y[:,0], worN=grid.numpy(), fs=rate)
curve = response_db(values,grid,rate).numpy()
np.testing.assert_allclose(curve,20*np.log10(abs(h)),atol=1e-5)
identity, _ = render(impulse,(center,q,torch.zeros_like(gain),level),rate)
np.testing.assert_array_equal(identity,impulse)
def f(g):
    return response_db((center,q,g,level),grid,rate)
delta = torch.tensor([1e-4,0.],dtype=torch.float64)
finite = ((f(gain+delta)-f(gain-delta))/(2e-4)).numpy()
auto = torch.func.jacfwd(f)(gain).numpy()[:,0]
np.testing.assert_allclose(auto,finite,atol=1e-6)
for x, target in ((impulse,y),(impulse,np.zeros_like(impulse)),(np.zeros_like(impulse),impulse)):
    for params,cost,_ in design(x,target,rate).values():
        filtered, info = render(x,params,rate)
        assert np.isfinite(cost) and np.isfinite(filtered).all()
        assert filtered.shape == x.shape and info["max_abs_response_db"] <= 18
print("PASS: identity, response parity, gradient finite differences, cap, silent and cut cases")

