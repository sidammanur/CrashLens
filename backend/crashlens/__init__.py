# Pin the x86 CPU code paths before anything imports cv2, numpy or torch (see crashlens/cpu.py).
from crashlens import cpu as _cpu

_cpu.pin()
