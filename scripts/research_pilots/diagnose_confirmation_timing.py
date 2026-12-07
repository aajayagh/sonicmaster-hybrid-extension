"""Reuse the input/VAE-only diagnostics without changing gates or signals."""
from pathlib import Path
import diagnose_selection_timing as diagnostic
diagnostic.A=Path('D:/SonicMaster_Reproducing/artifacts/10_vrg_pilot/confirmation_analysis')
if __name__=='__main__':diagnostic.main()
