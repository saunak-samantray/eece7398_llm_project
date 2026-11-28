#!/usr/bin/env python3
"""Screen SGAnalog candidates, not electrical qualification. No faults are created."""
import hashlib,json,os,pathlib,re,resource,subprocess,tempfile,time
P=pathlib.Path('/home/saunak/Coursework/EECE7398/circuit-debugging-project')
UP=P/'sganalog-upstream'; PDK=P/'setup-2026-11-22/opensource-analog-circuits/sky130_pdk'
OUT=pathlib.Path(__file__).resolve().parent/'screening-output'; OUT.mkdir(exist_ok=True)
CASES=[('filter22M','devinatkin__tt07-dual-oscillator','xschem/filter22M_TB.sch'),('opamp_1','devinatkin__tt07-dual-oscillator','xschem/opamp_1_tb.sch'),('diff_amp','KolosKoblasz__tt07-mixer','xschem/diff_amp_tb.sch'),('ota_n','mattvenn__ttsky25b-minimosbius','xschem/tb_ota_n_loopgain.sch'),('nauta_ota','nurirfansyah__ttsky25a-irfansyah-nauta','xsch/nauta_ota_tb.sch'),('mirror_n','mattvenn__ttsky25b-minimosbius','xschem/tb_mirror_n.sch'),('mirror_p','mattvenn__ttsky25b-minimosbius','xschem/tb_mirror_p.sch'),('ibias_10nA','jonoboderbonobo__tt10-uR-IPs','xschem/T2/biasGen/A_tt10_10nA/ibias_10nA__tran_tb.sch')]
def limit(): resource.setrlimit(resource.RLIMIT_FSIZE,(100*1024*1024,100*1024*1024))
def digest(b):return hashlib.sha256(b).hexdigest()
def main():
 data=json.loads((UP/'data/sim_ui_tasks.json').read_text()); rows=[]
 for name,repo,tb in CASES:
  match=[x for x in data if x['repo']==repo and x['tb_sch']==tb]; assert len(match)==1
  item=match[0]; part=repo+'__'+tb.removesuffix('.sch').replace('/','__'); source=UP/'circuits'/part/(pathlib.Path(tb).stem+'.cir'); original=source.read_bytes()
  text=original.decode('utf-8'); old='/foss/pdks/sky130A/'; count=text.count(old); adapted=text.replace(old,str(PDK)+'/')
  result={'name':name,'source_repo':item['url'],'source_commit':item['commit'],'dut_sch':item['dut_sch'],'tb_sch':tb,'sganalog_deck':str(source.relative_to(UP)),'original_sha256':digest(original),'local_deck_sha256':digest(adapted.encode()),'pdk_path_replacements':count,'upstream_specs':item['specs'],'electrical_qualification':'NOT EVALUATED','simulator':'Ubuntu ngspice 42+ds-3build1','pdk_equivalence':'unverified'}
  start=time.monotonic()
  with tempfile.TemporaryDirectory(prefix='eece-screen-') as tmp:
   path=pathlib.Path(tmp); (path/'deck.cir').write_text(adapted)
   try:
    proc=subprocess.run(['/usr/bin/ngspice','-b','deck.cir'],cwd=path,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,errors='replace',timeout=45,preexec_fn=limit,env={**os.environ,'DISPLAY':''})
    log=proc.stdout; result['exit_code']=proc.returncode; result['timeout']=False
   except subprocess.TimeoutExpired as e:
    log=(e.stdout or b'').decode(errors='replace') if isinstance(e.stdout,bytes) else (e.stdout or ''); result['exit_code']=None; result['timeout']=True
   result['seconds']=round(time.monotonic()-start,2); result['raw_files']=[{'name':p.name,'bytes':p.stat().st_size} for p in path.glob('*.raw')]; result['data_rows']=[int(x) for x in re.findall(r'No\. of Data Rows\s*:\s*(\d+)',log,re.I)]; result['diagnostics']=[line[:350] for line in log.splitlines() if re.search(r'\b(error|warning|fatal|failed)\b',line,re.I)][:50]
   result['screen_status']='clean_exit' if result['exit_code']==0 and not result['diagnostics'] and result['data_rows'] else 'needs_investigation'
   (OUT/(name+'.log')).write_text(log)
  rows.append(result); print(name,result['screen_status'],'rows',result['data_rows'],'warnings',len(result['diagnostics']),flush=True)
 (OUT/'screening.json').write_text(json.dumps({'upstream_revision':'ebd7e694b79cbe8475c42bd41cf4620c5d537a0f','qualification_notice':'Simulation screen only; no electrical limits, corner tests, qualification, fault generation, or grading.','cases':rows},indent=2)+'\n')
if __name__=='__main__':main()
