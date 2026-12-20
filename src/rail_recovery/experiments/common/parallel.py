"""Run independent jobs on a process pool whose workers are pinned to fast cores.

Purpose:
    Timing-based experiments are only fair if every run gets the same kind
    of CPU core. On hybrid CPUs (performance + efficiency cores) each worker
    pins itself to one logical CPU of a distinct performance core, so no
    run lands on a slow core and no two workers share a core (design:
    Compute). Asking for more workers than there are fast cores pins one
    worker per physical core of any kind (faster but noisier timing).
    Pinning uses ``SetProcessAffinityMask`` on Windows and
    ``os.sched_setaffinity`` on Linux, and is skipped elsewhere.

Inputs:
    A picklable function, a list of argument tuples, a worker count and an
    optional explicit list of logical CPU ids.

Outputs:
    The function's results in completion order, with a progress callback.

Example:
    >>> for result in run_jobs(square, [(2,), (3,)], workers=2):
    ...     print(result)
"""

from __future__ import annotations

import ctypes
import logging
import multiprocessing as mp
import os
import sys
from collections.abc import Callable, Iterable, Iterator, Sequence
from concurrent.futures import ProcessPoolExecutor, as_completed
from typing import Any, TypeVar

LOGGER = logging.getLogger(__name__)
T = TypeVar("T")

_RELATION_PROCESSOR_CORE = 0
IS_WINDOWS = sys.platform.startswith("win")


def performance_cpus() -> list[int]:
    """One logical CPU id per core of the fastest efficiency class (Windows only).

    Returns an empty list when the information is unavailable.
    """
    cores = _physical_cores()
    if not cores:
        return []
    fastest = max(efficiency for efficiency, _ in cores)
    return sorted(cpu for efficiency, cpu in cores if efficiency == fastest)


def all_core_cpus() -> list[int]:
    """One logical CPU id per physical core of any kind, fastest cores first."""
    return [cpu for _, cpu in sorted(_physical_cores(), key=lambda core: (-core[0], core[1]))]


def _physical_cores() -> list[tuple[int, int]]:
    """``(efficiency class, lowest logical CPU)`` per physical core (Windows only)."""
    if not IS_WINDOWS:
        return []
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)  # type: ignore[attr-defined,unused-ignore]
    size = ctypes.c_uint32(0)
    kernel32.GetLogicalProcessorInformationEx(_RELATION_PROCESSOR_CORE, None, ctypes.byref(size))
    buffer = ctypes.create_string_buffer(size.value)
    if not kernel32.GetLogicalProcessorInformationEx(
        _RELATION_PROCESSOR_CORE, buffer, ctypes.byref(size)
    ):
        return []
    raw, offset, cores = buffer.raw, 0, []
    while offset < size.value:
        record_size = int.from_bytes(raw[offset + 4 : offset + 8], "little")
        efficiency = raw[offset + 9]
        group = int.from_bytes(raw[offset + 40 : offset + 42], "little")
        mask = int.from_bytes(raw[offset + 32 : offset + 40], "little")
        if group == 0 and mask:
            lowest = (mask & -mask).bit_length() - 1
            cores.append((efficiency, lowest))
        offset += record_size
    return cores


def pin_current_process(cpu: int) -> bool:
    """Restrict this process to logical CPU ``cpu``; returns whether it worked."""
    try:
        if IS_WINDOWS:
            kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)  # type: ignore[attr-defined,unused-ignore]
            kernel32.GetCurrentProcess.restype = ctypes.c_void_p
            handle = kernel32.GetCurrentProcess()
            return bool(kernel32.SetProcessAffinityMask(ctypes.c_void_p(handle), 1 << cpu))
        setter = getattr(os, "sched_setaffinity", None)
        if setter is not None:
            setter(0, {cpu})
            return True
    except OSError:
        return False
    return False


def _pin_from_queue(cpus: Any) -> None:
    cpu = cpus.get()
    if cpu is not None and not pin_current_process(cpu):
        LOGGER.warning("Could not pin worker %d to CPU %d", os.getpid(), cpu)


def choose_cpus(workers: int, cpus: Sequence[int] | None = None) -> list[int | None]:
    """CPU id for each worker, or ``None`` (unpinned) when not enough are known."""
    available = list(cpus) if cpus is not None else performance_cpus()
    if cpus is None and len(available) < workers:
        LOGGER.warning("More workers than fast cores: pinning one worker per core of any kind")
        available = all_core_cpus()
    if len(available) < workers:
        if available:
            LOGGER.warning(
                "Only %d fast cores for %d workers; running unpinned", len(available), workers
            )
        return [None] * workers
    return list(available[:workers])


def run_jobs(
    function: Callable[..., T],
    jobs: Iterable[tuple[Any, ...]],
    workers: int = 1,
    cpus: Sequence[int] | None = None,
    progress: Callable[[int, int, T], None] | None = None,
) -> Iterator[T]:
    """Yield ``function(*job)`` for every job; in-process when ``workers == 1``."""
    job_list = list(jobs)
    total = len(job_list)
    if workers == 1:
        for done, job in enumerate(job_list, start=1):
            result = function(*job)
            if progress:
                progress(done, total, result)
            yield result
        return
    context = mp.get_context("spawn")
    queue = context.Manager().Queue()
    for cpu in choose_cpus(workers, cpus):
        queue.put(cpu)
    with ProcessPoolExecutor(
        max_workers=workers, mp_context=context, initializer=_pin_from_queue, initargs=(queue,)
    ) as pool:
        futures = [pool.submit(function, *job) for job in job_list]
        for done, future in enumerate(as_completed(futures), start=1):
            result = future.result()
            if progress:
                progress(done, total, result)
            yield result
