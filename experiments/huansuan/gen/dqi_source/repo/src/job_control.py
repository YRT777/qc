"""Bound CPU/GPU concurrency without serializing every numerical check.

Use one outer context in a new trial runner. The RAM estimate is host memory,
not VRAM. Jobs estimated at >=8 GiB share the legacy heavy-job lock, so they
can overlap each other while remaining exclusive with preserved older runners.
GPU jobs that declare vram_gib share the card; a GPU job without it holds the
card alone.
"""
from __future__ import annotations

from contextlib import ExitStack, contextmanager
import fcntl
import math
import os
from pathlib import Path
import subprocess
import time

from src.runtime import ROOT

_HELD_ENV = 'QC_JOB_SLOT_HELD'
_CORES_ENV = 'QC_JOB_CORES'
_LEGACY_SLOTS = 4


def _memory_gib(field):
    try:
        for line in Path('/proc/meminfo').read_text().splitlines():
            if line.startswith(field + ':'):
                return int(line.split()[1]) / 1024**2
    except OSError:
        pass
    return None


def _available_gib():
    return _memory_gib('MemAvailable')


def _gpu_memory_gib():
    """Return (total, used) GiB of GPU 0, or None without nvidia-smi."""
    # nvidia-smi takes about 36 s on a saturated card (2026-11-03).
    try:
        out = subprocess.run(
            ['nvidia-smi', '--query-gpu=memory.total,memory.used',
             '--format=csv,noheader,nounits'],
            capture_output=True, text=True, timeout=60, check=True).stdout
        total, used = (int(v) / 1024 for v in out.splitlines()[0].split(','))
    except (OSError, ValueError, IndexError, subprocess.SubprocessError):
        return None
    return total, used


def _gpu_available(attempts=5):
    # nvidia-smi fails transiently under load, so only repeated failure counts.
    for i in range(attempts):
        if _gpu_memory_gib() is not None:
            return True
        if i + 1 < attempts:
            time.sleep(1)
    return False


def _pause(deadline, label, interval=.2):
    remaining = None if deadline is None else deadline - time.monotonic()
    if remaining is not None and remaining <= 0:
        raise TimeoutError(f'Timed out waiting for {label}')
    time.sleep(interval if remaining is None else min(interval, remaining))


def _acquire(paths, label, deadline, stack, *, shared=False):
    waiting = False
    while True:
        for path in paths:
            stream = path.open('a')
            try:
                mode = fcntl.LOCK_SH if shared else fcntl.LOCK_EX
                fcntl.flock(stream, mode | fcntl.LOCK_NB)
            except BlockingIOError:
                stream.close()
            except BaseException:
                stream.close()
                raise
            else:
                stack.enter_context(stream)
                return
        if not waiting:
            print(f'Waiting for {label}', flush=True)
            waiting = True
        _pause(deadline, label)


def _reserve_units(cache, prefix, capacity, needed, label, deadline, stack, *, block=True,
                   spare=0):
    # Lock tokens reserve declared memory between cooperating new runners;
    # closing their descriptors also releases reservations after a crash.
    # `spare` more tokens must be free as well; they are released at once.
    while True:
        with ExitStack() as attempt:
            streams = []
            for i in range(capacity):
                stream = (cache / f'{prefix}-{i}.lock').open('a')
                try:
                    fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
                except BlockingIOError:
                    stream.close()
                    continue
                except BaseException:
                    stream.close()
                    raise
                attempt.enter_context(stream)
                streams.append(stream)
                if len(streams) == needed + spare:
                    for extra in streams[needed:]:
                        extra.close()
                    stack.enter_context(attempt.pop_all())
                    return True
        if not block:
            return False
        _pause(deadline, label)


def _reserve_cores(cache, cores, deadline, stack):
    # One token per core. An undeclared job takes a quarter of the machine, so
    # four of them still fit; each 'cpu-job' slot held by a runner started before
    # core tokens counts the same. A job asking for more than exists takes it all.
    capacity = max(1, len(os.sched_getaffinity(0)))
    share = max(1, capacity // _LEGACY_SLOTS)
    needed = min(capacity, share if cores is None else cores)
    waiting = False
    while True:
        legacy = _held_tokens(cache, 'cpu-job', _LEGACY_SLOTS)
        if _reserve_units(cache, 'core', capacity, needed, 'CPU cores', deadline, stack,
                          block=False, spare=share * legacy):
            return
        if not waiting:
            print(f'Waiting for {needed} CPU cores', flush=True)
            waiting = True
        _pause(deadline, f'{needed} CPU cores')


def _reserve_ram(cache, ram_gib, deadline, stack, *, block=True):
    total = _memory_gib('MemTotal')
    if total is None:
        _acquire([cache / 'ram-unknown.lock'], 'host RAM estimate', deadline, stack)
        return True
    capacity = max(1, math.floor(total - 3))
    needed = math.ceil(ram_gib)
    if needed > capacity:
        raise ValueError(f'RAM estimate exceeds the {capacity:g} GiB job budget')
    # Runners started before 1 GiB units hold 2 GiB 'ram-job' tokens. Those were
    # small jobs (each under 1 GiB RSS on 2026-11-03), so each held token counts
    # as 1 GiB; the free-memory check at admission covers the rest.
    legacy = _held_tokens(cache, 'ram-job', max(1, math.floor((total - 3) / 2)))
    return _reserve_units(cache, 'ram-gib', capacity, needed, 'reserved host RAM',
                          deadline, stack, block=block, spare=legacy)


def _held_tokens(cache, prefix, capacity):
    held = 0
    for i in range(capacity):
        path = cache / f'{prefix}-{i}.lock'
        if not path.exists():
            continue
        with path.open('a') as stream:
            try:
                fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                held += 1
    return held


def _reserve_vram(cache, vram_gib, deadline, stack, *, block=True):
    # 1 GiB tokens against the card less 1 GiB for the driver; the free-memory
    # check also covers processes that run outside this pool. A failed probe
    # while waiting is transient, so a non-blocking caller just retries.
    gpu = _gpu_memory_gib()
    if gpu is None:
        if not block:
            return False
        raise RuntimeError('nvidia-smi unavailable: omit vram_gib to take the GPU alone')
    capacity = max(1, math.floor(gpu[0] - 1))
    needed = math.ceil(vram_gib)
    if needed > capacity:
        raise ValueError(f'VRAM estimate exceeds the {capacity} GiB GPU budget')
    if not _reserve_units(cache, 'vram-job', capacity, needed, 'reserved GPU memory',
                          deadline, stack, block=block):
        return False
    waiting = False
    while True:
        gpu = _gpu_memory_gib()
        if gpu is not None and gpu[0] - gpu[1] >= vram_gib + .5:
            return True
        if not block:
            return False
        if not waiting:
            print(f'Waiting for {vram_gib:g} GiB free GPU memory', flush=True)
            waiting = True
        _pause(deadline, 'free GPU memory', 2.)


@contextmanager
def job_resources(kind, *, ram_gib, vram_gib=None, cores=None, timeout=None, root=ROOT):
    """Admit CPU jobs by declared cores and GPU jobs, with host-memory checks.

    A CPU job reserves `cores`, counting every process and thread it starts;
    QC_JOB_CORES declares the same for a driver that must not be edited. A job
    that declares neither reserves a quarter of the machine.

    A GPU job with vram_gib (conservative peak GPU memory) shares the card with
    other declared jobs while their reservations fit; without it the job waits
    for the card to be idle and then holds it alone.

    Declare a conservative peak host-RAM estimate. Large/unknown-memory work
    must declare >=8 GiB; do not nest this around a legacy main() that acquires
    heavy-job.lock again. Call its construction/check functions instead, or
    use the unmodified legacy runner alone. Existing numerical worker/thread
    settings and task algorithms are not changed by this context.

    CPU and GPU locks are independent. Declared RAM is reserved in 1 GiB units
    against host capacity less 3 GiB. A separate free-memory check also accounts
    for external processes at admission. Estimates are not hard memory limits;
    preserved legacy runners do not participate in the reservation pool.
    """
    if kind not in ('cpu', 'gpu'):
        raise ValueError('kind must be cpu or gpu')
    if not math.isfinite(ram_gib) or ram_gib <= 0:
        raise ValueError('ram_gib must be a positive finite host-memory estimate')
    if timeout is not None and (not math.isfinite(timeout) or timeout < 0):
        raise ValueError('timeout must be nonnegative and finite, or None')
    if vram_gib is not None and (kind != 'gpu' or not math.isfinite(vram_gib)
                                 or vram_gib <= 0):
        raise ValueError('vram_gib must be a positive finite estimate for a gpu job')
    if cores is None and kind == 'cpu' and os.environ.get(_CORES_ENV):
        cores = int(os.environ[_CORES_ENV])
    if cores is not None and (kind != 'cpu' or cores != int(cores) or cores < 1):
        raise ValueError('cores must be a positive whole number for a cpu job')
    # A runner already admitted for this kind (in this process or a parent)
    # reuses its slot; asking for a second one deadlocks when slots are full.
    if os.environ.get(_HELD_ENV) == kind:
        yield
        return
    cache = Path(root) / '.cache'
    cache.mkdir(parents=True, exist_ok=True)
    deadline = None if timeout is None else time.monotonic() + timeout
    if vram_gib is not None and not _gpu_available():
        raise RuntimeError('nvidia-smi unavailable: omit vram_gib to take the GPU alone')
    with ExitStack() as stack:
        if ram_gib >= 8:
            _acquire([cache / 'heavy-job.lock'], 'legacy large-RAM job', deadline,
                     stack, shared=True)
        # Cores or a slot are kept only together with memory, so a job waiting
        # for RAM or GPU memory does not sit on what another job could use.
        waiting = False
        while True:
            with ExitStack() as attempt:
                if kind == 'cpu':
                    _reserve_cores(cache, cores, deadline, attempt)
                else:
                    _acquire([cache / 'gpu-job.lock'], 'GPU job slot', deadline, attempt,
                             shared=vram_gib is not None)
                if ((vram_gib is None
                     or _reserve_vram(cache, vram_gib, deadline, attempt, block=False))
                        and _reserve_ram(cache, ram_gib, deadline, attempt, block=False)
                        and ((available := _available_gib()) is None
                             or available >= ram_gib + 3)):
                    stack.enter_context(attempt.pop_all())
                    break
            if not waiting:
                gpu_note = f' and {vram_gib:g} GiB GPU memory' if vram_gib else ''
                print(f'Waiting for {ram_gib:g} GiB host RAM plus 3 GiB headroom{gpu_note}',
                      flush=True)
                waiting = True
            _pause(deadline, 'host and GPU memory', 2.)
        previous = os.environ.get(_HELD_ENV)
        os.environ[_HELD_ENV] = kind
        try:
            yield
        finally:
            if previous is None:
                os.environ.pop(_HELD_ENV, None)
            else:
                os.environ[_HELD_ENV] = previous
