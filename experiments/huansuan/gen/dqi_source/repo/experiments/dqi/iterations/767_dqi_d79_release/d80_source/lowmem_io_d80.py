"""Lossless native-path parsing of self-generated compressed intermediate text.

The inherited Python file-object adapter materializes compressed input in RAM.
Expand to an owned disk file first and give the same native parser its filename.
No gate, fit, seed, or source transformation is changed by this adapter.
"""
import ctypes,gc,hashlib,json,lzma,os,resource,time
from pathlib import Path
HERE=Path(__file__).resolve().parent

def install(lossless,record):
    def load_circuit(path,format='kmb'):
        import kickmix as km
        path=Path(path).resolve();assert path.is_relative_to(HERE/'work')
        target=path.with_name(path.name+'.uncompressed')
        assert not target.exists()
        start=time.monotonic();digest=hashlib.sha256();count=0
        with lzma.open(path,'rb') as a,target.open('xb') as b:
            while chunk:=a.read(1<<20):
                digest.update(chunk);count+=len(chunk);b.write(chunk)
        gc.collect()
        trim=getattr(ctypes.CDLL(None),'malloc_trim',None)
        if trim is not None:trim(0)
        circuit=km.Circuit.from_file(str(target),format=format)
        row=dict(event='native_path_lossless_load',input=str(path),disk_expansion=str(target),
                 raw_bytes=count,raw_sha256=digest.hexdigest(),format=format,pid=os.getpid(),
                 Q=circuit.num_qubits,peak_ram_gib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/2**20,
                 seconds=time.monotonic()-start)
        with Path(record).open('a') as f:f.write(json.dumps(row)+'\n')
        return circuit
    lossless.load_circuit=load_circuit
