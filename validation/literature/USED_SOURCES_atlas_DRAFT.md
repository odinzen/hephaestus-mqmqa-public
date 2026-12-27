# Sources behind data/slag5/CaO-FeO-MgO-Al2O3-SiO2.dat (what the repository files say)

Built from the PROVENANCE / RULE / ENDMEMBER_RULE files of the 22 builder folders plus data/gas, and a glance at the author-year csv files. Nothing outside the repository was consulted, and no sealed paper was opened or searched for.

Groups: A = fitted or set a parameter. B = opened and scored, never fitted (no longer blind). C = named as left out, unopened, sealed, not used, cited only, or "wanted, not on the shelf" (reason quoted).
Entry format: `G | authors year (variants) | where cited | what it supplied`. Folder names are under data/. "R&H" = Robie & Hemingway 1995.

## Group A: fitted or parameter-setting

A | Abdul et al. 2023 (CC-BY) | cao-sio2 | CaO-SiO2 invariants fitted, compound calorimetry
A | Adamkovicova (no year given) | cao-sio2 | compound fusion data
A | Alper, McNally, Ribbe & Doman 1962, J. Am. Ceram. Soc. 45, 263 | mgo-al2o3 | liquidus, eutectic, spinel melting, periclase solidus fitted; spinel-with-MgO at 1680 C (31 wt% MgO) held out inside the same paper
A | Bjorkman 1985, Calphad 9, 271 (digitized Fig 3 symbols) | feo-sio2 | 23 a(FeO) points; its below-1650 K FeO(l) method (not its parameters)
A | Bodsworth 1959, J. Iron Steel Inst. 193, 13 | feo-sio2 (via Bjorkman) | a(FeO) at 1578 K
A | Schuhmann & Ensio 1951, JOM 3, 401 | feo-sio2 (via Bjorkman) | a(FeO) at 1590 K
A | Distin et al. 1971 | feo-sio2 (via Bjorkman ref 26) | a(FeO) at 2153 K, entropy lever. (fe-o lists it as on the shelf, not modelled.)
A | Bonnickson 1955, J. Phys. Chem. 59, 220 | cao-al2o3 (CaAl2O4 heat content, fitted); mgo-al2o3 (MgAl2O4 check, within 0.6 kJ); cao-mgo-al2o3 (Ca12Al14O33 shift basis) | drop-calorimetry heat contents
A | Bowen & Andersen 1914 (also "Bowen-Andersen 1914") | mgo-sio2 | forsterite melting 2163 K, eutectic 2123 K, Table I quench brackets
A | Bowen 1914 (CaO-MgO-SiO2, bowen1914_liquidus.csv) | mgo-sio2 (joint3 fit), cao-feo-mgo-sio2 | 40 liquidus points fitting the CaO-MgO-SiO2 terms (also the old 11.52 kJ CaO-MgO term)
A | Bowen & Greig 1924 | al2o3-sio2 | quench brackets, cristobalite-mullite eutectic, mullite liquidus
A | Bowen & Schairer 1932, Am. J. Sci. 24, 177 | feo-sio2 | Table 1, 12 iron-saturated liquidus points (two rows corrected 2026-11-26); Fig 4 two-liquid point via Greig. See conflict 4
A | Bowen & Schairer 1935 (Table I, 37-38 points) | mgo-sio2 (joint3), feo-mgo-sio2, olivine-opx | FeO-MgO-SiO2 liquidus used in the fit that set the three FMS terms. See conflict 4
A | Charlu, Newton & Kleppa 1975, GCA 39, 1487 (also "Charlu-Newton-Kleppa") | mgo-sio2, mgo-al2o3-sio2 | formation enthalpies from the oxides: forsterite, enstatite, sapphirine, cordierite, spinel. Disagrees with the shipped spinel and cordierite (mgo-al2o3-sio2, slag5)
A | Charlu, Newton & Kleppa 1981, GCA 45, 1609 | slag5 | Table 2, solution enthalpies of eleven synthetic gehlenite-akermanite melilites; set the two melilite mixing terms (MELILITE_RULE.md, 2026-12-25)
A | Chase 1998, NIST-JANAF | cao-sio2, mgo-sio2, feo-sio2, others | fusion data, MgO Cp, FeO and SiO2 fusion
A | Chatillon-Colinet et al. 1983, GCA 47, 1597 | olivine-opx | mixing and disordering enthalpy (scored; mixing -2.8 sigma)
A | Cox, Wagman & Medvedev 1989 (CODATA; "Medvedev 1989") | mgo-sio2, cao-al2o3 | oxide dHf, S298
A | Coughlin 1956 | cao-al2o3, cao-mgo-al2o3 | formation enthalpies from oxides of calcium aluminates
A | CRC Handbook (CaO Tm 2572 C) | cao-sio2, cao-al2o3 | CaO melting point 2845 K
A | Darken & Gurry 1945 (Tables II-VIII, XII, p. 1401-1411) and 1946 (Tables I-IV) | fe-o | wustite, magnetite, liquid O/Fe, boundaries, melting (journal not stated in the file). Table V C (CO2-H2 2.23) and 1946 Table VII held out
A | de Aza et al. 1999, Tables III-V (deaza_1999.csv) | cao-mgo-al2o3 | 12 two-solid liquids plus invariants, set the three CaO-MgO-Al2O3 terms and Ca3MgAl4O10
A | Majumdar 1964 (quoted by de Aza: E1, E2, E3, P2) | cao-mgo-al2o3 | invariant points fitted
A | Lee, Park & Jung 2023, Table I (lee_park_jung_2023.csv) | cao-mgo-al2o3 | six lime-periclase co-saturated glasses
A | Dieckmann 1982 | fe-o | magnetite defect constants (his fitted curves, not his points)
A | Doman, Barr, McNally & Alper 1963, J. Am. Ceram. Soc. 46, 313 | cao-mgo, cao-mgo-al2o3 (edge only), slag5 | subsolidus gap, solidus solubilities, eutectic fitted; Table II liquidus (80/40/20 wt% CaO) held out. See conflict 5
A | Elliott 1955, JOM 7, 485, Fig 4 (elliott_1955_fig4.csv, traced) | cao-feo-sio2 | iso-activity curves of FetO at 1873 K fitted (73 points); Fig 1 not used in cao-feo
A | Elrefaie & Smeltzer 1983, Metall. Trans. B 14, 85 | feo-al2o3, spinel | solubilities (Al2O3 in wustite, Fe in alumina) fitted; EMF compared, not fitted; 1573 K left out
A | Emmett & Schultz (via Darken & Gurry) | fe-o | eutectoid at 560 C
A | Fischer & Hoffmann 1956, Arch. Eisenhuettenwes. 27, 343 | feo-al2o3 | liquidus, eutectics, hercynite melting; samples 14, 16, 18, 20, 22 left out but looked at, "not a clean held-out test"
A | Fujii, Nagasaka & Hino 2000, ISIJ Int. 40, 1059 | mgo-al2o3 | spinel boundaries 1700/1800/1900 K fitted; 1873 K and Table 5 activities held out; Table 2 compared
A | Geiger 1988 | cao-al2o3 | CaAl4O7 dHf_ox, hibonite entropy
A | Greig 1927, Am. J. Sci. 14, 479 | cao-sio2, mgo-sio2, feo-sio2 | silica-rich two-liquid dome, conjugate liquids, cristobalite liquidus
A | Hageman & Oonk 1986; Ol'shanskii 1951; Warshaw (no year); Toropov & Bondar (no year) | mgo-sio2 | two-liquid binodal from five studies (with Greig)
A | Belmonte 2017 | mgo-sio2 | consolute 2240 K
A | Hahn & Muan 1962 (as reproduced by Nafziger & Muan) | magnesiowustite | FeO and MgO activities
A | Jerebtsov & Mikhailov 2001, Ceram. Int. 27, 25 | cao-al2o3, cao-al2o3-sio2 | dry DTA invariants and fusion heats
A | Kay & Taylor 1960, Trans. Faraday Soc. 56, 1372 | cao-sio2, cao-al2o3-sio2 | a(SiO2) by gas-slag equilibrium (24 points in ternary)
A | King 1955 | cao-al2o3, mgo-al2o3 | MgAl2O4 entropy 80.63 shipped; calcium aluminate entropies (MLIP comparison)
A | Larson & Chipman 1954, JOM 6, 759, Fig 5 | cao-feo | a(FeO) along iron saturation, lime-saturated liquid at 1823 K (5 + 1 points)
A | McHale, Navrotsky & Perrotta 1997, J. Phys. Chem. B 101, 603, Fig 6 (replots Navrotsky et al. 1986, J. Am. Ceram. Soc. 69, 418) | mgo-al2o3 | defect-spinel heats of solution, sets Al8/3O4 enthalpy
A | Nafziger & Muan 1967, Am. Mineral. 52, 1364 | feo-mgo-sio2 (solidus), olivine-opx (tie-lines), magnesiowustite (Table 9) | solidus, olivine-pyroxene tie-lines, magnesiowustite activities
A | Navrotsky & Kleppa 1968, J. Inorg. Nucl. Chem. 30, 479 (and 1966, Inorg. Chem. 5, 192) | mgo-al2o3, spinel | MgAl2O4 dHf_ox -36.4845 kJ, shipped unchanged
A | Richet, Leclerc & Benoist 1993, GRL, doi 10.1029/93GL01836 ("Leclerc & Benoist 1993") | mgo-sio2 | forsterite fusion enthalpy 142 +- 14 kJ
A | de Koker & Stixrude 2009 | mgo-sio2 | prior on MgO(l) heat capacity excess (17.7 +- 15 J/K)
A | Robie 1982 | mgo-sio2 | S298 of forsterite
A | Robie & Hemingway 1995, USGS Bull. 2131 (also "Robie-Hemingway") | nearly every folder | endmember and compound Gibbs functions (silicates, olivine, pyroxenes, mullite, anorthite, gehlenite, cordierite, akermanite, merwinite, monticellite, wustite, hematite, magnetite, quartz)
A | Rankin & Wright 1915, Am. J. Sci. 39, 1 ("Wright 1915") | cao-al2o3-sio2 (84 liquidus points, fitted), cao-al2o3 v0.1 and al2o3-sio2 v0.1 (superseded) | ternary liquidus; the old CaO-Al2O3 invariants
A | Shepherd, Rankin & Wright 1909, Am. J. Sci. 28, 293 (list line "Rankin & Wright 1909") | cao-al2o3 | liquidus points where the liquid is stable; no MgO-Al2O3 data (mgo-al2o3)
A | Rankin & Merwin 1916, J. Am. Chem. Soc. 38, 568 | mgo-al2o3 (spinel + corundum eutectic temperature, 40 K sigma, fitted), cao-mgo-al2o3 (rule 1 fitted six invariants, superseded) | classed A here because a number was fitted; slag5 and cao-mgo-al2o3 rule 2 call it held out. See conflict 1
A | Keith & Schairer 1952 (keith_schairer_1952.csv) | mgo-al2o3-sio2 | three invariants with compositions (X, N, W) fitted for sapphirine entropy and the Mg-Si-with-Al term; the ten quench runs are held out. See conflict 2
A | Saxena & Ghose 1971, Am. Mineral. 56, 532 | olivine-opx | Fe on M1/M2, 29 samples
A | Bohlen, Essene & Boettcher 1980, EPSL 47, 1 (list line "Essene & Boettcher 1980") | olivine-opx | ferrosilite = fayalite + quartz
A | Schurmann & Kraume 1976, Arch. Eisenhuettenwes. 47, 327, Fig 2a | cao-feo (refit 2026-11-28), slag5 | 27 calciowustite/lime liquidus points
A | SGTE, Dinsdale 1991 (via espei.refdata) | cao-feo, fe-o, feo-sio2 | pure Fe, GHSERFE
A | Stolyarova, Shornikov, Ivanov & Shultz 1991, J. Electrochem. Soc. 138, 3710 | cao-sio2 | KEMS a(CaO), a(SiO2), down-weighted outlier
A | Taniguchi, Morita & Sano 1997, ISIJ Int. 37, 956 (Table 5 sample 401, Fig 4 three points) | cao-feo-al2o3, slag5 | a(FeO) that set the two CaO-FeO-Al2O3 terms (rule 2)
A | Thieblot, Tequi & Richet 1999, Am. Mineral. 84, 848 (list line "Tequi & Richet 1999") | mgo-sio2, olivine-opx | enstatite heat capacity above 800 K
A | Tiberg & Muan 1970, Metall. Trans. 1, 435 | cao-feo | solid miscibility gap at 1373 K, calciowustite a(FeO), liquid at 1373 K
A | Timucin & Morris 1970, ASTM STP 472, 25, Fig 5 | cao-feo | lime limit with liquid and iron, 1473-1673 K
A | TKV evaluation (chem.msu.ru) | spinel, feo-al2o3 | hercynite dHf, S298, Cp
A | Wood & Kleppa 1981, GCA 45, 529 | olivine, olivine-opx | forsterite-fayalite excess enthalpy
A | Zaitsev, Litvina, Lyakishev & Mogutnov 1997, J. Chem. Soc. Faraday Trans. 93, 3089 | cao-al2o3-sio2 | 21 KEMS a(SiO2) points fitted from v0.3
A | Barin 1995 / Barin & Platzki 1995 | cao-al2o3 (S298 of aluminates, corundum fusion Tm 2327 K, dHfus 111.085 kJ taken from Barin sheets), cao-sio2 ("cross-check only") | thermochemical tables. See conflict 3
A | GRI-Mech 3.0, Smith et al. (via Cantera, data/gas/nasa_gas.dat) | gas, fe-o, cao-feo-al2o3 | O2 and CO/CO2/H2/H2O thermochemistry, converts Eissa and Darken-Gurry atmospheres
A | Gronvold & Sveen 1974; Gronvold & Samuelsen 1975; Coughlin et al. 1951 | fe-o | indirect: the heat capacities and contents R&H builds on (named "on the shelf")
A | Phillips & Muan 1960 | fe-o | hematite-over-magnetite stability rows (fitted constraint); the ~16 atm eutectic point held out. See conflict 6

## Group B: opened and scored, never fitted

B | Allen & Snow 1955, JACerS 38, 264, Table V | cao-feo (blind test on the 2026-11-18 parameters, "opened after the parameters were fixed"), slag5 | 13 liquidus points on CaO-FeO; scored, wustite liquidus about 110 K high. Elsewhere called sealed. See conflict 7
B | Bowen, Schairer & Posnjak 1933 | cao-feo-sio2, cao-feo-mgo-sio2 | CaO-FeO-SiO2 liquidus (85) and solidus (15) scored 1 Dec 2026, "open since 16 November", "not blind". Elsewhere called sealed. See conflict 7
B | Gurry & Darken 1950, JACS 72, 3906, Fig 1 (from Fetters & Chipman 1940) | cao-feo | lime liquidus at 1873 K, x_FeO 0.472; +2.0, then +6.5 sigma after refit
B | Johnson & Muan 1967 (read only through Timucin & Morris Fig 6) | cao-feo | lime limit at 1363 K, a(FeO) 0.79, a(CaO) 0.94
B | Atlas & Sumida 1958, J. Am. Ceram. Soc. 41, 150, Table VII | feo-al2o3 | first liquid at 1330 C, "not fitted"; same eutectic as the fitted Fischer & Hoffmann one
B | Fischer & Hoffmann 1955 (feo-al2o3 cites Arch. Eisenhuettenwes. 26, 43; mgo-al2o3 cites 26, 63, Tafel 6) | feo-al2o3 (EMF range, "check only, never fitted"), mgo-al2o3 (spinel + corundum boundary at 1500 C, held out) | possibly two different papers with one year; the pages differ in the files
B | Eissa et al. 1996, ISIJ Int. 36, 512 (eissa_1996_table1.csv) | cao-feo-al2o3 | nine a(FeO) rows; fitted only in rule 1 (not shipped), reported not fitted in rule 2
B | Dachs & Geiger 2007, Am. Mineral. 92, 699 | olivine | W_H 5.3 +- 1.7 kJ cross-check, "not fitted"
B | Williams 1972, EPSL 15, 296 | olivine | activity-composition cross-check, not fitted
B | von Seckendorff & O'Neill 1993 | olivine-opx | K_D cross-check
B | Jacob, Dasgupta & Waseda 1999, Z. Metallkd. 90, 486 | cao-feo | dicalcium ferrite energy for the ferrite stability check
B | Klemme & Ahrens 2007, Phys. Chem. Miner. 34, 59 | mgo-al2o3 | MgAl2O4 entropy 80.9 J/K, check
B | Sjoden, Seetharaman & Staffansson 1986, Metall. Trans. B 17, 179 | fe-o (91 held-out EMF points), feo-al2o3 (comparison) | Fe/FexO oxygen potential
B | Holmes, O'Neill & Arculus 1986 (Table 3) | fe-o | segmented Fe/FexO fit, held out
B | Giddings & Gordon 1973; Bryant & Smeltzer 1969 (as adopted by Dieckmann 1982, Eqs 23-24) | fe-o | wustite/magnetite and magnetite/hematite log a(O2), held out; the papers themselves are on the wanted list
B | Wu et al. 1993 (as quoted for the Bowen-Schairer peritectic and olivine solidus; FactSage-lineage comparison) | feo-mgo-sio2 | comparison values only

## Group C: left out, unopened, sealed, cited only, or not on the shelf

C | Ohta & Suito 1996 | cao-mgo-al2o3 (PROVENANCE "sealed for the slag blind test"; RULE.md "unopened until Michael says whether it is the sealed paper"), slag5 | sealed; its activity data are the one ternary activity source
C | Fujisawa & Sakao 1977 | not named in any builder file | nothing recorded
C | Zhao, Jak & Hayes 1999, Metall. Mater. Trans. B 30B, 597 | cao-feo-al2o3 | "still sealed or unopened", every melt holds SiO2
C | Jang 2016 thesis, UQ, doi 10.14264/uql.2016.1042 | cao-feo-al2o3 | same
C | Cheng 2021; Nikolic 2008; Phillips 1958 | cao-feo-sio2 | "sealed and not opened" (round 2)
C | Hidayat et al. 2012 (two papers); Phillips & Muan 1959 | cao-feo-sio2 | run at 1e-5 to 1e-9 atm O2 or in air, ferric iron the file lacks, wait for the ferric-iron step
C | Schairer & Osborn 1950 | cao-feo-sio2 | crystallizes melilite, which the solids lack
C | Hino et al. 1993 | cao-mgo-al2o3 | lime-crucible melts total 90-102 wt%, "contaminated" per Lee et al.
C | Ramakrishna Rao (point 1) | cao-mgo-al2o3 | superseded by de Aza's point 2
C | Shornikov 2011 | cao-mgo-al2o3 | "tabulates no activities"
C | Glushko (Ca3MgAl4O10 at 1960 K) | cao-mgo-al2o3 | check listed, not yet run
C | Rankin & Merwin 1918; Osborn & Muan | mgo-al2o3-sio2 | not on the shelf
C | de Aza part II; Goebbels 1995; Iyi 1995 | cao-mgo-al2o3 | not on the shelf, so Ca2Mg2Al28O46 and CaMg2Al16O27 not modelled
C | Allibert 1981 | cao-al2o3 | "paywalled and not yet in the set"
C | Nurse, Welch & Majumdar 1965, Trans. Br. Ceram. Soc. 64, 409 | cao-al2o3, cao-al2o3-sio2 | cited as the reason C12A7 is wet-only; not data
C | Aksay & Pask; Klug et al. | al2o3-sio2 | mullite melting positions, reported not fitted
C | Ozturk & Fruehan 1987 (list line "Fruehan 1987") | cao-al2o3-sio2 | "paywalled and unread"
C | Poschmann Eq. 25-26 | cao-al2o3-sio2, others | method
C | Pelton et al. 2000, 2001; Wu, Eriksson & Pelton 2004; Decterov & Pelton 2002; Wu et al. 1993 (ISIJ Int. 33, 26) | cao-sio2, mgo-sio2 | MQM method only, "none of their fitted parameters are used"
C | Pedone et al. 2006 | cao-sio2/_classical | MD cross-check potential, no fit
C | Rein-Chipman, Baird-Taylor | cao-sio2 | named as what Abdul compares to, not used
C | Fetters & Chipman 1940; Taylor & Chipman; Winkler & Chipman; Fischer & Fleischer 1961; Hahn 1960 thesis; Timucin thesis | cao-feo, cao-feo-sio2 | "papers wanted (not on the shelf)", reached only through other papers' figures
C | Larson & Chipman 1953 Tables I-III | fe-o | omitted from the printed paper
C | Navrotsky et al. 1986 (original) | mgo-al2o3 | wanted; used only from McHale's replot
C | Roy, Roy & Osborn 1953; Lejus 1964; Whitney & Stubican 1971; Shirasuka 1974; Viertel & Seifert 1980; Henriksen & Kingery 1979; Rosen & Muan 1966; Tretjakow & Schmalzried 1965; Wood, Kirkpatrick & Montez 1986; Millard 1992; Chamberlin 1995; O'Neill & Navrotsky 1983 | mgo-al2o3 | wanted list or cited for what is not modelled (inversion)
C | Klemme & van Miltenburg 2003; Chan et al.; Oelsen & Heynert 1955; McIntosh, Rait & Hay 1937 | feo-al2o3, spinel | wanted, not on the shelf
C | Muan 1955; Schuhmann et al. 1953; Michal & Schuhmann 1952; Phillips & Muan 1958 | fe-o | Fe3+ design note only
C | Fischer & Schumacher 1978 | fe-o | oxygen in liquid iron, "not modelled"
C | Elliott 1955 Fig 1 / Timucin & Morris Fig 4 | cao-feo | "Not used", MgO lumped with CaO; compiled diagram of unstated source

## Counts

Table rows: A 67, B 16, C 29 (a row sometimes lists several papers that share a role).

## Groups A and B missing from validation/literature/USED_SOURCES.txt (79 lines)

Matched as present (variant spellings): Abdul, Bjorkman, Bodsworth, Bonnickson, Bowen & Andersen, Bowen 1914, Bowen & Greig, Bowen & Schairer 1932 and 1935, Charlu-Newton-Kleppa, Chase, Chatillon-Colinet, Coughlin, Dachs & Geiger, Dinsdale, Distin, Geiger, Greig, Hageman & Oonk, Hahn & Muan, Jerebtsov & Mikhailov, Kay & Taylor, King, Koker & Stixrude, Leclerc & Benoist (Richet 1993), Medvedev 1989 (CODATA), Nafziger & Muan, Navrotsky & Kleppa 1968, Ol'shanskii, R&H, Robie 1982, Saxena & Ghose, Schuhmann & Ensio, Seckendorff & O'Neill, Stolyarova, Barin, Belmonte, Williams, Wood & Kleppa, Zaitsev, Rankin & Wright 1915, "Essene & Boettcher 1980" (= Bohlen, Essene & Boettcher), "Tequi & Richet 1999" (= Thieblot, Tequi & Richet).

Missing (A):
- Adamkovicova; Alper et al. 1962; CRC Handbook; Darken & Gurry 1945 and 1946; de Aza et al. 1999; Majumdar 1964; Lee, Park & Jung 2023; Dieckmann 1982; Doman et al. 1963; Elliott 1955; Elrefaie & Smeltzer 1983; Emmett & Schultz; Fischer & Hoffmann 1956; Fujii, Nagasaka & Hino 2000; Larson & Chipman 1954; McHale, Navrotsky & Perrotta 1997 (and Navrotsky et al. 1986); Rankin & Merwin 1916; Keith & Schairer 1952; Schurmann & Kraume 1976; Taniguchi, Morita & Sano 1997; Tiberg & Muan 1970; Timucin & Morris 1970; TKV evaluation; Warshaw; Toropov & Bondar; Phillips & Muan 1960; GRI-Mech 3.0; Gronvold & Sveen 1974, Gronvold & Samuelsen 1975, Coughlin et al. 1951.
- Shepherd, Rankin & Wright 1909 is present only as "Rankin & Wright 1909" (the list line looks like a mis-citation of the same paper).

Missing (B): Allen & Snow 1955; Bowen, Schairer & Posnjak 1933; Gurry & Darken 1950 (and Fetters & Chipman 1940 behind it); Johnson & Muan 1967; Atlas & Sumida 1958; Fischer & Hoffmann 1955; Eissa et al. 1996; Jacob, Dasgupta & Waseda 1999; Klemme & Ahrens 2007; Sjoden et al. 1986; Holmes et al. 1986; Giddings & Gordon 1973; Bryant & Smeltzer 1969; Wu et al. 1993. (Dachs & Geiger, Williams, von Seckendorff & O'Neill are on the list already.)

Group C entries on the old list: Allibert 1981 (paywalled, not used).

## Conflicts between files on fitted versus held out

1. Rankin & Merwin 1916.
   - slag5/PROVENANCE.md: "Rankin & Merwin quench runs, 53 compositions ... Held out".
   - cao-mgo-al2o3/assessment/RULE.md rule 1: "Fitted: the six invariant points only"; PROVENANCE "Rule 1 fitted the six Rankin and Merwin invariants ... superseded".
   - mgo-al2o3/PROVENANCE.md: "Spinel + corundum eutectic 1925 C | Rankin & Merwin 1916 ... | fitted (temperature only)" while the same paper's spinel melting and MgO-side eutectic are "held out".
2. Keith & Schairer 1952. slag5 "Held out ... quench runs, 10 melts"; mgo-al2o3-sio2/PROVENANCE.md fits their invariants X, N, W ("fitted to the three invariants with compositions"). Same paper, two roles (invariants fitted, quench runs held out). The printed result "held out: quench-run liquidus ... RMS 10 K" is after a term chosen on those invariants, as RULE.md rule 4 says.
3. Barin & Platzki 1995. cao-sio2/PROVENANCE.md: "used only to confirm the open values agree ... never transcribed as a parameter". cao-al2o3/PROVENANCE.md: "Fusion from the Barin 1995 corundum sheet", S298 of aluminates "(Barin p.445)", "(Barin)", and cao-al2o3 is a builder the five-oxide file imports (AlO1.5 liquid and corundum).
4. Bowen & Schairer 1935. feo-mgo-sio2/PROVENANCE.md: "Bowen & Schairer 1935 is a validation target only" and "Validation ... Liquidus against Bowen & Schairer 1935 Table I", but the same file says the three ternary terms "were fitted on 2026-10-05 ... against Bowen & Schairer (1935) Table I and the Nafziger & Muan (1967) solidus", and mgo-sio2 lists the 37-point FeO-MgO-SiO2 liquidus in the three-way fit. olivine-opx also scores it ("26 of 37 primary phases right"). Bowen & Schairer 1932 is likewise partly a fit source (twelve liquidus rows) though feo-sio2 calls everything fitted.
5. Doman 1963. cao-mgo: eutectic and solidus fitted, liquidus held out. slag5 table lists only "CaO-MgO edge | Doman liquidus, 3 points" as held out, and its edge table says the edge is "on Doman et al. 1963". cao-mgo/PROVENANCE.md adds that the adopted design "was chosen after a held-out failure, so the error is a left-out check, not a clean prediction".
6. Phillips & Muan 1960. fe-o/PROVENANCE.md has it as a fitted stability constraint (18 rows, "met") and as a held-out eutectic (+16 K).
7. Sealed papers that the files also say were opened.
   - Allen & Snow 1955: cao-feo/PROVENANCE.md "blind test, opened after the parameters were fixed", scored (wustite liquidus 110 K high), and a diagnostic refit "fitted after the blind test had been seen"; the same file then says "that paper is now a sealed source, scored only through the collector". cao-feo/assessment/RULE.md: "Allen and Snow 1955 stays sealed". cao-feo-sio2 RULE and PROVENANCE: "Sealed, not opened: ... Allen and Snow 1955".
   - Bowen, Schairer & Posnjak 1933: cao-feo-sio2/assessment/RULE.md "Sealed, not opened" and item 6 "scored only through the round-1 literature test"; cao-feo-sio2/PROVENANCE.md "Sealed and not opened" in Data but a later section "Scored against Bowen, Schairer and Posnjak 1933 (1 December, not blind) ... open since 16 November". cao-feo-mgo-sio2/PROVENANCE.md: "round 1 of the held-out test, re-run on 1 December, not blind". slag5/ENDMEMBER_RULE.md still says "every sealed paper (the slag blind test, round 1 and round 2) stays sealed". slag5/PROVENANCE.md says the blind test "has not been run".
8. Ohta & Suito 1996. cao-mgo-al2o3/PROVENANCE.md calls it "sealed for the slag blind test"; RULE.md rule 2 says "unopened until Michael says whether it is the sealed paper". The one-activity-source remark ("The one activity source on the shelf is sealed") implies it was identified.
9. Fischer & Hoffmann 1955. feo-al2o3 cites Arch. Eisenhuettenwes. 26, 43 (EMF check) and mgo-al2o3 cites 26, 63, Tafel 6 (held-out spinel/corundum point). May be one paper with a page typo or two papers; grouped under one entry above.
10. Elrefaie & Smeltzer 1983. feo-al2o3 fits its solubilities; spinel/PROVENANCE.md says "compared, not used" for its EMF; a rule line "the EMF compared, not fitted (Michael 2026-11-23)". Consistent for the EMF, listed because a reader of spinel alone would see only "not used".
11. Hidden within A: older fits superseded but their data entered an earlier shipped value (Rankin & Wright 1915 invariants in cao-al2o3 v0.1 and al2o3-sio2 v0.1; Greig in feo-sio2 as extrapolation, sigma 10 K).
