"""Derive an explicitly measured low-memory I/O driver without circuit edits."""
from pathlib import Path
HERE=Path(__file__).resolve().parent
s=(HERE/'source_child_d80.py').read_text()
anchor="sys.argv = [str(path), config]"
assert s.count(anchor)==1
s=s.replace(anchor,"""# Install only after the pinned loader is imported in the executed source.
io_anchor='spec.loader.exec_module(lossless)'
assert source.count(io_anchor)==1
source=source.replace(io_anchor,io_anchor+"\\nfrom lowmem_io_d80 import install as install_d80_io\\ninstall_d80_io(lossless,out/'lowmem_io.jsonl')")
"""+anchor)
(HERE/'source_child_lowmem_d80.py').write_text(s)
s=(HERE/'build_d80.py').read_text()
s=s.replace("str(HERE / 'source_child_d80.py')","str(HERE / 'source_child_lowmem_d80.py')")
s=s.replace("MKL_NUM_THREADS='1', NUMEXPR_NUM_THREADS='1',", "MKL_NUM_THREADS='1', NUMEXPR_NUM_THREADS='1', MALLOC_ARENA_MAX='1',")
first=s.index('    # Matching measured peaks:')
last=s.index("                   comparator=",first)
s=s[:first]+"""    # Source-generated 612,003,883-byte native-path calibration exceeds the
    # comparator's 588,196,845-byte initial binary. Add measured source-module
    # residency (fixed component peak) before applying the required 50% margin.
    ram_gib = 1.95
    receipt = dict(name=name, mode=mode, cores=2, ram_gib=ram_gib,
                   io_mode='native_path_loader_v1',
                   ram_basis='matching complete trial005 maximum observed source/endpoint peak1.2799720764160156 GiB, rounded upward to1.30 GiB, times1.5 =1.95 GiB; controller adds3 GiB headroom',
"""+s[last:]
(HERE/'build_lowmem_d80.py').write_text(s)
