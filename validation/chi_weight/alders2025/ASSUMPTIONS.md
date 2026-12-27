# Alders et al. (2025): what the paper does not print, and what is used instead

Written before any prediction is scored. The published values stay sealed
(`SEALED_HASHES.txt`); none of the choices below was made by comparing with them.

## Taken from the papers the model cites

| Gap | Used | Source |
|---|---|---|
| Z of the reciprocal NaMg/ClI quadruplet | Na 4.4308, Mg 6.3297, Cl 3.6923, I 3.6923 (neutral exactly) | MQM Part IV Eqs. 23-24, the default for unlisted reciprocal quadruplets; Alders et al. cite Part IV for the liquid |
| zeta | 2 Z_cation Z_anion / (Z_cation + Z_anion) of each unary quadruplet: Na-Cl 6, Na-I 6, Mg-Cl 4, Mg-I 4 | Lambotte and Chartrand (2011) Eq. A.4, as in the base case |
| Chi when both anions are present | Lambotte and Chartrand Eq. A.9 at weight w (the quantity tested), and its mirror image for the anion-binary terms | the post-2011 model (Michael, 30 November: a 2025 paper is taken as post-2011) |
| Eq. 17, Delta g^001 NaMg/ClCl(I) | -3000 Y_I added to Delta g NaMg/Cl2 (Y_I the coordination-equivalent fraction) | Part IV Eq. 46, last term, exponents 0, 0, 1 |
| Kohler/Toop | no effect: two ions per sublattice | |

## Readings of printed numbers, fixed by physics, not by any target

| Item | Printed | Used | Why |
|---|---|---|---|
| Cp form, d | Eq. 2 d T^2; Table 2 header d T | d T^2 | d ~ 1e-5; with d T, NaCl(s) Cp near 1000 K would be 53 J/(mol K) instead of 65 |
| Cp form, e | e T^(1/2) in both | e T^(-1/2) | with T^(1/2), MgCl2(s) Cp at 300 K is 6900 J/(mol K); with T^(-1/2) it is 71.4 |
| NaCl(l) Cp | two rows, both [1074-2500], the first the solid's | solid's row for 298-1074 K | the MgI2(l) pattern |
| NaI(l) Cp | one row [934-3400] | carried down to 298 K | with the solid's row NaI melts near 1300 K |
| Beyond a last printed range | not stated | last row carried on | |

With these, the four pure salts melt where their Table 2 ranges change: NaCl 1074.0 K, NaI
933.98 K, MgCl2 987.00 K, MgI2 905.99 K.

## Left open, varied in the predictions

| Gap | Variants |
|---|---|
| Eqs. 15, 16, Delta g^0 NaMg/ClI tagged (NaCl) and (NaI) | "constant": power 0 of X in Part IV Eq. 49, so -6000 in all; "first": the first-order coefficients of X_Na2/Cl2 and X_Na2/I2 |
| Anion-binary chi of Eqs. 13, 14 | "first": the first-written anion's A2/Y2 quadruplet in the numerator; "second": the other |
| Part IV Eq. 37 | Delta g deg_AB/XY in full ("printed") or half, as in the base case |
| Solid solutions | each printed solution on its own edge only, end members the Table 2 compounds, Eq. 18 on formula fractions with the Eq. 19-23 excess on charge-equivalent fractions, J per mole of formula; or no solid solubility. A positive lattice stability of a dissolved end member (not printed) lies between the two. |
| Na(Cl,I) | Eq. 21 included, or none (the paper says both) |
