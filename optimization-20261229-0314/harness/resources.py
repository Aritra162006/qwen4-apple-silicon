"""macOS <sys/resource.h>, RUSAGE_INFO_V2. Counters in bytes."""

import ctypes as c
import sys


def counters(pid):
    if sys.platform != "darwin":
        return None
    fn = c.CDLL("/usr/lib/libproc.dylib").proc_pid_rusage
    fn.argtypes = [c.c_int, c.c_int, c.c_void_p]
    fn.restype = c.c_int
    buf = (c.c_uint64 * 20)()
    if fn(pid, 2, c.byref(buf)):
        return None
    return int(buf[9]), int(buf[18]), int(buf[19])
