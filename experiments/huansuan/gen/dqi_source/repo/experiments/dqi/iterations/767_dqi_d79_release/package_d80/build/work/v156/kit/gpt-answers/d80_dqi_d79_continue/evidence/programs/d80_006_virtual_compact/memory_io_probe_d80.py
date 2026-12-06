"""Source-generated lossless I/O calibration; never a DQI candidate or build input.

Repeated CX pairs give an identity circuit. Their output is used only to price
memory of the native builder, native path parser, and compressed-object parser.
Every stage runs in a fresh subprocess with its own recorded peak RSS.
"""
import gc,hashlib,json,lzma,os,resource,shutil,subprocess,sys,time
from pathlib import Path
HERE=Path(__file__).resolve().parent;KIT=HERE.parents[1]
sys.path.insert(0,str(KIT));sys.path.insert(0,str(KIT/'host_provided/kickmix'))

def sha(p):
    with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def child(stage,work,count):
    import kickmix as km
    start=time.monotonic();marks={}
    def mark(label):marks[label]=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/2**20
    raw=work/'synthetic.kmx';compressed=work/'synthetic.kmx.xz'
    if stage=='emit':
        b=km.CircuitBuilder();reg=b.create_quantum_register(890,'calibration')
        # Highest data indices match the DQI parser's word lengths.
        size=20000;assert count%size==0 and count%2==0
        targets=km.array([reg[-1]]*size)
        for _ in range(count//size):b.cx(reg[-2],targets)
        mark('builder');c=b.finish_circuit();mark('finish');del b;gc.collect()
        c.to_file(str(raw),format='kmx');c.to_file(str(work/'original.kmb'),format='kmb')
        mark('serialize');del c;gc.collect()
        with raw.open('rb') as a,lzma.open(compressed,'wb',preset=1) as z:shutil.copyfileobj(a,z,1<<20)
        result={'raw_sha256':sha(raw),'kmb_sha256':sha(work/'original.kmb'),'kmx_bytes':raw.stat().st_size,'kmb_bytes':(work/'original.kmb').stat().st_size}
    else:
        if stage=='read_path':c=km.Circuit.from_file(str(raw),format='kmx')
        elif stage=='read_object':
            with lzma.open(compressed,'rb') as f:c=km.Circuit.from_file(f,format='kmx')
        else:raise ValueError(stage)
        mark('load');c.to_file(str(work/(stage+'.kmb')),format='kmb');mark('serialize')
        result={'roundtrip_sha256':sha(work/(stage+'.kmb')),'Q':c.num_qubits,'T_static':c.operation_statistics().num_toffoli_like}
        assert result['roundtrip_sha256']==sha(work/'original.kmb')
    result.update(stage=stage,operations=count,peak_ram_gib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/2**20,marks=marks,seconds=time.monotonic()-start,pid=os.getpid())
    (work/(stage+'.json')).write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result),flush=True)

def main():
    if sys.argv[1]=='child':return child(sys.argv[2],Path(sys.argv[3]),int(sys.argv[4]))
    from src.job_control import job_resources
    name,count,ram,stages=sys.argv[1:];count=int(count);ram=float(ram)
    assert name.replace('_','').isalnum()
    work=HERE/'work/memory'/name;work.mkdir(parents=True,exist_ok=False)
    plan=dict(name=name,operations=count,ram_gib=ram,cores=1,stages=stages.split(','),purpose='synthetic source-only lossless I/O memory comparison; not a DQI circuit')
    (work/'plan.json').write_text(json.dumps(plan,indent=2)+'\n')
    with job_resources('cpu',ram_gib=ram,cores=1,timeout=120,root=KIT):
        for stage in plan['stages']:
            argv=[sys.executable,'-B',__file__,'child',stage,str(work),str(count)]
            env=dict(os.environ,OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',MALLOC_ARENA_MAX='1')
            proc=subprocess.Popen(argv,env=env)
            with (work/'launch.jsonl').open('a') as f:f.write(json.dumps(dict(stage=stage,pid=proc.pid,argv=argv))+'\n')
            code=proc.wait()
            if code:raise SystemExit(code)

if __name__=='__main__':main()
