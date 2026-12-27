/* The calculation half of the calculator: the engine bindings and the functions that build
 * solver inputs and binary phase-diagram columns. Shared by the page (index.html) and the
 * diagram workers (calc_worker.js), so both run the same code. Nothing here touches the page;
 * the functions read the globals api, db, phase and pdVary, which each side declares. */

function makeApi(M){
  const api = {
    // Marshal the .dat text through the HEAP, not cwrap's default 'string' (which copies onto the
    // WASM stack). A large file as a stack copy overflows the small stack -> "memory access out of
    // bounds" kills the whole module. The heap grows (ALLOW_MEMORY_GROWTH), so any size is safe.
    read:   txt => { const n=M.lengthBytesUTF8(txt)+1, p=M._malloc(n); M.stringToUTF8(txt,p,n);
              const db=M.ccall('mqmqa_db_read_string','number',['number'],[p]); M._free(p); return db; },
    error:  M.cwrap('mqmqa_db_error','string',[]),
    free:   M.cwrap('mqmqa_db_free',null,['number']),
    nEl:    M.cwrap('mqmqa_db_num_elements','number',['number']),
    el:     M.cwrap('mqmqa_db_element','string',['number','number']),
    nPh:    M.cwrap('mqmqa_db_num_phases','number',['number']),
    phName: M.cwrap('mqmqa_db_phase_name','string',['number','number']),
    nCat:   M.cwrap('mqmqa_ph_num_cations','number',['number','number']),
    nAn:    M.cwrap('mqmqa_ph_num_anions','number',['number','number']),
    cat:    M.cwrap('mqmqa_ph_cation','string',['number','number','number']),
    an:     M.cwrap('mqmqa_ph_anion','string',['number','number','number']),
    catQ:   M.cwrap('mqmqa_ph_cation_charge','number',['number','number','number']),
    anQ:    M.cwrap('mqmqa_ph_anion_charge','number',['number','number','number']),
    nPairs: M.cwrap('mqmqa_ph_num_pairs','number',['number','number']),
    pairIx: M.cwrap('mqmqa_ph_pair_indices',null,['number','number','number','number']),
    pairG:  M.cwrap('mqmqa_ph_pair_gibbs',null,['number','number','number','number']),
    nStoich:M.cwrap('mqmqa_db_num_stoich','number',['number']),
    stName: M.cwrap('mqmqa_db_stoich_name','string',['number','number']),
    // a '#' placeholder a ChemSage file carries for an element no compound holds alone; never formed
    stDummy:M.cwrap('mqmqa_db_stoich_dummy','number',['number','number']),
    stG:    M.cwrap('mqmqa_db_stoich_gibbs','number',['number','number','number']),
    stElems:M.cwrap('mqmqa_db_stoich_elems',null,['number','number','number']),
    isSubq: M.cwrap('mqmqa_db_phase_is_subq','number',['number','number']),
    pairStoich: M.cwrap('mqmqa_ph_pair_stoich',null,['number','number','number']),
    pairZeta: M.cwrap('mqmqa_ph_pair_zeta',null,['number','number','number']),
    nMqmz:  M.cwrap('mqmqa_ph_num_mqmz','number',['number','number']),
    mqmz:   M.cwrap('mqmqa_ph_mqmz',null,Array(7).fill('number')),
    nMqmx:  M.cwrap('mqmqa_ph_num_mqmx','number',['number','number']),
    mqmx:   M.cwrap('mqmqa_ph_mqmx',null,Array(10).fill('number')),
    mqmxL:  M.cwrap('mqmqa_ph_mqmx_L',null,['number','number','number','number']),
    mqmxTern: M.cwrap('mqmqa_ph_mqmx_ternary',null,['number','number','number','number']),
    // '' when every excess term of the phase is evaluated, else why the engine refuses it
    xsUnsupported: M.cwrap('mqmqa_ph_excess_unsupported','string',['number','number']),
    catGrp: M.cwrap('mqmqa_ph_cation_group','number',['number','number','number']),
    anGrp:  M.cwrap('mqmqa_ph_anion_group','number',['number','number','number']),
    nQuad:  M.cwrap('mqmqa_num_quadruplets','number',['number','number']),
    enumQ:  M.cwrap('mqmqa_enumerate_quadruplets',null,Array(6).fill('number')),
    coord:  M.cwrap('mqmqa_coordination','number',Array(15).fill('number')),
    refZ:   M.cwrap('mqmqa_reference_z','number',Array(16).fill('number')),
    equil:  M.cwrap('mqmqa_equilibrate','number',Array(41).fill('number')),
    // gas constant: the engine-wide mode, each database's own value, the value in use
    setRMode: M.cwrap('mqmqa_set_gas_constant','number',['number']),
    setChi: M.cwrap('mqmqa_set_chi_convention','number',['number']),
    chiMode: M.cwrap('mqmqa_chi_convention','number',[]),
    RMode:  M.cwrap('mqmqa_gas_constant_mode','number',[]),
    RChoice: M.cwrap('mqmqa_gas_constant_choice','number',['number']),
    REff:   M.cwrap('mqmqa_gas_constant','number',['number']),
    RCondensed: M.cwrap('mqmqa_R','number',[]),
    dbROwn: M.cwrap('mqmqa_db_R_own','number',['number']),
    dbRNote: M.cwrap('mqmqa_db_R_note','string',['number']),
    dbROwnSrc: M.cwrap('mqmqa_db_R_own_source','number',['number']),
    dbDeclareR: M.cwrap('mqmqa_db_declare_R','number',['number','number']),
    xtdbRNote: M.cwrap('xtdb_R_note','string',['number']),
    xtdbROwn: M.cwrap('xtdb_R_own','number',['number']),
    xtdbROwnSrc: M.cwrap('xtdb_R_own_source','number',['number']),
    xtdbDeclareR: M.cwrap('xtdb_declare_R','number',['number','number']),
    gasRNote: M.cwrap('mqmqa_gas_R_note','string',['number']),
    phaseKind: M.cwrap('mqmqa_db_phase_kind','number',['number','number']),
    cefG:   M.cwrap('mqmqa_ph_cef_gibbs','number',['number','number','number','number','number']),
    cefLine: M.cwrap('mqmqa_ph_cef_line_gibbs','number',['number','number','number','number','number','number']),
    cefNumSubl: M.cwrap('mqmqa_ph_cef_num_subl','number',['number','number']),
    cefSublNcon: M.cwrap('mqmqa_ph_cef_subl_ncon',null,['number','number','number']),
    cefSiteRatio: M.cwrap('mqmqa_ph_cef_site_ratio',null,['number','number','number']),
    cefCon: M.cwrap('mqmqa_ph_cef_constituent','string',['number','number','number','number']),
    // ---- C multiphase equilibrium engine (same code validated against pycalphad) ----
    nStoichDb: M.cwrap('mqmqa_db_num_stoich','number',['number']),
    stoichNm: M.cwrap('mqmqa_db_stoich_name','string',['number','number']),
    nElDb:  M.cwrap('mqmqa_db_num_elements','number',['number']),
    elDb:   M.cwrap('mqmqa_db_element','string',['number','number']),
    phIndex: M.cwrap('mqmqa_db_phase_index','number',['number','string']),
    equilTern: M.cwrap('mqmqa_equilibrium_ternary','number',Array(15).fill('number')),
    // Solve the equilibrium assemblage at cation fractions (qa,qb) of elements
    // (elemA,elemB) for a 3-cation MQMQA system. Returns {phases:[name], amts:[], gm}.
    cEquilibrium(db, liq, cefs, T, elemA, elemB, qa, qb){
      const cp=M._malloc(Math.max(1,cefs.length)*4);
      for(let i=0;i<cefs.length;i++) M.setValue(cp+i*4, cefs[i], 'i32');
      const po=M._malloc(8*4), am=M._malloc(8*8), gm=M._malloc(8);
      const m=api.equilTern(db, liq, cp, cefs.length, T, 120, 60, elemA, elemB, qa, qb, po, am, 8, gm);
      const nph=api.nPh(db);
      const out={phases:[], amts:[], gm:M.getValue(gm,'double')};
      for(let k=0;k<m;k++){
        const tag=M.getValue(po+k*4,'i32'), amt=M.getValue(am+k*8,'double');
        const name = tag>=0 ? api.phName(db,tag) : api.stoichNm(db, -tag-1);
        out.phases.push(name); out.amts.push(amt);
      }
      M._free(cp); M._free(po); M._free(am); M._free(gm);
      return m>=0 ? out : null;
    },
    // General equilibrium (src/gem.c) for any number of elements and phases, the solver the
    // Python package's gem.equilibrium wraps. amounts maps element symbol -> moles. Returns
    // {sets:[{name, f}], exact, residual} with f in moles of atoms per mole of atoms of the
    // system, or throws with the engine's reason.
    gemEquilibrium(db, T, amounts){
      const nel=api.nElDb(db), up={};
      for(const [e,n] of Object.entries(amounts)) up[e.toUpperCase()]=(up[e.toUpperCase()]||0)+n;
      const bp=M._malloc(nel*8);
      for(let e=0;e<nel;e++) M.setValue(bp+e*8, up[api.elDb(db,e).toUpperCase()]||0, 'double');
      const r=M.ccall('mqmqa_gem_equilibrium','number',
        ['number','number','number','number','number','number'],[db,T,bp,0,0,0]);
      M._free(bp);
      if(!r) throw new Error(api.error()||'equilibrium failed');
      try{
        const sets=[];
        for(let k=0, n=M.ccall('mqmqa_gem_num_sets','number',['number'],[r]); k<n; k++){
          const tag=M.ccall('mqmqa_gem_set_phase','number',['number','number'],[r,k]);
          sets.push({name: tag>=0 ? api.phName(db,tag) : api.stoichNm(db,-tag-1),
                     f: M.ccall('mqmqa_gem_set_amount','number',['number','number'],[r,k])});
        }
        return {sets, exact: !!M.ccall('mqmqa_gem_exact','number',['number'],[r]),
                residual: M.ccall('mqmqa_gem_residual','number',['number'],[r])};
      } finally { M.ccall('mqmqa_gem_free',null,['number'],[r]); }
    },
    // ---- ideal-gas (NASA polynomial) engine ----
    gasRead: txt => { const n=M.lengthBytesUTF8(txt)+1, p=M._malloc(n); M.stringToUTF8(txt,p,n);
                      const g=M.ccall('mqmqa_gas_read_string','number',['number'],[p]); M._free(p); return g; },
    gasErr:  M.cwrap('mqmqa_gas_error','string',[]),
    gasFree: M.cwrap('mqmqa_gas_free',null,['number']),
    gasNsp:  M.cwrap('mqmqa_gas_num_species','number',['number']),
    gasSp:   M.cwrap('mqmqa_gas_species_name','string',['number','number']),
    gasNel:  M.cwrap('mqmqa_gas_num_elements','number',['number']),
    gasEl:   M.cwrap('mqmqa_gas_element','string',['number','number']),
    gasEquil: (g,T,P,belems,nonideal) => {
      const nel=api.gasNel(g), nsp=api.gasNsp(g);
      const bp=M._malloc(nel*8), xp=M._malloc(nsp*8);
      for(let e=0;e<nel;e++) M.setValue(bp+e*8, belems[e]||0, 'double');
      const rc=M.ccall('mqmqa_gas_equilibrium_ex','number',
        ['number','number','number','number','number','number'],[g,T,P,bp,nonideal?1:0,xp]);
      const x=[]; for(let i=0;i<nsp;i++) x.push(M.getValue(xp+i*8,'double'));
      M._free(bp); M._free(xp); return rc===0 ? x : null;
    },
    // Coupled gas + pure-condensed equilibrium. elemVals is the combined element feed with the
    // gas elements first (indices 0..gasNel-1), then any condensate-only element; condGrt[i] and
    // condStoich (nCond x nElem, row-major) describe the condensed species. Returns the gas mole
    // fractions and the condensed amounts, or null on failure.
    gasCoupled: (g,T,P,elemVals,condGrt,condStoich) => {
      const nsp=api.gasNsp(g), nElem=elemVals.length, nCond=condGrt.length;
      const bp=M._malloc(nElem*8), cg=M._malloc((nCond||1)*8), cs=M._malloc((nCond*nElem||1)*8);
      const xp=M._malloc(nsp*8), cp=M._malloc((nCond||1)*8), pip=M._malloc(nElem*8);
      for(let e=0;e<nElem;e++) M.setValue(bp+e*8, elemVals[e]||0, 'double');
      for(let i=0;i<nCond;i++) M.setValue(cg+i*8, condGrt[i], 'double');
      for(let i=0;i<nCond*nElem;i++) M.setValue(cs+i*8, condStoich[i], 'double');
      const rc=M.ccall('mqmqa_gas_condensed_equilibrium','number',
        ['number','number','number','number','number','number','number','number','number','number','number'],
        [g,nElem,bp,T,P,nCond,cg,cs,xp,cp,pip]);
      const x=[], cond=[]; for(let i=0;i<nsp;i++) x.push(M.getValue(xp+i*8,'double'));
      for(let i=0;i<nCond;i++) cond.push(M.getValue(cp+i*8,'double'));
      [bp,cg,cs,xp,cp,pip].forEach(p=>M._free(p));
      return rc===0 ? {x,cond} : null;
    },
    // ---- third-generation XTDB engine (Einstein GEIN + two-state liquid) ----
    // Separate reader from the .dat/.tdb condensed calculator: reads the open XML XTDB format
    // and assembles 3rd-gen Gibbs energies. Marshal through the heap for the same reason as read().
    xtdbRead: txt => { const n=M.lengthBytesUTF8(txt)+1, p=M._malloc(n); M.stringToUTF8(txt,p,n);
                       const h=M.ccall('xtdb_read_string','number',['number'],[p]); M._free(p); return h; },
    xtdbErr:  M.cwrap('xtdb_error','string',[]),
    xtdbFree: M.cwrap('xtdb_free',null,['number']),
    xtdbNEl:  M.cwrap('xtdb_n_elements','number',['number']),
    xtdbEl:   M.cwrap('xtdb_element','string',['number','number']),
    xtdbNPh:  M.cwrap('xtdb_n_phases','number',['number']),
    xtdbPh:   M.cwrap('xtdb_phase','string',['number','number']),
    // Gibbs per mole-atom of phase p at overall mole fraction xB of element B; returns
    // {g, fixed, ok} where fixed>=0 for a stoichiometric phase (else -1).
    xtdbPhaseG(h, p, B, xB, T){
      const fx=M._malloc(8), ok=M._malloc(4);
      const g=M.ccall('xtdb_phase_gibbs','number',
        ['number','number','string','number','number','number','number'],
        [h, p, B, xB, T, fx, ok]);
      const fixed=M.getValue(fx,'double'), good=M.getValue(ok,'i32');
      M._free(fx); M._free(ok);
      return {g, fixed, ok:!!good};
    },
  };
  api.M = M;
  return api;
}

// leading element symbol of a constituent name; falls back to the raw name so a hostile or
// malformed file degrades gracefully instead of throwing mid-load
function elementOf(name){ const m=String(name).match(/^[A-Z]+/i); return m ? m[0].toUpperCase() : String(name); }
// display only: proper element-symbol case (NA->Na, MG->Mg, CL->Cl); never used in logic
function elSym(e){ e=String(e); return e.charAt(0).toUpperCase()+e.slice(1).toLowerCase(); }
// format the leading element token of a species/charged name (NA+1->Na+1, CL-1->Cl-1)
function spDisp(s){ return String(s).replace(/^[A-Za-z]+/, m=>elSym(m)); }

// typed-array marshaling to/from the WASM heap
function iArr(a){ const M=api.M, p=M._malloc(Math.max(a.length,1)*4);
  for(let i=0;i<a.length;i++) M.setValue(p+i*4, a[i]|0, 'i32'); return p; }
function dArr(a){ const M=api.M, p=M._malloc(Math.max(a.length,1)*8);
  for(let i=0;i<a.length;i++) M.setValue(p+i*8, a[i], 'double'); return p; }
function readI(p,n){ const M=api.M, o=[]; for(let i=0;i<n;i++) o.push(M.getValue(p+i*4,'i32')); return o; }
function readD(p,n){ const M=api.M, o=[]; for(let i=0;i<n;i++) o.push(M.getValue(p+i*8,'double')); return o; }

// Assemble the solver inputs for the selected element subsystem at temperature T.
// Mirrors python/mqmqa/equilibrium.build_inputs: restrict cations/anions to the
// subsystem, reindex, and gather coordination, pair, and excess data.
function buildInputs(comp, T){
  const refused=api.xsUnsupported(db,phase);
  if(refused) throw new Error(refused);
  const M=api.M, compSet=new Set(comp.map(c=>c.toUpperCase()));
  const nCatAll=api.nCat(db,phase), nAnAll=api.nAn(db,phase);
  const catKeep=[], anKeep=[];
  for(let i=0;i<nCatAll;i++) if(compSet.has(elementOf(api.cat(db,phase,i)))) catKeep.push(i);
  for(let k=0;k<nAnAll;k++) if(compSet.has(elementOf(api.an(db,phase,k)))) anKeep.push(k);
  const catNew=new Map(catKeep.map((o,n)=>[o,n])), anNew=new Map(anKeep.map((o,n)=>[o,n]));
  const ncat=catKeep.length, nan=anKeep.length;

  const qCat=catKeep.map(i=>api.catQ(db,phase,i)), qAn=anKeep.map(k=>api.anQ(db,phase,k));
  const catEl=catKeep.map(i=>elementOf(api.cat(db,phase,i)));
  const anEl=anKeep.map(k=>elementOf(api.an(db,phase,k)));
  const catNm=catKeep.map(i=>api.cat(db,phase,i)), anNm=anKeep.map(k=>api.an(db,phase,k));
  const catGroup=catKeep.map(i=>api.catGrp(db,phase,i)), anGroup=anKeep.map(k=>api.anGrp(db,phase,k));

  const nq=api.nQuad(ncat,nan);
  const pca=M._malloc(nq*4),pcb=M._malloc(nq*4),pax=M._malloc(nq*4),pay=M._malloc(nq*4);
  api.enumQ(ncat,nan,pca,pcb,pax,pay);
  const qca=readI(pca,nq),qcb=readI(pcb,nq),qax=readI(pax,nq),qay=readI(pay,nq);
  [pca,pcb,pax,pay].forEach(p=>M._free(p));

  const nmz=api.nMqmz(db,phase);
  const zA=M._malloc(nmz*4),zB=M._malloc(nmz*4),zX=M._malloc(nmz*4),zY=M._malloc(nmz*4),zZ=M._malloc(nmz*32);
  api.mqmz(db,phase,zA,zB,zX,zY,zZ);
  const gA=readI(zA,nmz),gB=readI(zB,nmz),gX=readI(zX,nmz),gY=readI(zY,nmz),gZ=readD(zZ,nmz*4);
  [zA,zB,zX,zY,zZ].forEach(p=>M._free(p));
  const mzA=[],mzB=[],mzX=[],mzY=[],mzZ=[];
  for(let i=0;i<nmz;i++){
    if(catNew.has(gA[i])&&catNew.has(gB[i])&&anNew.has(gX[i])&&anNew.has(gY[i])){
      mzA.push(catNew.get(gA[i])); mzB.push(catNew.get(gB[i]));
      mzX.push(anNew.get(gX[i])); mzY.push(anNew.get(gY[i]));
      mzZ.push(gZ[i*4],gZ[i*4+1],gZ[i*4+2],gZ[i*4+3]);
    }
  }
  const pqc=dArr(qCat),pqa=dArr(qAn),pmA=iArr(mzA),pmB=iArr(mzB),pmX=iArr(mzX),pmY=iArr(mzY),pmZ=dArr(mzZ);
  const Z=(isCat,sp,A,B,X,Y)=>api.coord(isCat,sp,A,B,X,Y,ncat,nan,pqc,pqa,mzA.length,pmA,pmB,pmX,pmY,pmZ);

  const Za=[],Zb=[],Zx=[],Zy=[];
  for(let q=0;q<nq;q++){
    Za.push(Z(1,qca[q],qca[q],qcb[q],qax[q],qay[q]));
    Zb.push(Z(1,qcb[q],qca[q],qcb[q],qax[q],qay[q]));
    Zx.push(Z(0,qax[q],qca[q],qcb[q],qax[q],qay[q]));
    Zy.push(Z(0,qay[q],qca[q],qcb[q],qax[q],qay[q]));
  }

  const npAll=api.nPairs(db,phase);
  const cbuf=M._malloc(npAll*4),abuf=M._malloc(npAll*4),sbuf=M._malloc(npAll*8),zbuf=M._malloc(npAll*8),gbuf=M._malloc(npAll*8);
  api.pairIx(db,phase,cbuf,abuf); api.pairStoich(db,phase,sbuf); api.pairZeta(db,phase,zbuf); api.pairG(db,phase,T,gbuf);
  const pc=readI(cbuf,npAll),pa=readI(abuf,npAll),ps=readD(sbuf,npAll),pz=readD(zbuf,npAll),pg=readD(gbuf,npAll);
  [cbuf,abuf,sbuf,zbuf,gbuf].forEach(p=>M._free(p));
  const pcat=[],pan=[],pG=[],pstoich=[],pzeta=[];
  for(let i=0;i<npAll;i++){
    if(catNew.has(pc[i])&&anNew.has(pa[i])){
      pcat.push(catNew.get(pc[i])); pan.push(anNew.get(pa[i]));
      pG.push(pg[i]); pstoich.push(ps[i]); pzeta.push(pz[i]);
    }
  }
  const Ztab=[];
  for(let i=0;i<pcat.length;i++) for(let q=0;q<nq;q++)
    Ztab.push(api.refZ(pcat[i],pan[i],qca[q],qcb[q],qax[q],qay[q],ncat,nan,pqc,pqa,mzA.length,pmA,pmB,pmX,pmY,pmZ));
  const zeta=new Array(ncat*nan).fill(0);
  for(let i=0;i<pcat.length;i++) zeta[pcat[i]*nan+pan[i]]=pzeta[i];

  const nxAll=api.nMqmx(db,phase);
  const xm=M._malloc(nxAll*4),xc=M._malloc(nxAll*4),xA=M._malloc(nxAll*4),xB=M._malloc(nxAll*4),
        xX=M._malloc(nxAll*4),xY=M._malloc(nxAll*4),xp=M._malloc(nxAll*4),xq=M._malloc(nxAll*4),xL=M._malloc(nxAll*8),
        xr=M._malloc(nxAll*8),xac=M._malloc(nxAll*4);
  api.mqmx(db,phase,xm,xc,xA,xB,xX,xY,xp,xq); api.mqmxL(db,phase,T,xL);
  api.mqmxTern(db,phase,xr,xac);
  const emix=readI(xm,nxAll),ecode=readI(xc,nxAll),eA=readI(xA,nxAll),eB=readI(xB,nxAll),
        eX=readI(xX,nxAll),eY=readI(xY,nxAll),ep=readI(xp,nxAll),eq=readI(xq,nxAll),eL=readD(xL,nxAll),
        er=readD(xr,nxAll),eac=readI(xac,nxAll);
  [xm,xc,xA,xB,xX,xY,xp,xq,xL,xr,xac].forEach(p=>M._free(p));
  const ex={mix:[],code:[],A:[],B:[],X:[],Y:[],p:[],q:[],L:[],r:[],addcat:[]};
  for(let i=0;i<nxAll;i++){
    if(catNew.has(eA[i])&&catNew.has(eB[i])&&anNew.has(eX[i])&&anNew.has(eY[i])){
      // the term's extra ion (mqmqa.h): outside the subsystem it zeroes the term
      const e=eac[i]; let m=e;
      if(e>=0&&ecode[i]===3){ const c=Math.floor(e/nAnAll), a=e%nAnAll;
        if(!catNew.has(c)||!anNew.has(a)) continue; m=catNew.get(c)*nan+anNew.get(a); }
      else if(e>=nCatAll){ if(!anNew.has(e-nCatAll)) continue; m=ncat+anNew.get(e-nCatAll); }
      else if(e>=0){ if(!catNew.has(e)) continue; m=catNew.get(e); }
      ex.mix.push(emix[i]); ex.code.push(ecode[i]);
      ex.A.push(catNew.get(eA[i])); ex.B.push(catNew.get(eB[i]));
      ex.X.push(anNew.get(eX[i])); ex.Y.push(anNew.get(eY[i]));
      ex.p.push(ep[i]); ex.q.push(eq[i]); ex.L.push(eL[i]);
      ex.r.push(er[i]); ex.addcat.push(m);
    }
  }

  [pqc,pqa,pmA,pmB,pmX,pmY,pmZ].forEach(p=>M._free(p));
  const quadLabel=q=>catNm[qca[q]]+'/'+catNm[qcb[q]]+' · '+anNm[qax[q]]+'/'+anNm[qay[q]];
  return {ncat,nan,nq,qca,qcb,qax,qay,Za,Zb,Zx,Zy,zeta,soln:api.isSubq(db,phase),
          pcat,pan,pG,pstoich,Ztab,ex,catEl,anEl,catGroup,anGroup,Rown:api.dbROwn(db),T,quadLabel};
}

function solveEquilibrium(inp, target){
  const M=api.M;
  const elements=[...new Set([...inp.catEl,...inp.anEl])].sort();
  const eid=new Map(elements.map((e,i)=>[e,i]));
  const catElem=inp.catEl.map(e=>eid.get(e)), anElem=inp.anEl.map(e=>eid.get(e));
  const tgt=new Array(elements.length).fill(0);
  let tot=0; for(const v of Object.values(target)) tot+=v;
  for(const [e,v] of Object.entries(target)) tgt[eid.get(e.toUpperCase())]+=v/tot;

  const p={
    qca:iArr(inp.qca),qcb:iArr(inp.qcb),qax:iArr(inp.qax),qay:iArr(inp.qay),
    Za:dArr(inp.Za),Zb:dArr(inp.Zb),Zx:dArr(inp.Zx),Zy:dArr(inp.Zy),zeta:dArr(inp.zeta),
    pc:iArr(inp.pcat),pa:iArr(inp.pan),G:dArr(inp.pG),st:dArr(inp.pstoich),Zref:dArr(inp.Ztab),
    xm:iArr(inp.ex.mix),xc:iArr(inp.ex.code),xA:iArr(inp.ex.A),xB:iArr(inp.ex.B),
    xX:iArr(inp.ex.X),xY:iArr(inp.ex.Y),xp:dArr(inp.ex.p),xq:dArr(inp.ex.q),xL:dArr(inp.ex.L),
    xr:dArr(inp.ex.r||inp.ex.A.map(()=>0)),xac:iArr(inp.ex.addcat||inp.ex.A.map(()=>-1)),
    cg:iArr(inp.catGroup),ag:iArr(inp.anGroup),
    ce:iArr(catElem),ae:iArr(anElem),tg:dArr(tgt),Xout:M._malloc(inp.nq*8),cerr:M._malloc(8),
  };
  const gm=api.equil(
    inp.T, inp.ncat, inp.nan, inp.nq,
    p.qca,p.qcb,p.qax,p.qay, p.Za,p.Zb,p.Zx,p.Zy, p.zeta, inp.soln,
    inp.pcat.length, p.pc,p.pa,p.G,p.st,p.Zref,
    inp.ex.A.length, p.xm,p.xc,p.xA,p.xB,p.xX,p.xY,p.xp,p.xq,p.xL,p.xr,p.xac,p.cg,p.ag,inp.Rown,
    elements.length, p.ce,p.ae,p.tg, p.Xout,p.cerr);
  const X=readD(p.Xout,inp.nq), cerr=M.getValue(p.cerr,'double');
  Object.values(p).forEach(ptr=>M._free(ptr));
  return {GM:gm, X, comp_error:cerr};
}

const PD_FLOOR = 0.0015;      // keep the liquid sampling off the pure end members

function pdGcd(a,b){ a=Math.abs(a); b=Math.abs(b); while(b){ const t=a%b; a=b; b=t; } return a||1; }
function pdFormula(els){ return Object.entries(els).map(([e,n])=>n===1?elSym(e):elSym(e)+n).join(''); }

// Neutral salt of one cation and one anion, reduced to smallest integers. `vary`
// is the element that changes along the join; the other is shared with the partner.
function pdSalt(catSym,catQ,anSym,anQ,vary){
  const g=pdGcd(catQ,anQ), nc=Math.abs(anQ)/g, na=Math.abs(catQ)/g;
  const els={}; els[catSym]=(els[catSym]||0)+nc; els[anSym]=(els[anSym]||0)+na;
  return {els, vary, common:(vary===catSym?anSym:catSym), atoms:nc+na, label:pdFormula(els)};
}
function pdEnd(varyIon, commonIon){
  const cat = varyIon.isCat ? varyIon : commonIon;
  const an  = varyIon.isCat ? commonIon : varyIon;
  return pdSalt(cat.sym, cat.q, an.sym, an.q, varyIon.sym);
}

// Composition of stoichiometric compound i as {elementSymbol: amount}, read straight from
// the database. These files name compounds by mineral (CRISTOBALITE, LIME, LARNITE),
// not by formula, so the composition must come from the data, not from parsing the name.
function pdStoichComp(i){
  const M=api.M, nEl=api.nEl(db), buf=M._malloc(nEl*8);
  api.stElems(db,i,buf); const c={};
  for(let j=0;j<nEl;j++){ const v=M.getValue(buf+j*8,'double'); if(Math.abs(v)>1e-9) c[api.el(db,j)]=v; }
  M._free(buf); return c;
}

// Every stoichiometric compound sitting exactly on the join, as its join fraction
// xi, salt-formula units per compound, database index, and solid/liquid kind.
function pdDiscretes(endA, endB){
  const varyA=endA.vary, varyB=endB.vary, common=endA.common;
  const joinEls=new Set([varyA,varyB,common]); const out=[];
  const near=x=>Math.abs(x-Math.round(x))<1e-6;
  for(let i=0;i<api.nStoich(db);i++){
    if(api.stDummy(db,i)) continue;
    const name=api.stName(db,i); const c=pdStoichComp(i);
    const els=Object.keys(c); if(!els.length || els.some(e=>!joinEls.has(e))) continue;
    const aA=c[varyA]||0, aB=c[varyB]||0, dA=endA.els[varyA], dB=endB.els[varyB];
    if(!near(aA/dA) || !near(aB/dB)) continue;
    const n0=Math.round(aA/dA), n1=Math.round(aB/dB), units=n0+n1; if(units<=0) continue;
    const reqCommon=n0*endA.els[common]+n1*endB.els[common];
    if(Math.abs((c[common]||0)-reqCommon)>1e-6) continue;
    // A stoichiometric compound is a solid unless its name marks it liquid: some files write
    // "(s)"/"(l)" suffixes, but plain names (CRISTOBALITE, Ca3Al2O6) are solids.
    out.push({xi:n1/units, units, name, idx:i, solid:!/\(l\)|\(liq\)|liquid/i.test(name),
              g:T=>api.stG(db,i,T)});
  }
  return out.concat(pdCefEnds(endA,endB));
}

// End members of CEF solutions that sit on the join as points: wustite in (Fe,Mg)O on FeO-SiO2,
// fayalite in olivine, ferrosilite in orthopyroxene. pdCefOnJoin only takes solutions that mix
// the two varying elements, so without these a join whose end solid lives inside a solution
// (magnesiowustite since 2026-09-30) showed liquid down to any temperature at that end.
function pdCefEnds(endA,endB){
  const out=[], varyA=endA.vary, varyB=endB.vary, common=endA.common;
  const joinEls=new Set([varyA,varyB,common]), near=x=>Math.abs(x-Math.round(x))<1e-6;
  for(let p=0;p<api.nPh(db);p++){
    if(api.phaseKind(db,p)!==1) continue;
    const ns=api.cefNumSubl(db,p);
    const nb=api.M._malloc(ns*4); api.cefSublNcon(db,p,nb); const ncon=readI(nb,ns); api.M._free(nb);
    const sb=api.M._malloc(ns*8); api.cefSiteRatio(db,p,sb); const ratio=readD(sb,ns); api.M._free(sb);
    const cons=[]; for(let q=0;q<ns;q++){ const row=[]; for(let i=0;i<ncon[q];i++) row.push(api.cefCon(db,p,q,i)); cons.push(row); }
    const ntot=ncon.reduce((a,b)=>a+b,0), name=api.phName(db,p);
    const pick=new Array(ns).fill(0);
    for(;;){
      const c={}; for(let q=0;q<ns;q++){ const e=cons[q][pick[q]]; if(e!=='VA') c[e]=(c[e]||0)+ratio[q]; }
      const els=Object.keys(c);
      if(els.length && els.every(e=>joinEls.has(e))){
        const aA=c[varyA]||0, aB=c[varyB]||0, dA=endA.els[varyA], dB=endB.els[varyB];
        const n0=Math.round(aA/dA), n1=Math.round(aB/dB), units=n0+n1;
        if(near(aA/dA) && near(aB/dB) && units>0 &&
           Math.abs((c[common]||0)-(n0*endA.els[common]+n1*endB.els[common]))<1e-6){
          const Yp=api.M._malloc(ntot*8); let off=0;
          for(let q=0;q<ns;q++) for(let i=0;i<ncon[q];i++) api.M.setValue(Yp+8*(off++), i===pick[q]?1:0, 'double');
          out.push({xi:n1/units, units, name, solid:!/liq/i.test(name), g:T=>api.cefG(db,p,Yp,T,0)});
        }
      }
      let q=0; while(q<ns && ++pick[q]===ncon[q]){ pick[q]=0; q++; }
      if(q===ns) break;
    }
  }
  return out;
}

const pdAtoms=(endA,endB,xi)=>(1-xi)*endA.atoms+xi*endB.atoms;

// CEF solid solutions sitting exactly on the join: every constituent is one of the two
// varying elements or the shared one, the varying pair mixes on a single sublattice,
// and each pure end is (a multiple of) the corresponding end-member salt. Returns
// descriptors the column solver samples per temperature.
function pdCefOnJoin(endA,endB){
  const out=[], varyA=endA.vary, varyB=endB.vary, common=endA.common;
  for(let p=0;p<api.nPh(db);p++){
    if(api.phaseKind(db,p)!==1) continue;
    const ns=api.cefNumSubl(db,p);
    const nb=api.M._malloc(ns*4); api.cefSublNcon(db,p,nb); const ncon=readI(nb,ns); api.M._free(nb);
    const sb=api.M._malloc(ns*8); api.cefSiteRatio(db,p,sb); const ratio=readD(sb,ns); api.M._free(sb);
    const cons=[]; let ok=true, mix=-1;
    for(let s=0;s<ns;s++){ const row=[];
      for(let i=0;i<ncon[s];i++) row.push(api.cefCon(db,p,s,i));
      cons.push(row);
      for(const c of row) if(c!==varyA&&c!==varyB&&c!==common) ok=false;
      if(row.length===2&&row.includes(varyA)&&row.includes(varyB)) mix=s;
      else if(row.length!==1) ok=false; }
    if(!ok||mix<0) continue;
    // pure-B end must be a multiple of the endB salt (and A likewise, by symmetry)
    const elsAt=y=>{ const e={};
      for(let s=0;s<ns;s++){ if(s===mix){ e[varyB]=(e[varyB]||0)+ratio[s]*y; e[varyA]=(e[varyA]||0)+ratio[s]*(1-y); }
        else e[cons[s][0]]=(e[cons[s][0]]||0)+ratio[s]; } return e; };
    const eB=elsAt(1), kB=eB[varyB]/endB.els[varyB];
    if(!(kB>0)||Math.abs((eB[common]||0)-kB*endB.els[common])>1e-9) continue;
    const iB=cons[mix].indexOf(varyB), nY=api.M._malloc((ns+1)*8);
    out.push({name:api.phName(db,p), idx:p, ns, mix, iB, units:kB, Yp:nY});
    // note: Yp is reused per sample; layout is constituents in file order across sublattices
  }
  return out;
}

function pdCefPoints(cefs,T,n){
  const M=api.M, pts=[];
  for(const c of cefs){
    for(let k=0;k<n;k++){
      const y=1e-4+(1-2e-4)*k/(n-1);
      // fill Y in constituent order: mixing sublattice gets (y at iB, 1-y at the other), rest 1
      let off=0;
      for(let s=0;s<c.ns;s++){
        if(s===c.mix){ M.setValue(c.Yp+8*(off+c.iB),y,'double'); M.setValue(c.Yp+8*(off+(1-c.iB)),1-y,'double'); off+=2; }
        else { M.setValue(c.Yp+8*off,1,'double'); off+=1; }
      }
      pts.push([y, api.cefG(db,c.idx,c.Yp,T,0)/c.units, 'sol', c.name]);
    }
  }
  return pts;
}

function pdLiquidG(comps,endA,endB,xi,T){
  const t={};
  for(const e of new Set([...Object.keys(endA.els),...Object.keys(endB.els)]))
    t[e]=(1-xi)*(endA.els[e]||0)+xi*(endB.els[e]||0);
  return solveEquilibrium(buildInputs(comps,T), t).GM;
}

function pdLowerHull(points){
  const pts=points.slice().sort((a,b)=> a[0]-b[0] || a[1]-b[1]); const hull=[];
  for(const pt of pts){ const x=pt[0], g=pt[1];
    while(hull.length>=2){
      const x1=hull[hull.length-2][0], g1=hull[hull.length-2][1];
      const x2=hull[hull.length-1][0], g2=hull[hull.length-1][1];
      if((x2-x1)*(g-g1)-(g2-g1)*(x-x1) <= 0) hull.pop(); else break;
    }
    hull.push(pt);
  }
  return hull;
}

// Pure end-member melting invariants: temperatures where a solid and a liquid
// discrete at the same join point swap stability.
function pdMelts(disc){
  const out=[];
  for(const s of disc.filter(d=>d.solid)){
    const l=disc.find(d=>!d.solid && Math.abs(d.xi-s.xi)<1e-6); if(!l) continue;
    const f=T=>s.g(T)/s.units - l.g(T)/l.units;
    let lo=200, hi=6000; if(f(lo)*f(hi)>0) continue;
    for(let it=0;it<70;it++){ const m=0.5*(lo+hi); if(f(lo)*f(m)<=0) hi=m; else lo=m; }
    out.push({xi:s.xi, T:0.5*(lo+hi), solid:s.name, liquid:l.name});
  }
  return out;
}

// Pure end-member melting temperatures: where an end-member solid crosses the pure liquid.
// The liquid is the solution phase (no liquid discrete to pair with), so it is solved directly.
function pdEndMeltT(comps, endA, endB, disc){
  const out=[];
  for(const xiEnd of [0,1]){
    const sol=disc.find(d=>d.solid && Math.abs(d.xi-xiEnd)<1e-6); if(!sol) continue;
    // the pure liquid, solved with only this end's ions: a liquid held off the end at PD_FLOOR
    // carries the other oxide's energy, which put pure SiO2's marker 100-170 K too high
    const end = xiEnd<0.5?endA:endB, own=[comps[xiEnd<0.5?0:1], comps[2]];
    const f=T=> sol.g(T)/sol.units - solveEquilibrium(buildInputs(own,T), {...end.els}).GM*end.atoms;
    let lo=250, hi=6000, flo=f(lo); if(flo*f(hi)>0) continue;
    for(let it=0;it<44;it++){ const m=0.5*(lo+hi), fm=f(m); if(flo*fm<=0) hi=m; else { lo=m; flo=fm; } }
    out.push({xi:xiEnd, T:0.5*(lo+hi), solid:sol.name});
  }
  return out;
}

function pdBuildHull(pts){
  const byx=new Map();
  for(const p of pts){ if(!isFinite(p[1])) continue; const k=p[0].toFixed(9);
    const e=byx.get(k); if(!e||p[1]<e[1]) byx.set(k,p); }
  return pdLowerHull([...byx.values()]);
}

// One temperature column, solved in two passes so the liquidus is smooth without
// paying for a fine grid across the whole join. Pass one samples the liquid coarsely
// to locate where LIQUID reaches the lower hull; pass two resamples densely inside
// that band (plus a margin) so the liquid-solid boundaries are well resolved. Points
// sharing an xi keep only the lower one, so a pure end member's solid and liquid do
// not both survive at their melting crossover. Returns the region classification per
// xi cell (0 liquid, 1 two-phase, 2 subsolidus) and the liquidus envelope xL, rL.
function pdColumn(comps,endA,endB,disc,T,xiCells,cefs){
  const H=pdHullAt(comps,endA,endB,disc,T,cefs);
  const hx=H.map(h=>h[0]);
  const cls=new Int8Array(xiCells);
  for(let c=0;c<xiCells;c++){
    const xi=(c+0.5)/xiCells;
    let k=0; while(k<hx.length && hx[k]<xi) k++;
    k=Math.min(Math.max(k,1),H.length-1);
    const a=H[k-1][2], b=H[k][2];
    cls[c] = (a==='liq'&&b==='liq') ? 0 : (a==='sol'&&b==='sol') ? 2 : 1;
  }
  let rL=NaN, lL=NaN;
  for(let k=0;k<H.length-1;k++){
    const a=H[k][2], b=H[k+1][2];
    if(a==='liq'&&b==='sol'){ const x=H[k][0]; if(isNaN(rL)||x>rL) rL=x; }
    if(a==='sol'&&b==='liq'){ const x=H[k+1][0]; if(isNaN(lL)||x<lL) lL=x; }
  }
  return {T, cls, rL, lL};
}

// The lower hull of every candidate phase at one temperature, as [xi, G, 'liq'|'sol', name].
function pdHullAt(comps,endA,endB,disc,T,cefs){
  const aps=xi=>pdAtoms(endA,endB,xi);
  const liqPt=xi=>[xi, pdLiquidG(comps,endA,endB,xi,T)*aps(xi), 'liq', 'LIQUID'];
  const discPts=disc.map(d=>[d.xi, d.g(T)/d.units, d.solid?'sol':'liq', d.name])
    .concat(cefs&&cefs.length?pdCefPoints(cefs,T,120):[]);

  const coarse=[]; const nC=64;
  for(let k=0;k<nC;k++){ const xi=PD_FLOOR+(1-2*PD_FLOOR)*k/(nC-1); coarse.push(liqPt(xi)); }
  let H=pdBuildHull(coarse.concat(discPts));
  const liqXi=H.filter(h=>h[2]==='liq').map(h=>h[0]);

  if(liqXi.length){
    const pad=0.04;
    const lo=Math.max(PD_FLOOR, Math.min(...liqXi)-pad);
    const hi=Math.min(1-PD_FLOOR, Math.max(...liqXi)+pad);
    const fine=[]; const nF=150;
    for(let k=0;k<nF;k++){ const xi=lo+(hi-lo)*k/(nF-1); fine.push(liqPt(xi)); }
    H=pdBuildHull(coarse.concat(fine, discPts));
  }
  return H;
}

/* ---- alloy (TDB) binary diagram: every CEF phase sampled along the element join,
 * line compounds as points, the same lower hull; the LIQUID phase paints as liquid. ---- */

function pdAlloyPhases(iA, iB){
  // CEF phases usable on the join: exactly one sublattice carries both elements
  // (with real atoms); other sublattices must be single-constituent.
  const M=api.M, out=[];
  const elA=pdVary[iA].sym, elB=pdVary[iB].sym;
  for(let p=0;p<api.nPh(db);p++){
    if(api.phaseKind(db,p)!==1) continue;
    const ns=api.cefNumSubl(db,p);
    const nb=M._malloc(ns*4); api.cefSublNcon(db,p,nb); const ncon=readI(nb,ns); M._free(nb);
    const sb=M._malloc(ns*8); api.cefSiteRatio(db,p,sb); const ratio=readD(sb,ns); M._free(sb);
    let mix=-1, host=-1, intl=-1, ok=true; const cons=[];
    for(let s=0;s<ns;s++){
      const row=[]; for(let i=0;i<ncon[s];i++) row.push(api.cefCon(db,p,s,i));
      cons.push(row);
      const hasA=row.includes(elA), hasB=row.includes(elB);
      if(hasA&&hasB&&row.length===2) mix=s;
      else if(row.length===2&&row.includes('VA')&&(hasA||hasB)) intl=s;
      else if(row.length===1){ if(row[0]===elA||row[0]===elB) host=s; }
      else if(row.length!==1) ok=false;
    }
    if(!ok) continue;
    const base={name:api.phName(db,p), idx:p, ns, ncon, ratio, cons,
                liquid:/LIQUID|LIQ/.test(api.phName(db,p))};
    if(mix>=0){
      const iBc=cons[mix].indexOf(elB);
      const Yp=M._malloc(cons.reduce((a,r)=>a+r.length,0)*8);
      out.push(Object.assign(base,{kind:'sub', mix, iB:iBc, Yp}));
    } else if(host>=0&&intl>=0){
      // interstitial: one element sits alone on a host sublattice, the other mixes
      // against VA on an interstitial one (ferrite/austenite (FE)(C,VA) pattern)
      const hostEl=cons[host][0];
      const intEl=cons[intl][0]==='VA'?cons[intl][1]:cons[intl][0];
      if(!((hostEl===elA&&intEl===elB)||(hostEl===elB&&intEl===elA))) continue;
      const Yp=M._malloc(cons.reduce((a,r)=>a+r.length,0)*8);
      out.push(Object.assign(base,{kind:'int', host, intl,
        iInt:cons[intl].indexOf(intEl), hostIsA:hostEl===elA,
        a:ratio[host], b:ratio[intl], Yp}));
    }
  }
  return out;
}

function pdAlloyPoints(phs, T, n){
  const M=api.M, pts=[];
  for(const c of phs){
    if(c.kind==='int'){
      // interstitial: sample the same x grid; site fraction of the interstitial
      // element follows from the host/interstitial site counts (VA carries no atoms)
      for(let k=0;k<n;k++){
        const x=1e-4+(1-2e-4)*k/(n-1);
        const xInt=c.hostIsA?x:1-x;   // overall fraction of the interstitial element
        const y=(c.a*xInt)/(c.b*(1-xInt));
        if(!(y>0)||y>1-1e-9) continue;
        let off=0;
        for(let s=0;s<c.ns;s++){
          if(s===c.intl){ M.setValue(c.Yp+8*(off+c.iInt),y,'double');
                          M.setValue(c.Yp+8*(off+(1-c.iInt)),1-y,'double'); off+=2; }
          else { for(let i=0;i<c.ncon[s];i++) M.setValue(c.Yp+8*(off+i),1,'double'); off+=c.ncon[s]; }
        }
        pts.push([x, api.cefG(db,c.idx,c.Yp,T,1), c.liquid?'liq':'sol', c.name]);
      }
      continue;
    }
    // substitutional: only the mixing sublattice varies A<->B (1 atom each)
    for(let k=0;k<n;k++){
      const y=1e-4+(1-2e-4)*k/(n-1);
      let off=0;
      for(let s=0;s<c.ns;s++){
        if(s===c.mix){ M.setValue(c.Yp+8*(off+c.iB),y,'double');
                       M.setValue(c.Yp+8*(off+(1-c.iB)),1-y,'double'); off+=2; }
        else { M.setValue(c.Yp+8*off,1,'double'); off+=1; }
      }
      // per mole of atoms; the join coordinate equals the site fraction on the mixing subl
      pts.push([y, api.cefG(db,c.idx,c.Yp,T,1), c.liquid?'liq':'sol', c.name]);
    }
  }
  return pts;
}

function pdAlloyStoich(iA, iB){
  const M=api.M, nel=api.nEl(db), out=[];
  const elA=pdVary[iA].sym, elB=pdVary[iB].sym;
  let ia=-1, ib=-1;
  for(let e=0;e<nel;e++){ const nm=api.el(db,e); if(nm===elA) ia=e; if(nm===elB) ib=e; }
  const buf=M._malloc(nel*8);
  for(let i2=0;i2<api.nStoich(db);i2++){
    if(api.stDummy(db,i2)) continue;
    api.stElems(db,i2,buf); const v=readD(buf,nel);
    let others=0; for(let e=0;e<nel;e++) if(e!==ia&&e!==ib) others+=Math.abs(v[e]);
    const nA=ia>=0?v[ia]:0, nB=ib>=0?v[ib]:0, tot=nA+nB;
    if(others>1e-9||tot<=0) continue;
    out.push({idx:i2, name:api.stName(db,i2), xi:nB/tot, atoms:tot});
  }
  M._free(buf);
  return out;
}

function pdAlloyColumn(phs, sto, T, xiCells){
  const pts=pdAlloyPoints(phs, T, 90)
    .concat(sto.map(d=>[d.xi, api.stG(db,d.idx,T)/d.atoms, 'sol', d.name]));
  const H=pdBuildHull(pts);
  const hx=H.map(h=>h[0]);
  const cls=new Int8Array(xiCells);
  for(let c=0;c<xiCells;c++){
    const xi=(c+0.5)/xiCells;
    let k=0; while(k<hx.length && hx[k]<xi) k++;
    k=Math.min(Math.max(k,1),H.length-1);
    const a=H[k-1][2], b=H[k][2];
    cls[c] = (a==='liq'&&b==='liq') ? 0 : (a==='sol'&&b==='sol') ? 2 : 1;
  }
  let rL=NaN, lL=NaN;
  for(let k=0;k<H.length-1;k++){
    const a=H[k][2], b=H[k+1][2];
    if(a==='liq'&&b==='sol'){ const x=H[k][0]; if(isNaN(rL)||x>rL) rL=x; }
    if(a==='sol'&&b==='liq'){ const x=H[k+1][0]; if(isNaN(lL)||x<lL) lL=x; }
  }
  return {T, cls, rL, lL};
}
