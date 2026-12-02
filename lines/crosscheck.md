# Cross-check against the Atomic Line List and SDSS

Each line of lines.json against the nearest line of the same spectrum in the Atomic Line List 3.00b5 (P. A. M. van Hoof 2018, Galaxies 6, 63; CC BY 4.0; https://linelist.pa.uky.edu/newpage/), queried by tools/crosscheck_lines.py. Only the differences are kept here.

Largest difference: 0.0318 nm.

| id | spectrum | ours (nm) | ours minus theirs (nm) | scale |
|---|---|---|---|---|
| h-lyman-alpha | H I | 121.5667 | -0.0003 | vacuum |
| h-lyman-beta | H I | 102.5719 | -0.0003 | vacuum |
| h-lyman-gamma | H I | 97.2534 | -0.0003 | vacuum |
| h-lyman-limit | H I | 91.1751 | a series limit, not a line: not compared | |
| h-alpha | H I | 656.2794 | -0.0006 | air |
| h-beta | H I | 486.132 | -0.0005 | air |
| h-gamma | H I | 434.046 | -0.0003 | air |
| h-delta | H I | 410.1732 | -0.0003 | air |
| h-epsilon | H I | 397.007 | -0.0002 | air |
| h-8 | H I | 388.9047 | -0.0002 | air |
| h-9 | H I | 383.5382 | -0.0002 | air |
| h-10 | H I | 379.7896 | -0.0001 | air |
| h-balmer-limit | H I | 364.7017 | a series limit, not a line: not compared | |
| h-paschen-alpha | H I | 1875.1002 | -0.0008 | air |
| h-paschen-beta | H I | 1281.8073 | -0.0007 | air |
| h-paschen-gamma | H I | 1093.8091 | -0.0004 | air |
| h-paschen-delta | H I | 1004.9372 | -0.0001 | air |
| h-brackett-alpha | H I | 4051.1553 | -0.0027 | air |
| h-brackett-beta | H I | 2625.1498 | -0.0012 | air |
| h-brackett-gamma | H I | 2165.5281 | -0.0009 | air |
| h-pfund-alpha | H I | 7457.8211 | -0.0029 | air |
| he2-468 | He II | 468.5695 | -0.0015 | air |
| he2-164 | He II | 164.0416 | -0.0004 | vacuum |
| he2-30 | He II | 30.378 | -0.0002 | vacuum |
| he2-541 | He II | 541.1517 | -0.0003 | air |
| he1-388 | He I | 388.8649 | +0.0000 | air |
| he1-447 | He I | 447.1498 | +0.0009 | air |
| he1-492 | He I | 492.1931 | -0.0000 | air |
| he1-501 | He I | 501.5678 | +0.0000 | air |
| he1-587 | He I | 587.5615 | +0.0000 | air |
| he1-667 | He I | 667.8154 | +0.0002 | air |
| he1-706 | He I | 706.5176 | -0.0001 | air |
| he1-1083 | He I | 1083.0336 | -0.0004 | air |
| na1-d2 | Na I | 588.9951 | +0.0001 | air |
| na1-d1 | Na I | 589.5924 | +0.0000 | air |
| mg1-b4 | Mg I | 516.7321 | -0.0000 | air |
| mg1-b2 | Mg I | 517.2684 | -0.0000 | air |
| mg1-b1 | Mg I | 518.3604 | -0.0000 | air |
| mg2-k | Mg II | 279.5528 | +0.0000 | air |
| mg2-h | Mg II | 280.2705 | +0.0000 | air |
| k1-766 | K I | 766.4911 | +0.0000 | air |
| k1-769 | K I | 769.8974 | -0.0000 | air |
| ca1-422 | Ca I | 422.6728 | +0.0000 | air |
| ca2-k | Ca II | 393.3663 | +0.0000 | air |
| ca2-h | Ca II | 396.8469 | +0.0000 | air |
| ca2-849 | Ca II | 849.8023 | +0.0003 | air |
| ca2-854 | Ca II | 854.2091 | +0.0001 | air |
| ca2-866 | Ca II | 866.2141 | +0.0001 | air |
| fe1-527 | Fe I | 526.9537 | -0.0000 | air |
| fe1-438 | Fe I | 438.3545 | +0.0000 | air |
| fe1-430 | Fe I | 430.7902 | +0.0000 | air |
| fe1-382 | Fe I | 382.0425 | -0.0000 | air |
| sr2-407 | Sr II | 407.7709 | none within 0.1 nm | |
| ba2-455 | Ba II | 455.4029 | none within 0.1 nm | |
| o3-5007 | [O III] | 500.6843 | +0.0000 | air |
| o3-4959 | [O III] | 495.8911 | +0.0000 | air |
| o3-4363 | [O III] | 436.3209 | +0.0000 | air |
| o1-5577 | [O I] | 557.7339 | +0.0000 | air |
| o1-6300 | [O I] | 630.0304 | +0.0000 | air |
| o1-6364 | [O I] | 636.3776 | +0.0000 | air |
| o2-3726 | [O II] | 372.6042 | +0.0010 | air |
| o2-3729 | [O II] | 372.8794 | -0.0021 | air |
| n2-6583 | [N II] | 658.3454 | -0.0006 | air |
| n2-6548 | [N II] | 654.8052 | +0.0012 | air |
| s2-6716 | [S II] | 671.6467 | +0.0027 | air |
| s2-6731 | [S II] | 673.0847 | +0.0027 | air |
| ne3-3869 | [Ne III] | 386.8752 | -0.0318 | air |

## Against SDSS

SDSS's table of air and vacuum wavelengths of common transitions (https://sdss.org/dr18/tutorials/conversions), air wavelengths.

| id | SDSS name | ours, air (nm) | ours minus SDSS (nm) |
|---|---|---|---|
| h-beta | H-beta | 486.132 | -0.0005 |
| o3-4959 | [O III] | 495.8911 | +0.0000 |
| o3-5007 | [O III] | 500.6843 | +0.0000 |
| n2-6548 | [N II] | 654.8052 | +0.0002 |
| h-alpha | H-alpha | 656.2794 | -0.0007 |
| n2-6583 | [N II] | 658.3454 | +0.0004 |
| s2-6716 | [S II] | 671.6467 | +0.0027 |
| s2-6731 | [S II] | 673.0847 | +0.0027 |
