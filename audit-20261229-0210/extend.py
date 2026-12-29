from pathlib import Path
p=Path(__file__).with_name('run.py')
s=p.read_text().replace(' target=int(k)*1024',''' if rep=='repo':
  import project,measure
  project.run(D,record,profile)
  print("tool",measure.test(tool=True,process=proc,logfile=folder/"tool"),flush=True)
  return
 target=int(k)*1024''').replace('  a=snap(proc.pid);','  wall=time.time_ns();a=snap(proc.pid);').replace('  row=dict(id=', '  row=dict(wall=wall,first=round(b[0]*1e9),last=round(z[0]*1e9),id=').replace('    record("configs.jsonl",dict(id=', '''    if rep in ("prof","off"):
        args[3]=str((D/"build/bin/llama-server").resolve())
        if rep=="prof":env["AUDIT_NS"]="1"
    if "tiny" in profile:args[args.index("-c")+1]="8192"
    if "small" in profile:
        args=args[:-4]
        args[args.index("-b")+1]="128"
        args[args.index("-ub")+1]="64"
    if "verbose" in profile:args+=["-lv","4"]
    record("configs.jsonl",dict(rep=rep,id=''')
p.write_text(s)
