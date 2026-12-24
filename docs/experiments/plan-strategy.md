# Planning strategy comparison

Model: qwen3.5:4b. Block 2500 characters, whole 6000. Planning only; no questions written. 3 run(s) per cell; each cell shows the mean and, in brackets, the lowest to highest run.

Strategies: `blocks` (default), `repair` (blocks, then a second look at untouched stretches), `whole` (6,000-character pieces).

## Summary

| file | chars | strategy | ideas | expected ideas found | covered | calls | seconds | tokens read |
|---|---|---|---|---|---|---|---|---|
| sample_a_facts.txt | 1746 | blocks | 15 (15-15) | 14 (14-14) of 14 | 88 (88-88)% | 1 (1-1) | 29 (28-30) | 550 (550-550) |
| sample_a_facts.txt | 1746 | repair | 14 (13-17) | 13 (12-14) of 14 | 83 (75-100)% | 2 (1-2) | 28 (25-32) | 779 (550-907) |
| sample_a_facts.txt | 1746 | whole | 14 (11-16) | 13 (10-14) of 14 | 81 (62-94)% | 1 (1-1) | 27 (21-31) | 550 (550-550) |
| sample_long.txt | 6359 | blocks | 44 (43-45) | 36 (36-37) of 49 | 68 (66-69)% | 4 (4-4) | 92 (88-95) | 2949 (2912-3013) |
| sample_long.txt | 6359 | repair | 48 (47-49) | 39 (38-40) of 49 | 73 (73-74)% | 5 (4-7) | 101 (99-103) | 3465 (3018-4350) |
| sample_long.txt | 6359 | whole | 28 (27-29) | 23 (23-24) of 49 | 42 (40-44)% | 2 (2-2) | 57 (53-62) | 1780 (1780-1780) |
| sample_long_chem.txt | 3992 | blocks | 30 (27-32) | 20 (19-20) of 20 | 81 (73-86)% | 2 (2-2) | 66 (61-71) | 1544 (1533-1557) |
| sample_long_chem.txt | 3992 | repair | 31 (29-32) | 20 (19-20) of 20 | 83 (78-86)% | 2 (2-2) | 65 (60-69) | 1556 (1533-1577) |
| sample_long_chem.txt | 3992 | whole | 29 (27-33) | 20 (19-20) of 20 | 79 (73-89)% | 3 (1-4) | 104 (60-131) | 2126 (1126-2626) |
| sample_long_history.txt | 3907 | blocks | 23 (21-26) | 15 (14-16) of 18 | 69 (62-78)% | 2 (2-2) | 49 (45-55) | 1385 (1379-1388) |
| sample_long_history.txt | 3907 | repair | 23 (21-27) | 14 (13-17) of 18 | 73 (66-81)% | 4 (2-6) | 54 (51-60) | 2181 (1380-2751) |
| sample_long_history.txt | 3907 | whole | 12 (10-15) | 10 (8-13) of 18 | 36 (31-47)% | 1 (1-1) | 25 (22-32) | 1039 (1039-1039) |
| sample_long_mixed.txt | 9769 | blocks | 54 (52-55) | 41 (39-42) of 50 | 63 (61-64)% | 5 (5-5) | 122 (121-123) | 4045 (4023-4088) |
| sample_long_mixed.txt | 9769 | repair | 64 (63-67) | 45 (43-47) of 50 | 76 (73-79)% | 5 (5-5) | 147 (143-149) | 4131 (4123-4145) |
| sample_long_mixed.txt | 9769 | whole | 48 (47-49) | 37 (34-38) of 50 | 57 (55-58)% | 3 (2-5) | 119 (98-158) | 2973 (2527-3864) |

## Every run

| run | file | strategy | ideas | expected found | covered | calls | cut-off kept | dropped | seconds |
|---|---|---|---|---|---|---|---|---|---|
| 1 | sample_a_facts.txt | blocks | 15 | 14/14 | 88% | 1 | 0 | 0 | 30 |
| 1 | sample_a_facts.txt | repair | 17 | 14/14 | 100% | 1 | 0 | 0 | 32 |
| 1 | sample_a_facts.txt | whole | 11 | 10/14 | 62% | 1 | 0 | 0 | 21 |
| 1 | sample_long.txt | blocks | 43 | 36/49 | 66% | 4 | 0 | 0 | 88 |
| 1 | sample_long.txt | repair | 47 | 39/49 | 73% | 4 | 0 | 6 | 103 |
| 1 | sample_long.txt | whole | 27 | 23/49 | 40% | 2 | 0 | 0 | 53 |
| 1 | sample_long_chem.txt | blocks | 27 | 19/20 | 73% | 2 | 0 | 0 | 61 |
| 1 | sample_long_chem.txt | repair | 32 | 20/20 | 86% | 2 | 0 | 1 | 69 |
| 1 | sample_long_chem.txt | whole | 27 | 19/20 | 73% | 4 | 0 | 0 | 121 |
| 1 | sample_long_history.txt | blocks | 22 | 14/18 | 66% | 2 | 0 | 1 | 47 |
| 1 | sample_long_history.txt | repair | 21 | 13/18 | 66% | 6 | 0 | 1 | 51 |
| 1 | sample_long_history.txt | whole | 15 | 13/18 | 47% | 1 | 0 | 0 | 32 |
| 1 | sample_long_mixed.txt | blocks | 55 | 42/50 | 64% | 5 | 0 | 2 | 123 |
| 1 | sample_long_mixed.txt | repair | 63 | 43/50 | 73% | 5 | 0 | 3 | 143 |
| 1 | sample_long_mixed.txt | whole | 47 | 34/50 | 55% | 2 | 0 | 0 | 99 |
| 2 | sample_a_facts.txt | blocks | 15 | 14/14 | 88% | 1 | 0 | 0 | 28 |
| 2 | sample_a_facts.txt | repair | 13 | 12/14 | 75% | 2 | 0 | 0 | 25 |
| 2 | sample_a_facts.txt | whole | 16 | 14/14 | 94% | 1 | 0 | 0 | 31 |
| 2 | sample_long.txt | blocks | 44 | 36/49 | 68% | 4 | 0 | 4 | 93 |
| 2 | sample_long.txt | repair | 47 | 38/49 | 73% | 7 | 0 | 1 | 99 |
| 2 | sample_long.txt | whole | 28 | 23/49 | 42% | 2 | 0 | 1 | 57 |
| 2 | sample_long_chem.txt | blocks | 32 | 20/20 | 86% | 2 | 0 | 2 | 71 |
| 2 | sample_long_chem.txt | repair | 29 | 19/20 | 78% | 2 | 0 | 0 | 60 |
| 2 | sample_long_chem.txt | whole | 33 | 20/20 | 89% | 4 | 0 | 0 | 131 |
| 2 | sample_long_history.txt | blocks | 26 | 16/18 | 78% | 2 | 0 | 1 | 55 |
| 2 | sample_long_history.txt | repair | 27 | 17/18 | 81% | 2 | 0 | 1 | 60 |
| 2 | sample_long_history.txt | whole | 10 | 8/18 | 31% | 1 | 0 | 0 | 22 |
| 2 | sample_long_mixed.txt | blocks | 52 | 39/50 | 61% | 5 | 0 | 3 | 121 |
| 2 | sample_long_mixed.txt | repair | 63 | 45/50 | 75% | 5 | 0 | 5 | 149 |
| 2 | sample_long_mixed.txt | whole | 49 | 38/50 | 58% | 5 | 0 | 0 | 158 |
| 3 | sample_a_facts.txt | blocks | 15 | 14/14 | 88% | 1 | 0 | 0 | 30 |
| 3 | sample_a_facts.txt | repair | 13 | 12/14 | 75% | 2 | 0 | 0 | 26 |
| 3 | sample_a_facts.txt | whole | 15 | 14/14 | 88% | 1 | 0 | 0 | 29 |
| 3 | sample_long.txt | blocks | 45 | 37/49 | 69% | 4 | 0 | 5 | 95 |
| 3 | sample_long.txt | repair | 49 | 40/49 | 74% | 4 | 0 | 4 | 100 |
| 3 | sample_long.txt | whole | 29 | 24/49 | 44% | 2 | 0 | 1 | 62 |
| 3 | sample_long_chem.txt | blocks | 31 | 20/20 | 84% | 2 | 0 | 2 | 66 |
| 3 | sample_long_chem.txt | repair | 31 | 20/20 | 84% | 2 | 0 | 0 | 67 |
| 3 | sample_long_chem.txt | whole | 28 | 20/20 | 76% | 1 | 0 | 0 | 60 |
| 3 | sample_long_history.txt | blocks | 21 | 15/18 | 62% | 2 | 0 | 1 | 45 |
| 3 | sample_long_history.txt | repair | 22 | 13/18 | 72% | 5 | 0 | 1 | 53 |
| 3 | sample_long_history.txt | whole | 10 | 8/18 | 31% | 1 | 0 | 0 | 22 |
| 3 | sample_long_mixed.txt | blocks | 55 | 41/50 | 64% | 5 | 0 | 2 | 122 |
| 3 | sample_long_mixed.txt | repair | 67 | 47/50 | 79% | 5 | 0 | 3 | 148 |
| 3 | sample_long_mixed.txt | whole | 49 | 38/50 | 58% | 2 | 0 | 0 | 98 |

## Plans in detail (last run of each)

### sample_a_facts.txt / blocks

```
mode: single (blocks); 1746 characters; 1 block(s) read, 1 planning call(s)
ideas found: 15; covered 88% of the substantive sentences; last sentence used ends at character 1746
tokens: 550 read, 736 written in 1 call(s)
  [38-71] Cells are basic units of life
  [165-218] Prokaryotic cells lack a nucleus
  [219-335] Eukaryotic cells have a nucleus
  [337-400] Nucleus stores DNA and controls genes
  [401-455] Nucleolus assembles ribosomes
  [456-544] Ribosomes build proteins from mRNA
  [654-752] Mitochondria produce ATP via respiration
  [753-891] Mitochondrial cristae increase surface area
  [892-1019] Golgi apparatus packages proteins and lipids
  [1021-1142] Chloroplasts convert light to glucose
  [1143-1313] Plant cells have cell walls and vacuoles
  [1314-1361] Animal cells lack cell walls and chloroplasts
  [1363-1438] Cell membrane is a phospholipid bilayer
  [1439-1584] Membrane is selectively permeable
  [1585-1746] Osmosis moves water across membranes
```

### sample_a_facts.txt / repair

```
mode: single (repair); 1746 characters; 1 block(s) read, 2 planning call(s)
ideas found: 13; covered 75% of the substantive sentences; last sentence used ends at character 1746
repair: looked again at characters 753-1019, found 2 new idea(s)
still untouched: 1439-1584
tokens: 907 read, 633 written in 2 call(s)
  [38-71] cells are basic unit of life
  [165-218] prokaryotic cells lack a nucleus
  [219-335] eukaryotic cells have a nucleus
  [337-400] nucleus stores dna and controls genes
  [456-544] ribosomes build proteins from amino acids
  [654-752] mitochondria produce cell atp via respiration
  [753-891] mitochondria contain circular dna
  [892-1019] golgi apparatus processes molecules
  [1021-1142] chloroplasts convert light to glucose
  [1143-1313] plant cells have a cellulose cell wall
  [1314-1361] animal cells lack cell walls and chloroplasts
  [1363-1438] cell membrane is a phospholipid bilayer
  [1585-1746] osmosis moves water across membranes
```

### sample_a_facts.txt / whole

```
mode: single (whole); 1746 characters; 1 block(s) read, 1 planning call(s)
ideas found: 15; covered 88% of the substantive sentences; last sentence used ends at character 1746
tokens: 550 read, 735 written in 1 call(s)
  [38-71] Cells are basic units of life
  [165-218] Prokaryotic cells lack a nucleus
  [219-335] Eukaryotic cells have a nucleus
  [337-400] Nucleus stores DNA and controls genes
  [401-455] Nucleolus assembles ribosomes
  [456-544] Ribosomes build proteins from mRNA
  [654-752] Mitochondria produce ATP via respiration
  [753-891] Mitochondria have cristae for energy
  [892-1019] Golgi apparatus packages proteins and lipids
  [1021-1142] Chloroplasts convert light to glucose
  [1143-1313] Plants have cell walls and vacuoles
  [1314-1361] Animal cells lack walls and chloroplasts
  [1363-1438] Membrane is a phospholipid bilayer
  [1439-1584] Membrane is selectively permeable
  [1585-1746] Osmosis moves water across membranes
```

### sample_long.txt / blocks

```
mode: blocks (blocks); 6359 characters; 4 block(s) read, 4 planning call(s)
ideas found: 45; covered 69% of the substantive sentences; last sentence used ends at character 6359
still untouched: 753-1019, 1439-1584, 2205-2362, 2916-3192, 4017-4187
tokens: 2912 read, 2241 written in 4 call(s)
  [38-71] cells are basic units of life
  [165-218] prokaryotic cells lack a nucleus
  [219-335] eukaryotic cells have a nucleus
  [337-400] nucleus stores DNA and controls genes
  [456-544] ribosomes build proteins from mRNA
  [654-752] mitochondria produce ATP via respiration
  [1021-1142] chloroplasts convert light to glucose
  [1143-1313] plant cells have a cellulose cell wall
  [1314-1361] animal cells lack cell walls
  [1363-1438] membrane is a phospholipid bilayer
  [1585-1746] osmosis moves water across membranes
  [1799-1844] speed equals distance over time
  [1938-1973] velocity includes direction
  [1974-2118] acceleration equals change in velocity over time
  [2120-2179] three kinematic equations exist
  [2363-2455] gravity acceleration value
  [2546-2619] quadratic equation standard form
  [2730-2782] discriminant definition
  [2783-2855] positive discriminant meaning
  [2856-2915] zero discriminant meaning
  [3194-3402] word problem solving steps
  [3450-3537] Industrial Revolution start time
  [3584-3683] Industrial Revolution production shift
  [3785-3885] Britain industrial resources
  [3886-4016] Increased agricultural productivity
  [4229-4343] Watt's steam engine improvement
  [4344-4477] Textile machinery innovations
  [4478-4566] Railway expansion in the 1820s
  [4602-4694] Rising output and urban growth
  [4695-4838] Poor working and living conditions
  [4950-5058] Emergence of trade unions
  [5060-5117] Historians debate change speed
  [5118-5271] Revolution overstates gradual process
  [5300-5396] Unlimited wants with limited resources
  [5397-5485] Value of next best alternative
  [5486-5571] Quantity buyers buy at each price
  [5572-5630] Price rise reduces demand quantity
  [5631-5709] Quantity sellers sell at each price
  [5710-5768] Price rise increases supply quantity
  [5769-5850] Price where demand equals supply
  [5851-5955] Sustained price rise reduces value
  [5956-6075] Total market value of production
  [6076-6201] Single seller charges higher prices
  [6202-6305] Produce at lower opportunity cost
  [6306-6359] Specialize in comparative advantage
  dropped 'speed formula definition': the same sentence as 'speed equals distance over time'
  dropped 'velocity includes direction': the same sentence as 'velocity includes direction'
  dropped 'acceleration formula definition': the same sentence as 'acceleration equals change in velocity over time'
  dropped 'negative discriminant meaning': the same sentence as 'positive discriminant meaning'
  dropped 'Britain's coal and iron deposits': the same sentence as 'Britain industrial resources'
  kept both 'Price rise increases supply quantity' and 'Price rise reduces demand quantity' (possibly similar)
```

### sample_long.txt / repair

```
mode: blocks (repair); 6359 characters; 4 block(s) read, 4 planning call(s)
ideas found: 49; covered 74% of the substantive sentences; last sentence used ends at character 6359
still untouched: 2120-2362, 2916-3192, 4017-4187
tokens: 3028 read, 2417 written in 4 call(s)
  [38-71] Cells are basic units of life
  [165-218] Prokaryotic cells lack a nucleus
  [219-335] Eukaryotic cells have a nucleus
  [337-400] Nucleus stores DNA and controls genes
  [401-455] Nucleolus assembles ribosomes
  [456-544] Ribosomes build proteins from mRNA
  [545-652] Ribosomes float or attach to ER
  [654-752] Mitochondria produce ATP via respiration
  [753-891] Mitochondria have internal DNA and cristae
  [892-1019] Golgi apparatus processes and packages molecules
  [1021-1142] Chloroplasts convert light to glucose
  [1143-1313] Plants have cell walls and vacuoles
  [1314-1361] Animal cells lack walls and chloroplasts
  [1363-1438] Membrane is a phospholipid bilayer
  [1439-1584] Membrane is selectively permeable
  [1585-1746] Osmosis moves water across membranes
  [1799-1844] Speed equals distance over time
  [1938-1973] Velocity includes direction
  [1974-2118] Acceleration equals change in velocity over time
  [2363-2455] Earth gravity acceleration value
  [2620-2729] Quadratic equation solution method
  [2730-2782] Discriminant expression definition
  [2783-2855] Positive discriminant meaning
  [2856-2915] Zero discriminant meaning
  [3194-3402] Word problem solving steps
  [3450-3537] Industrial Revolution start location
  [3584-3726] Industrial Revolution production shift
  [3785-3885] Britain resource advantages
  [3886-4016] Agriculture productivity impact
  [4229-4343] Watt's steam engine improvements
  [4344-4477] Textile machinery innovations
  [4478-4566] Railway expansion effects
  [4695-4838] Early industrial working conditions
  [4950-5058] Rise of trade unions
  [5060-5117] Historians debate change speed
  [5118-5271] Revolution overstates gradual process
  [5272-5298] Basic Economics key terms
  [5300-5396] Scarcity is unlimited wants vs limited resources
  [5397-5485] Opportunity cost definition
  [5486-5571] Demand definition
  [5572-5630] Price rise reduces demand
  [5631-5709] Supply definition
  [5710-5768] Price rise increases supply
  [5769-5850] Equilibrium price definition
  [5851-5955] Inflation reduces purchasing power
  [5956-6075] GDP definition
  [6076-6201] Monopoly definition
  [6202-6305] Comparative advantage definition
  [6306-6359] Trade enables specialization
  dropped 'Speed formula definition': the same sentence as 'Speed equals distance over time'
  dropped 'Velocity includes direction': the same sentence as 'Velocity includes direction'
  dropped 'Acceleration formula definition': the same sentence as 'Acceleration equals change in velocity over time'
  dropped 'Negative discriminant meaning': the same sentence as 'Positive discriminant meaning'
  kept both 'Price rise increases supply' and 'Price rise reduces demand' (possibly similar)
```

### sample_long.txt / whole

```
mode: blocks (whole); 6359 characters; 2 block(s) read, 2 planning call(s)
ideas found: 29; covered 44% of the substantive sentences; last sentence used ends at character 6359
still untouched: 337-652, 753-1019, 1143-1361, 1439-1584, 2120-2619, 2730-2963, 3027-3448, 3728-4187, 4344-4566, 4839-5271
tokens: 1780 read, 1440 written in 2 call(s)
  [38-71] Cells are basic units of life
  [165-218] Prokaryotic cells lack a nucleus
  [219-335] Eukaryotic cells have a nucleus
  [654-752] Mitochondria produce ATP via respiration
  [1021-1142] Chloroplasts convert light to glucose
  [1363-1438] Cell membrane is a phospholipid bilayer
  [1585-1746] Osmosis moves water across membranes
  [1799-1844] Speed equals distance over time
  [1938-1973] Velocity includes direction
  [1974-2118] Acceleration is change in velocity over time
  [2620-2729] Quadratic formula uses discriminant to find solutions
  [2965-3026] Identify coefficients for quadratic equation
  [3450-3583] Industrial Revolution started in Britain
  [3584-3726] Shift from hand to machine production
  [4229-4343] Watt improved steam engine efficiency
  [4568-4694] Industrial Revolution increased output and city growth
  [4695-4838] Early factories had poor working conditions
  [5300-5396] The basic economic problem
  [5397-5485] Value of next best alternative
  [5486-5571] Quantity buyers willing to buy
  [5572-5630] Law of demand relationship
  [5631-5709] Quantity sellers willing to sell
  [5710-5768] Law of supply relationship
  [5769-5850] Price where quantities match
  [5851-5955] Sustained rise in price levels
  [5956-6075] Total market value of production
  [6076-6201] Market with single seller
  [6202-6305] Ability to produce at lower cost
  [6306-6359] Specialisation based on advantage
  dropped 'Quadratic equations have form ax squared plus bx plus c equa': unusable label
  kept both 'Law of supply relationship' and 'Law of demand relationship' (possibly similar)
```

### sample_long_chem.txt / blocks

```
mode: blocks (blocks); 3992 characters; 2 block(s) read, 2 planning call(s)
ideas found: 31; covered 84% of the substantive sentences; last sentence used ends at character 3872
tokens: 1533 read, 1635 written in 2 call(s)
  [64-109] Mole definition
  [110-187] Avogadro's number value
  [188-315] Molar mass definition
  [316-432] Moles calculation formula
  [510-581] Balanced equation purpose
  [683-792] Stoichiometry definition
  [793-894] Limiting reagent definition
  [895-988] Percentage yield formula
  [990-1150] Ideal gas law formula
  [1229-1355] Boyle's law statement
  [1356-1495] Charles's law statement
  [1496-1581] Molar volume at STP
  [1583-1691] Acid and base definition
  [1692-1802] pH calculation formula
  [1803-1882] pH scale ranges
  [1883-2025] pH unit significance
  [2027-2152] Strong and weak acid distinction
  [2153-2242] Neutralisation reaction products
  [2282-2436] Titration end point definition
  [2469-2562] Titration calculation formula
  [2642-2753] Dynamic equilibrium definition
  [2825-2922] Equilibrium constant formula
  [2923-2986] Large Kc meaning
  [2988-3110] Le Chatelier's principle definition
  [3111-3176] Reactant addition effect
  [3177-3267] Pressure increase effect
  [3268-3360] Temperature increase effect
  [3361-3520] Catalyst effect on equilibrium
  [3522-3596] Reaction rate definition
  [3597-3723] Factors increasing reaction rate
  [3724-3872] Collision theory requirements
  dropped 'Acidic neutral and basic ranges': the same sentence as 'pH scale ranges'
  dropped 'pH unit significance': the same sentence as 'pH unit significance'
```

### sample_long_chem.txt / repair

```
mode: blocks (repair); 3992 characters; 2 block(s) read, 2 planning call(s)
ideas found: 31; covered 84% of the substantive sentences; last sentence used ends at character 3872
tokens: 1577 read, 1649 written in 2 call(s)
  [64-109] Mole is unit for substance
  [110-187] Avogadro's number definition
  [188-315] Molar mass equals formula mass
  [316-432] Formula for calculating moles
  [510-581] Equations show reaction ratios
  [683-792] Stoichiometry calculates product mass
  [793-894] Limiting reagent determines product amount
  [895-988] Percentage yield formula definition
  [990-1150] Ideal gas law equation
  [1151-1228] Kelvin conversion from Celsius
  [1229-1355] Boyle's law inverse proportionality
  [1356-1495] Charles's law direct proportionality
  [1496-1581] Molar volume at STP is 22.4 L
  [1583-1691] Acids donate protons bases accept
  [1692-1802] pH formula uses negative log of H+
  [1803-1882] pH scale defines acidity levels
  [1883-2025] One pH unit equals tenfold change
  [2027-2152] Strong vs weak acid ionization
  [2153-2281] Neutralisation forms salt and water
  [2282-2468] Titration uses indicator for end point
  [2469-2562] Concentration calculation formula c1V1=c2V2
  [2642-2824] Dynamic equilibrium has constant concentrations
  [2825-2922] Equilibrium constant expression formula
  [2988-3110] Le Chatelier's principle opposes changes
  [3111-3176] Adding reactant shifts equilibrium to products
  [3177-3267] Pressure shift favors fewer gas moles
  [3268-3360] Temperature shift favors endothermic reaction
  [3361-3520] Catalyst speeds up equilibrium arrival
  [3522-3596] Reaction rate measures speed of change
  [3597-3723] Factors increasing reaction rates
  [3724-3872] Collision theory requires activation energy
```

### sample_long_chem.txt / whole

```
mode: single (whole); 3992 characters; 1 block(s) read, 1 planning call(s)
ideas found: 28; covered 76% of the substantive sentences; last sentence used ends at character 3872
still untouched: 582-792
tokens: 1126 read, 1440 written in 1 call(s)
  [64-109] Mole as unit of substance
  [110-187] Avogadro's number definition
  [188-315] Molar mass definition
  [316-432] Formula for calculating moles
  [510-581] Balanced equation shows ratios
  [793-894] Limiting reagent definition
  [895-988] Percentage yield calculation
  [990-1150] Ideal gas law formula
  [1229-1355] Boyle's law statement
  [1356-1495] Charles's law statement
  [1496-1581] Molar volume at STP
  [1583-1691] Acid and base definitions
  [1692-1802] pH formula definition
  [1883-2025] pH unit change effect
  [2027-2152] Strong and weak acid behavior
  [2153-2281] Neutralisation reaction products
  [2282-2468] Titration end point definition
  [2469-2562] Titration concentration formula
  [2642-2824] Dynamic equilibrium definition
  [2825-2922] Equilibrium constant formula
  [2988-3110] Le Chatelier's principle definition
  [3111-3176] Effect of adding reactant
  [3177-3267] Effect of increasing pressure
  [3268-3360] Effect of raising temperature
  [3361-3520] Catalyst effect on equilibrium
  [3522-3596] Reaction rate definition
  [3597-3723] Factors increasing reaction rates
  [3724-3872] Collision theory requirements
```

### sample_long_history.txt / blocks

```
mode: blocks (blocks); 3907 characters; 2 block(s) read, 2 planning call(s)
ideas found: 21; covered 62% of the substantive sentences; last sentence used ends at character 3795
still untouched: 149-288, 351-509, 2263-2481, 2617-2741, 2886-3024, 3118-3296
tokens: 1379 read, 1125 written in 2 call(s)
  [57-148] French Revolution dates
  [290-350] Three estate system
  [510-652] Third Estate burden
  [765-808] Long-term causes
  [809-938] State bankruptcy cause
  [939-1056] Poor harvest impact
  [1057-1264] Enlightenment influence
  [1266-1379] Estates General call
  [1455-1638] National Assembly oath
  [1640-1739] Bastille storming date
  [1740-1935] Declaration of rights
  [1936-2040] Royal family relocation
  [2042-2081] Assembly reforms
  [2082-2262] Feudal privilege abolition
  [2516-2616] War with Austria and radicalization
  [2742-2817] Execution of Louis XVI
  [2819-2885] Reign of Terror duration
  [3025-3117] Terror execution numbers
  [3297-3411] Napoleon's coup d'état
  [3448-3605] Napoleonic Code legacy
  [3643-3795] Revolution's lasting effects
  dropped 'Assembly reforms and land seizure': the same sentence as 'Feudal privilege abolition'
```

### sample_long_history.txt / repair

```
mode: blocks (repair); 3907 characters; 2 block(s) read, 5 planning call(s)
ideas found: 22; covered 72% of the substantive sentences; last sentence used ends at character 3795
repair: looked again at characters 149-288, found 1 new idea(s)
repair: looked again at characters 351-509, found 1 new idea(s)
repair: looked again at characters 653-1056, found 3 new idea(s)
still untouched: 1455-1638, 3118-3296
tokens: 2412 read, 1232 written in 5 call(s)
  [57-148] French Revolution dates
  [149-288] Revolutionary outcomes and impact
  [290-350] Three estate system
  [351-509] Three estates defined by class
  [510-652] Third Estate burden
  [653-763] One vote per estate system
  [809-938] State bankruptcy due to war debts
  [939-1056] Poor harvests increased bread prices
  [1057-1264] Enlightenment ideas
  [1380-1454] Vote by head demand
  [1640-1739] Bastille storming
  [1740-1935] Declaration of rights
  [2042-2262] Abolition of feudal privileges
  [2263-2384] Religious loyalty split
  [2516-2616] War with Austria radicalizes
  [2617-2741] Monarchy suspended to republic
  [2742-2817] Execution of Louis XVI
  [2819-3024] Reign of Terror and tribunal
  [3025-3117] Mass executions during terror
  [3297-3411] Napoleon's coup d'état
  [3448-3605] Napoleonic Code reforms
  [3643-3795] Lasting revolutionary effects
  dropped 'Abolition of feudalism': the evidence is not a quote from the notes
```

### sample_long_history.txt / whole

```
mode: single (whole); 3907 characters; 1 block(s) read, 1 planning call(s)
ideas found: 10; covered 31% of the substantive sentences; last sentence used ends at character 3411
still untouched: 149-288, 351-509, 653-1056, 1455-1638, 1936-2885, 3118-3296, 3448-3907
tokens: 1039 read, 479 written in 1 call(s)
  [57-148] French Revolution dates
  [290-350] Three estate system
  [510-652] Third Estate burden
  [1057-1264] Enlightenment ideas
  [1380-1454] Voting by head demand
  [1640-1739] Storming of the Bastille
  [1740-1935] Declaration of Rights
  [2886-3024] Reign of Terror leadership
  [3025-3117] Terror execution numbers
  [3297-3411] Napoleon's coup d'état
```

### sample_long_mixed.txt / blocks

```
mode: blocks (blocks); 9769 characters; 5 block(s) read, 5 planning call(s)
ideas found: 55; covered 64% of the substantive sentences; last sentence used ends at character 9769
still untouched: 149-288, 351-509, 2263-2741, 2819-3117, 3643-3970, 4341-4700, 4898-5403, 5600-5790
tokens: 4088 read, 2886 written in 5 call(s)
  [57-148] French Revolution dates
  [290-350] Three estate system
  [510-652] Third Estate burden
  [765-808] Long-term causes
  [809-938] State bankruptcy cause
  [939-1056] Poor harvests impact
  [1057-1264] Enlightenment influence
  [1266-1379] Estates General call
  [1455-1638] National Assembly oath
  [1640-1739] Bastille storming date
  [1740-1935] Declaration of rights
  [1936-2040] Royal family relocation
  [2042-2081] Assembly reforms
  [2082-2262] Feudal privileges abolished
  [2742-2817] King Louis XVI executed
  [3118-3199] Robespierre executed July 1794
  [3297-3411] Napoleon overthrew Directory
  [3448-3605] Napoleonic Code restored central authority
  [3972-4017] Mole is unit for amount
  [4018-4095] Avogadro's number defines mole
  [4096-4223] Molar mass equals formula mass
  [4224-4340] Formula for calculating moles
  [4701-4802] Limiting reagent definition
  [4803-4896] Percentage yield calculation
  [5404-5489] Molar volume at STP
  [5491-5599] Acid and base definitions
  [5791-5933] pH unit significance
  [5935-6060] Acid ionization differences
  [6061-6189] Neutralization reaction definition
  [6190-6376] Titration end point definition
  [6377-6470] Concentration calculation formula
  [6550-6732] Dynamic equilibrium definition
  [6733-6830] Equilibrium constant formula
  [6896-7018] Le Chatelier's principle definition
  [7019-7084] Reactant addition effect
  [7085-7175] Pressure shift direction
  [7176-7268] Temperature shift direction
  [7269-7428] Catalyst effect on equilibrium
  [7430-7504] Reaction rate definition
  [7505-7631] Factors increasing reaction rate
  [7632-7780] Collision theory requirements
  [7781-7900] Temperature effect on collisions
  [7948-8081] Industrial Revolution origin
  [8082-8224] Shift to factory production
  [8283-8383] Abundant coal and iron
  [8384-8514] Agricultural productivity rise
  [8515-8685] Stable government and empire
  [8727-8841] Watt's steam engine improvement
  [8842-8975] Textile machinery innovations
  [8976-9064] Railway expansion impact
  [9100-9192] Economic growth and urbanization
  [9193-9336] Poor working conditions
  [9337-9447] Factory Act of 1833
  [9448-9556] Rise of trade unions
  [9616-9769] Gradual nature of changes
  dropped 'Priests became state employees': the same sentence as 'Feudal privileges abolished'
  dropped 'Titration end point definition': the same sentence as 'Titration end point definition'
```

### sample_long_mixed.txt / repair

```
mode: blocks (repair); 9769 characters; 5 block(s) read, 5 planning call(s)
ideas found: 67; covered 79% of the substantive sentences; last sentence used ends at character 9769
still untouched: 149-288, 2263-2384, 3796-3970, 7019-7268, 7505-7631, 7781-7946
tokens: 4123 read, 3562 written in 5 call(s)
  [57-148] French Revolution dates
  [290-350] Three estate system
  [351-509] Estate definitions
  [510-652] Third estate burden
  [765-808] Long-term causes
  [809-938] State bankruptcy cause
  [939-1056] Poor harvest impact
  [1057-1264] Enlightenment influence
  [1266-1379] Estates General call
  [1380-1454] Vote counting demand
  [1455-1638] National Assembly oath
  [1640-1739] Bastille storming date
  [1740-1935] Rights declaration issued
  [1936-2040] Women march to Paris
  [2082-2262] Feudal privileges abolished
  [2386-2515] Royal family flight and arrest
  [2516-2616] War with Austria and radicalization
  [2617-2741] Monarchy suspension and republic declaration
  [2742-2817] King Louis XVI execution
  [2819-3024] Reign of Terror and Robespierre leadership
  [3025-3117] Mass executions during Terror
  [3118-3199] Robespierre arrest and execution
  [3201-3296] Directory government corruption
  [3297-3411] Napoleon coup and First Consul title
  [3412-3447] Napoleon coronation as Emperor
  [3448-3605] Napoleonic Code equality and centralization
  [3607-3795] Revolution's lasting democratic legacy
  [3972-4017] Mole definition
  [4018-4095] Avogadro's number value
  [4096-4223] Molar mass definition
  [4224-4340] Moles calculation formula
  [4418-4489] Balanced equation purpose
  [4591-4700] Stoichiometry definition
  [4701-4802] Limiting reagent definition
  [4803-4896] Percentage yield formula
  [4898-5058] Ideal gas law formula
  [5059-5136] Kelvin conversion rule
  [5137-5263] Boyle's law statement
  [5264-5403] Charles's law statement
  [5404-5489] Molar volume at STP
  [5491-5599] Acid and base definitions
  [5600-5710] pH calculation formula
  [5711-5790] pH scale ranges
  [5791-5933] pH unit significance
  [5935-6060] Strong and weak acids distinction
  [6061-6189] Neutralisation reaction products
  [6190-6376] Titration end point definition
  [6377-6470] Titration calculation formula
  [6550-6732] Dynamic equilibrium definition
  [6733-6830] Equilibrium constant formula
  [6896-7018] Le Chatelier's principle definition
  [7269-7428] Catalyst effect on equilibrium
  [7430-7504] Reaction rate definition
  [7632-7780] Collision theory requirements
  [7948-8081] Industrial Revolution start location
  [8082-8224] Industrial Revolution power sources
  [8283-8383] Britain's resource advantages
  [8384-8514] Agricultural productivity impact
  [8515-8685] Stable government and empire support
  [8727-8841] Watt's steam engine improvement
  [8842-8975] Textile machinery innovations
  [8976-9064] Railway expansion benefits
  [9100-9192] Economic growth and urbanization
  [9193-9336] Poor working conditions and sanitation
  [9337-9447] Factory Act of 1833 reform
  [9448-9556] Rise of trade unions
  [9616-9769] Gradual nature of industrial change
  dropped 'Assembly reforms and church land seizure': the same sentence as 'Feudal privileges abolished'
  dropped 'Industrial Revolution start location': the same sentence as 'Industrial Revolution start location'
  dropped 'Industrial Revolution power sources': the same sentence as 'Industrial Revolution power sources'
```

### sample_long_mixed.txt / whole

```
mode: blocks (whole); 9769 characters; 2 block(s) read, 2 planning call(s)
ideas found: 49; covered 58% of the substantive sentences; last sentence used ends at character 9769
still untouched: 149-288, 351-509, 653-1056, 1266-1454, 1936-2885, 3025-3296, 3448-3970, 4096-4223, 4490-4700, 5711-5933
tokens: 2527 read, 2393 written in 2 call(s)
  [57-148] French Revolution dates
  [290-350] Three estate system
  [510-652] Third Estate burden
  [1057-1264] Enlightenment consent theory
  [1455-1638] Tennis Court Oath
  [1640-1739] Storming of the Bastille
  [1740-1935] Declaration of Rights
  [2886-3024] Reign of Terror leadership
  [3297-3411] Napoleon's coup d'état
  [3972-4017] Mole definition
  [4018-4095] Avogadro's number value
  [4224-4340] Moles calculation formula
  [4418-4489] Balanced equation ratios
  [4701-4802] Limiting reagent concept
  [4803-4896] Percentage yield formula
  [4898-5058] Ideal gas law equation
  [5137-5263] Boyle's law relationship
  [5264-5403] Charles's law relationship
  [5491-5599] Acid-base proton transfer
  [5600-5710] pH calculation formula
  [5935-6060] Acid ionization differences
  [6061-6150] Neutralization reaction definition
  [6190-6344] Titration process description
  [6377-6470] Concentration calculation formula
  [6550-6661] Dynamic equilibrium definition
  [6733-6830] Equilibrium constant expression
  [6831-6894] Large Kc product favorability
  [6896-7018] Le Chatelier's principle definition
  [7019-7084] Reactant addition effect
  [7085-7175] Pressure increase effect
  [7176-7268] Temperature increase effect
  [7269-7428] Catalyst effect on equilibrium
  [7430-7504] Reaction rate definition
  [7505-7631] Factors increasing reaction rate
  [7632-7780] Collision theory requirements
  [7781-7900] Temperature effect on collision frequency
  [7948-8081] Industrial Revolution origin
  [8082-8224] Industrial Revolution technological shift
  [8283-8383] Britain's resource advantages
  [8384-8514] Agricultural productivity impact
  [8515-8685] British economic infrastructure
  [8727-8841] Watt's steam engine improvement
  [8842-8975] Textile machinery innovations
  [8976-9064] Railway expansion benefits
  [9100-9192] Industrial Revolution economic growth
  [9193-9336] Early industrial working conditions
  [9337-9447] Factory Act child labor reform
  [9448-9556] Trade union formation causes
  [9616-9769] Historical debate on speed
```

