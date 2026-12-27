# Hephaestus slag fits on Sol

One array job, one task per line of `jobs.txt`, 16 cores each:
- **Stage B, the CaO liquid:** each of the four lime edges (CaO-SiO2, CaO-Al2O3, CaO-MgO and CaO-FeO)
  is refitted at five CaO fusion enthalpies, 79.5 to 56.7 kJ. That's 20 fits. Each value has its
  own copy of the code under `trees/`.
- **Stage A, the FeO liquid:** FeO-Al2O3, Fe-O and FeO-MgO-SiO2 are refitted on the corrected FeO
  liquid. That's 3 fits.

The rule is in `trees/h795/data/slag5/ENDMEMBER_RULE.md`. Only two folders go on Sol: this package
and `hephaestus-slag-sol-results` beside it. Every fit writes its output there.

## 1. Upload (Windows PowerShell, or OnDemand into /scratch/ASURITE/)

Replace the whole folder.
```powershell
scp -r "C:\Users\busta\Downloads\hephaestus-slag-sol" ASURITE@login.sol.rc.asu.edu:/scratch/ASURITE/
```

## 2. Setup and submit (Sol login node, one command)

```bash
cd /scratch/$USER/hephaestus-slag-sol && bash setup.sh && bash submit.sh && squeue -u $USER
```
It should end with `SETUP DONE, 23 jobs`, a job number, and the array in the queue. A finished
job is skipped if you submit again.

## 3. Results

When the array has left `squeue`:
```bash
grep -h "STATUS" /scratch/$USER/hephaestus-slag-sol-results/logs/*.log | sort | uniq -c | tail -3; ls /scratch/$USER/hephaestus-slag-sol-results/*.DONE | wc -l
```
Then download the whole `hephaestus-slag-sol-results` folder. The fit outputs are the `.out`
files in it.
