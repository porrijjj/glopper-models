"""Keep the computer usable while a tool runs: below normal priority, and on a third of its processors, at most 4.

Each tool imports this before anything else, because the math library under NumPy reads its limit once, when it loads. What already holds
the tool back more stays as it is, and what the system does not allow is left out. Manifold starts a thread for each processor it may use, and
a Mac can't keep a program to some of them, so there Manifold only gets the lower priority.
"""
import os
import sys
from contextlib import suppress

MOST = 4  # drawing, the slowest work, never has more threads than this


def share(allowed, count):
    """Which of the allowed processors of a computer with this many to use. Every other one, since neighbors are often two halves of one core,
    from the last one down, because the first ones are the busiest."""
    if len(allowed) < count and len(allowed) <= MOST:  # something else holds the tool back already
        return allowed
    return sorted((allowed[::-2] + allowed[-2::-2])[:max(1, min(MOST, count // 3))])


def hold_back_windows(count):
    import ctypes
    windows, number = ctypes.WinDLL("kernel32"), ctypes.c_size_t
    windows.GetCurrentProcess.restype = ctypes.c_void_p
    me, own, every = ctypes.c_void_p(windows.GetCurrentProcess()), number(), number()
    if windows.GetPriorityClass(me) not in (0x40, 0x4000):  # idle, and below normal
        windows.SetPriorityClass(me, 0x4000)
    if not windows.GetProcessAffinityMask(me, ctypes.byref(own), ctypes.byref(every)) or not own.value:  # it may use several groups of 64
        return share(list(range(count)), count)
    mine = share([i for i in range(64) if own.value >> i & 1], count)
    windows.SetProcessAffinityMask(me, number(sum(1 << i for i in mine)))
    return mine


def hold_back_others(count):
    mine = share(list(range(count)), count)
    with suppress(OSError):  # some containers allow none of this
        if (now := os.nice(0)) < 10:
            os.nice(10 - now)
    with suppress(OSError, AttributeError):  # a Mac has no such function
        mine = share(sorted(os.sched_getaffinity(0)), count)
        os.sched_setaffinity(0, mine)
    return mine


for library in ("OPENBLAS_NUM_THREADS", "VECLIB_MAXIMUM_THREADS"):  # the second is for Macs
    os.environ[library] = "1"  # whatever it was: `THREADS` of the tools' own threads each use it, and another number rounds the last digits differently
THREADS = len((hold_back_windows if sys.platform == "win32" else hold_back_others)(os.cpu_count() or 1))  # how many threads a tool may start
