# Author: KEYUR SHAILESHKUMAR PATEL (ORCID 0009-0008-5261-043X)
# License: MIT · Part of "The Monoculture Alarm"
"""False-positive rate and power of the DiD on simulated corpora (current config).
Usage: PYTHONPATH=src python scripts/check_false_positives.py out.json"""
import copy, sys, json, numpy as np
sys.path.insert(0, str(__import__('pathlib').Path(__file__).resolve().parents[1] / 'src'))
from monoculture.config import load_config
from monoculture import validate
base=load_config(); base['diversity']['n_bootstrap']=10; base['did']['wild_bootstrap_reps']=199
out={}
for eff,seeds in [(0.0,range(1,21)),(0.3,range(1,7))]:
    pw,pc,b=[],[],[]
    for seed in seeds:
        c=copy.deepcopy(base); _,r=validate._one(c,eff,seed=seed,boot=True,n_fields=10)
        pw.append(r['p_wild']); pc.append(r['p_cluster']); b.append(r['beta_sd'])
    out[eff]={'n':len(pw),'reject_p_wild':float(np.mean(np.array(pw)<.05)),'reject_p_cluster':float(np.mean(np.array(pc)<.05)),'mean_beta':float(np.mean(b)),'n_clusters':r['n_clusters'],'n_cells':r['n_cells']}
    print(eff,out[eff],flush=True)
json.dump(out,open(sys.argv[1],'w'),indent=1)
