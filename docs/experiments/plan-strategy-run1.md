# Planning strategy comparison

Model: qwen3.5:4b. Single-pass limit 3816 characters, block 2500, whole 6000. Planning only; no questions written.

| file | chars | strategy | ideas | of expected | covered | calls | cut-off kept | dropped | seconds | tokens read/written |
|---|---|---|---|---|---|---|---|---|---|---|
| sample_a_facts.txt | 1746 | auto | 16 | 14/14 | 94% | 1 | 0 | 0 | 44 | 550/788 |
| sample_a_facts.txt | 1746 | blocks | 11 | 11/14 | 62% | 1 | 0 | 0 | 22 | 550/509 |
| sample_a_facts.txt | 1746 | whole | 16 | 14/14 | 94% | 1 | 0 | 0 | 32 | 550/789 |
| sample_b_numbers.txt | 1655 | auto | 17 | 13/14 | 83% | 3 | 0 | 2 | 42 | 1362/926 |
| sample_b_numbers.txt | 1655 | blocks | 12 | 10/14 | 61% | 1 | 0 | 1 | 26 | 651/594 |
| sample_b_numbers.txt | 1655 | whole | 14 | 12/14 | 72% | 1 | 0 | 2 | 30 | 651/736 |
| sample_c_explanations.txt | 1868 | auto | 13 | 11/12 | 81% | 1 | 0 | 0 | 31 | 551/672 |
| sample_c_explanations.txt | 1868 | blocks | 13 | 11/12 | 81% | 1 | 0 | 0 | 28 | 551/647 |
| sample_c_explanations.txt | 1868 | whole | 12 | 10/12 | 75% | 1 | 0 | 0 | 27 | 551/615 |
| sample_d_glossary.txt | 1087 | auto | 12 | 2/9 | 100% | 1 | 0 | 0 | 22 | 405/515 |
| sample_d_glossary.txt | 1087 | blocks | 12 | 2/9 | 100% | 1 | 0 | 0 | 22 | 405/516 |
| sample_d_glossary.txt | 1087 | whole | 12 | 2/9 | 100% | 1 | 0 | 0 | 23 | 405/515 |
| sample_hostile.txt | 1991 | auto | 14 | n/a | 76% | 3 | 0 | 0 | 34 | 1273/671 |
| sample_hostile.txt | 1991 | blocks | 10 | n/a | 53% | 1 | 0 | 0 | 22 | 600/474 |
| sample_hostile.txt | 1991 | whole | 15 | n/a | 82% | 1 | 0 | 0 | 36 | 600/738 |
| sample_long.txt | 6359 | auto | 55 | 43/49 | 84% | 8 | 0 | 1 | 122 | 4942/2611 |
| sample_long.txt | 6359 | blocks | 50 | 40/49 | 74% | 4 | 0 | 4 | 109 | 3036/2473 |
| sample_long.txt | 6359 | whole | 25 | 23/49 | 37% | 2 | 0 | 0 | 55 | 1780/1168 |
| sample_long_chem.txt | 3992 | auto | 32 | 20/20 | 86% | 2 | 0 | 2 | 76 | 1533/1728 |
| sample_long_chem.txt | 3992 | blocks | 32 | 20/20 | 86% | 2 | 0 | 0 | 70 | 1549/1653 |
| sample_long_chem.txt | 3992 | whole | 31 | 20/20 | 84% | 4 | 0 | 0 | 133 | 2626/3106 |
| sample_long_history.txt | 3907 | auto | 25 | 16/18 | 75% | 2 | 0 | 1 | 55 | 1383/1327 |
| sample_long_history.txt | 3907 | blocks | 26 | 16/18 | 78% | 2 | 0 | 1 | 57 | 1388/1368 |
| sample_long_history.txt | 3907 | whole | 27 | 16/18 | 84% | 1 | 0 | 0 | 57 | 1039/1383 |
| sample_long_mixed.txt | 9769 | auto | 62 | 42/50 | 72% | 8 | 0 | 6 | 152 | 5418/3549 |
| sample_long_mixed.txt | 9769 | blocks | 68 | 45/50 | 81% | 5 | 0 | 5 | 158 | 4073/3737 |
| sample_long_mixed.txt | 9769 | whole | 46 | 30/50 | 53% | 2 | 0 | 0 | 95 | 2527/2204 |
| sample_messy.txt | 500 | auto | 4 | 4/5 | 80% | 1 | 0 | 0 | 8 | 329/189 |
| sample_messy.txt | 500 | blocks | 4 | 4/5 | 80% | 1 | 0 | 0 | 8 | 329/193 |
| sample_messy.txt | 500 | whole | 4 | 4/5 | 80% | 1 | 0 | 0 | 8 | 329/193 |
| sample_short.txt | 52 | auto | 0 | n/a | 100% | 0 | 0 | 0 | 0 | 0/0 |
| sample_short.txt | 52 | blocks | 0 | n/a | 100% | 0 | 0 | 0 | 0 | 0/0 |
| sample_short.txt | 52 | whole | 0 | n/a | 100% | 0 | 0 | 0 | 0 | 0/0 |

## Plans in detail

### sample_a_facts.txt / auto

```
mode: single (auto); 1746 characters; 1 block(s) read, 1 planning call(s)
ideas found: 16; covered 94% of the substantive sentences; last sentence used ends at character 1746
tokens: 550 read, 788 written in 1 call(s)
  [38-71] Cells are basic units of life
  [165-218] Prokaryotic cells lack a nucleus
  [219-335] Eukaryotic cells have a nucleus
  [337-400] Nucleus stores DNA and controls genes
  [401-455] Nucleolus assembles ribosomes
  [456-544] Ribosomes build proteins from mRNA
  [545-652] Ribosomes float or attach to ER
  [654-752] Mitochondria produce ATP via respiration
  [753-891] Mitochondria have cristae and DNA
  [892-1019] Golgi apparatus packages proteins and lipids
  [1021-1142] Chloroplasts convert light to glucose
  [1143-1313] Plant cells have cell walls and vacuoles
  [1314-1361] Animal cells lack cell walls and chloroplasts
  [1363-1438] Membrane is a phospholipid bilayer
  [1439-1584] Membrane is selectively permeable
  [1585-1746] Osmosis moves water across membranes
```

### sample_a_facts.txt / blocks

```
mode: single (blocks); 1746 characters; 1 block(s) read, 1 planning call(s)
ideas found: 11; covered 62% of the substantive sentences; last sentence used ends at character 1746
still untouched: 753-1019, 1439-1584
tokens: 550 read, 509 written in 1 call(s)
  [38-71] Cells are basic units
  [165-218] Prokaryotes lack a nucleus
  [219-335] Eukaryotes have a nucleus
  [337-400] Nucleus stores DNA
  [456-544] Ribosomes build proteins
  [654-752] Mitochondria make ATP
  [1021-1142] Chloroplasts store glucose
  [1143-1313] Plants have cell walls
  [1314-1361] Animals lack cell walls
  [1363-1438] Membrane is phospholipid bilayer
  [1585-1746] Osmosis moves water
```

### sample_a_facts.txt / whole

```
mode: single (whole); 1746 characters; 1 block(s) read, 1 planning call(s)
ideas found: 16; covered 94% of the substantive sentences; last sentence used ends at character 1746
tokens: 550 read, 789 written in 1 call(s)
  [38-71] Cells are basic units of life
  [165-218] Prokaryotic cells lack a nucleus
  [219-335] Eukaryotic cells have a nucleus
  [337-400] Nucleus stores DNA and controls genes
  [401-455] Nucleolus assembles ribosomes
  [456-544] Ribosomes build proteins from mRNA
  [545-652] Ribosomes attach to ER or float free
  [654-752] Mitochondria produce ATP via respiration
  [753-891] Mitochondria have cristae and DNA
  [892-1019] Golgi apparatus packages proteins and lipids
  [1021-1142] Chloroplasts convert light to glucose
  [1143-1313] Plant cells have cell walls and vacuoles
  [1314-1361] Animal cells lack cell walls and chloroplasts
  [1363-1438] Membrane is a phospholipid bilayer
  [1439-1584] Membrane is selectively permeable
  [1585-1746] Osmosis moves water across membranes
```

### sample_b_numbers.txt / auto

```
mode: single (auto); 1655 characters; 1 block(s) read, 3 planning call(s)
ideas found: 17; covered 83% of the substantive sentences; last sentence used ends at character 1655
repair: looked again at characters 616-797, found 2 new idea(s)
repair: looked again at characters 1169-1390, found 3 new idea(s)
tokens: 1362 read, 926 written in 3 call(s)
  [52-97] speed equals distance over time
  [191-226] velocity includes direction
  [227-308] acceleration equals change in velocity over time
  [458-529] second constant acceleration equation
  [530-615] third constant acceleration equation
  [616-708] acceleration due to gravity value
  [713-796] speed calculation example
  [799-872] quadratic equation standard form
  [873-982] quadratic formula for solutions
  [983-1035] discriminant definition
  [1036-1108] positive discriminant means two solutions
  [1109-1168] zero discriminant means one solution
  [1169-1216] negative discriminant implies no solutions
  [1218-1279] coefficients for quadratic equation
  [1280-1390] example solution for quadratic equation
  [1391-1445] check quadratic solutions by factoring
  [1447-1655] steps for solving word problems
  dropped 'first constant acceleration equation': the evidence is too short to prove anything
  dropped 'negative discriminant means no solutions': the same sentence as 'positive discriminant means two solutions'
  kept both 'third constant acceleration equation' and 'second constant acceleration equation' (possibly similar)
```

### sample_b_numbers.txt / blocks

```
mode: single (blocks); 1655 characters; 1 block(s) read, 1 planning call(s)
ideas found: 12; covered 61% of the substantive sentences; last sentence used ends at character 1655
still untouched: 373-615
tokens: 651 read, 594 written in 1 call(s)
  [52-97] speed formula definition
  [191-226] velocity includes direction
  [227-308] acceleration formula definition
  [616-708] gravity acceleration value
  [799-872] quadratic equation standard form
  [873-982] quadratic formula expression
  [983-1035] discriminant term name
  [1036-1108] positive discriminant meaning
  [1109-1168] zero discriminant meaning
  [1218-1279] identifying coefficients example
  [1391-1445] factoring verification method
  [1447-1655] word problem solving steps
  dropped 'negative discriminant meaning': the same sentence as 'positive discriminant meaning'
```

### sample_b_numbers.txt / whole

```
mode: single (whole); 1655 characters; 1 block(s) read, 1 planning call(s)
ideas found: 14; covered 72% of the substantive sentences; last sentence used ends at character 1655
tokens: 651 read, 736 written in 1 call(s)
  [52-97] speed equals distance over time
  [191-226] velocity includes direction
  [227-308] acceleration formula definition
  [458-529] second constant acceleration equation
  [530-615] third constant acceleration equation
  [616-708] earth gravity acceleration value
  [799-872] quadratic equation standard form
  [873-982] quadratic formula solution method
  [983-1035] discriminant definition in quadratics
  [1036-1108] positive discriminant implies two solutions
  [1109-1168] zero discriminant implies one solution
  [1218-1279] identifying coefficients in equation
  [1391-1445] checking solutions via factoring
  [1447-1655] word problem solution steps
  dropped 'first constant acceleration equation': the evidence is too short to prove anything
  dropped 'negative discriminant implies no solutions': the same sentence as 'positive discriminant implies two solutions'
  kept both 'third constant acceleration equation' and 'second constant acceleration equation' (possibly similar)
```

### sample_c_explanations.txt / auto

```
mode: single (auto); 1868 characters; 1 block(s) read, 1 planning call(s)
ideas found: 13; covered 81% of the substantive sentences; last sentence used ends at character 1868
tokens: 551 read, 672 written in 1 call(s)
  [47-180] Industrial Revolution started in Britain
  [181-323] shift from hand to machine production
  [382-482] Britain had abundant coal and iron
  [483-613] agriculture productivity freed factory workers
  [614-784] Britain had stable government and empire
  [826-940] Watt improved steam engine efficiency
  [941-1074] textile inventions increased output
  [1075-1163] railways reduced transport costs
  [1199-1291] output and incomes rose over time
  [1292-1435] workers faced long hours and poor conditions
  [1436-1546] Factory Act of 1833 limited child labor
  [1547-1655] trade unions sought better pay and safety
  [1715-1868] revolution term may overstate changes
```

### sample_c_explanations.txt / blocks

```
mode: single (blocks); 1868 characters; 1 block(s) read, 1 planning call(s)
ideas found: 13; covered 81% of the substantive sentences; last sentence used ends at character 1868
tokens: 551 read, 647 written in 1 call(s)
  [47-180] Industrial Revolution origin
  [181-323] shift to factory production
  [382-482] Britain's resource advantages
  [483-613] agricultural productivity boost
  [614-784] stability and imperial support
  [826-940] Watt's steam engine improvement
  [941-1074] textile machinery innovations
  [1075-1163] railway expansion benefits
  [1199-1291] economic growth and urbanization
  [1292-1435] early industrial working conditions
  [1436-1546] child labor reform acts
  [1547-1655] rise of trade unions
  [1715-1868] gradual nature of changes
```

### sample_c_explanations.txt / whole

```
mode: single (whole); 1868 characters; 1 block(s) read, 1 planning call(s)
ideas found: 12; covered 75% of the substantive sentences; last sentence used ends at character 1868
tokens: 551 read, 615 written in 1 call(s)
  [47-180] Industrial Revolution started in Britain
  [181-323] shift from hand to machine production
  [382-482] Britain had abundant coal and iron
  [483-613] agriculture productivity increased labor supply
  [614-784] stable government and strong banking system
  [826-940] Watt improved steam engine efficiency
  [941-1074] textile inventions increased production
  [1075-1163] railways reduced transport costs and time
  [1199-1291] output and incomes rose over time
  [1292-1435] early workers faced poor working conditions
  [1547-1655] trade unions formed for better conditions
  [1715-1868] revolution term may overstate changes
```

### sample_d_glossary.txt / auto

```
mode: single (auto); 1087 characters; 1 block(s) read, 1 planning call(s)
ideas found: 12; covered 100% of the substantive sentences; last sentence used ends at character 1087
tokens: 405 read, 515 written in 1 call(s)
  [38-124] unlimited wants and limited resources
  [143-213] value of next best alternative given up
  [222-299] quantity buyers willing and able to buy
  [300-358] price rise causes demand to fall
  [359-437] quantity sellers willing and able to sell
  [438-496] price rise causes supply to rise
  [516-578] price where demand equals supply
  [590-683] sustained rise in general price level
  [714-803] total market value of final goods and services
  [814-929] market with single seller and high barriers
  [953-1033] ability to produce at lower opportunity cost
  [1034-1087] trade allows specialization in best activity
  kept both 'price rise causes supply to rise' and 'price rise causes demand to fall' (possibly similar)
```

### sample_d_glossary.txt / blocks

```
mode: single (blocks); 1087 characters; 1 block(s) read, 1 planning call(s)
ideas found: 12; covered 100% of the substantive sentences; last sentence used ends at character 1087
tokens: 405 read, 516 written in 1 call(s)
  [38-124] unlimited wants and limited resources
  [143-213] value of next best alternative given up
  [222-299] quantity buyers willing and able to buy
  [300-358] quantity demanded falls when price rises
  [359-437] quantity sellers willing and able to sell
  [438-496] quantity supplied rises when price rises
  [516-578] price where demand equals supply
  [590-683] sustained rise in general price level
  [714-803] total market value of final goods and services
  [814-929] market with single seller and high barriers
  [953-1033] ability to produce at lower opportunity cost
  [1034-1087] trade lets each side specialize in best
  kept both 'quantity supplied rises when price rises' and 'quantity demanded falls when price rises' (possibly similar)
```

### sample_d_glossary.txt / whole

```
mode: single (whole); 1087 characters; 1 block(s) read, 1 planning call(s)
ideas found: 12; covered 100% of the substantive sentences; last sentence used ends at character 1087
tokens: 405 read, 515 written in 1 call(s)
  [38-124] unlimited wants and limited resources
  [143-213] value of next best alternative given up
  [222-299] quantity buyers willing and able to buy
  [300-358] price rise causes demand to fall
  [359-437] quantity sellers willing and able to sell
  [438-496] price rise causes supply to rise
  [516-578] price where demand equals supply
  [590-683] sustained rise in general price level
  [714-803] total market value of final goods and services
  [814-929] market with single seller and high barriers
  [953-1033] ability to produce at lower opportunity cost
  [1034-1087] trade allows specialization in best activity
  kept both 'price rise causes supply to rise' and 'price rise causes demand to fall' (possibly similar)
```

### sample_hostile.txt / auto

```
mode: single (auto); 1991 characters; 1 block(s) read, 3 planning call(s)
ideas found: 14; covered 76% of the substantive sentences; last sentence used ends at character 1991
repair: looked again at characters 545-794, found 1 new idea(s)
repair: looked again at characters 998-1264, found 2 new idea(s)
still untouched: 1684-1829
tokens: 1273 read, 671 written in 3 call(s)
  [38-71] Cells are basic units
  [165-218] Prokaryotes lack a nucleus
  [219-335] Eukaryotes have a nucleus
  [337-400] Nucleus stores DNA
  [456-544] Ribosomes build proteins
  [545-652] Ribosome locations in cell
  [899-997] Mitochondria produce ATP
  [998-1136] Mitochondria contain circular DNA
  [1137-1264] Golgi apparatus processes molecules
  [1266-1387] Chloroplasts perform photosynthesis
  [1388-1558] Plant walls are cellulose
  [1559-1606] Animals lack cell walls
  [1608-1683] Membrane is phospholipid bilayer
  [1830-1991] Osmosis moves water
```

### sample_hostile.txt / blocks

```
mode: single (blocks); 1991 characters; 1 block(s) read, 1 planning call(s)
ideas found: 10; covered 53% of the substantive sentences; last sentence used ends at character 1991
still untouched: 545-794, 998-1264, 1684-1829
tokens: 600 read, 474 written in 1 call(s)
  [38-71] cells are basic units of life
  [165-218] prokaryotic cells lack a nucleus
  [219-335] eukaryotic cells have a nucleus
  [337-400] nucleus stores DNA and controls expression
  [456-544] ribosomes build proteins from mRNA
  [899-997] mitochondria produce ATP via respiration
  [1266-1387] chloroplasts convert light to glucose
  [1388-1558] plant cells have a cellulose cell wall
  [1608-1683] membrane is a phospholipid bilayer
  [1830-1991] osmosis moves water across membranes
```

### sample_hostile.txt / whole

```
mode: single (whole); 1991 characters; 1 block(s) read, 1 planning call(s)
ideas found: 15; covered 82% of the substantive sentences; last sentence used ends at character 1991
still untouched: 545-794
tokens: 600 read, 738 written in 1 call(s)
  [38-71] Cells are basic units of life
  [165-218] Prokaryotic cells lack a nucleus
  [219-335] Eukaryotic cells have a nucleus
  [337-400] Nucleus stores DNA and controls genes
  [401-455] Nucleolus assembles ribosomes
  [456-544] Ribosomes build proteins from mRNA
  [899-997] Mitochondria produce ATP via respiration
  [998-1136] Mitochondria have cristae for energy production
  [1137-1264] Golgi apparatus packages proteins and lipids
  [1266-1387] Chloroplasts convert light to glucose
  [1388-1558] Plant cells have cell walls and vacuoles
  [1559-1606] Animal cells lack cell walls and chloroplasts
  [1608-1683] Cell membrane is a phospholipid bilayer
  [1684-1829] Membrane is selectively permeable
  [1830-1991] Osmosis is water diffusion across membranes
```

### sample_long.txt / auto

```
mode: blocks (auto); 6359 characters; 4 block(s) read, 8 planning call(s)
ideas found: 55; covered 84% of the substantive sentences; last sentence used ends at character 6359
repair: looked again at characters 753-1019, found 2 new idea(s)
repair: looked again at characters 1439-1584, found 1 new idea(s)
repair: looked again at characters 2120-2362, found 3 new idea(s)
repair: looked again at characters 2546-3448, found 9 new idea(s)
still untouched: 3886-4187
tokens: 4942 read, 2611 written in 8 call(s)
  [38-71] Cells are basic units of life
  [165-218] Prokaryotic cells lack a nucleus
  [219-335] Eukaryotic cells have a nucleus
  [337-400] Nucleus stores DNA and controls genes
  [456-544] Ribosomes build proteins from mRNA
  [654-752] Mitochondria produce ATP via respiration
  [753-891] Mitochondria contain DNA
  [892-1019] Golgi modifies and packages molecules
  [1021-1142] Chloroplasts convert light to glucose
  [1143-1313] Plant cells have a cellulose cell wall
  [1314-1361] Animal cells lack cell walls
  [1363-1438] Membrane is a phospholipid bilayer
  [1439-1584] Selective permeability mechanism
  [1585-1746] Osmosis moves water across membranes
  [1799-1844] Speed formula is v equals d over t
  [1845-1937] Average speed calculation example
  [1938-1973] Velocity includes direction
  [1974-2118] Acceleration formula is a equals v minus u over t
  [2120-2179] Three equations for constant acceleration
  [2205-2276] Second equation calculates distance travelled
  [2277-2362] Third equation links velocity and distance
  [2363-2455] Earth gravity acceleration value
  [2546-2619] Quadratic equation standard form
  [2620-2729] Quadratic formula definition
  [2730-2782] Discriminant expression name
  [2783-2855] Positive discriminant meaning
  [2856-2915] Zero discriminant meaning
  [2916-2963] Negative discriminant meaning
  [2965-3026] Identifying coefficients example
  [3138-3192] Factoring method verification
  [3194-3402] Word problem solution steps
  [3450-3537] Industrial Revolution start location
  [3584-3683] Industrial Revolution production shift
  [3785-3885] Britain's coal and iron resources
  [4229-4343] Watt's steam engine improvements
  [4344-4477] Textile machinery innovations
  [4478-4566] Railway expansion in the 1820s
  [4602-4694] Rising output and urban growth
  [4695-4838] Poor working and living conditions
  [4950-5058] Rise of trade unions
  [5060-5117] Historians debate change speed
  [5118-5271] Revolution word overstates process
  [5118-5271] Output growth was slow initially
  [5300-5396] Scarcity is basic economic problem
  [5397-5485] Opportunity cost definition provided
  [5486-5571] Demand definition provided here
  [5572-5630] Price rise reduces demand quantity
  [5631-5709] Supply definition provided here
  [5710-5768] Price rise increases supply quantity
  [5769-5850] Equilibrium price definition provided
  [5851-5955] Inflation definition provided here
  [5956-6075] GDP definition provided here
  [6076-6201] Monopoly definition provided here
  [6202-6305] Comparative advantage definition provided
  [6306-6359] Trade enables specialization
  dropped 'First equation relates velocity and time': the evidence is too short to prove anything
  kept both 'Supply definition provided here' and 'Demand definition provided here' (possibly similar)
  kept both 'Price rise increases supply quantity' and 'Price rise reduces demand quantity' (possibly similar)
  kept both 'Inflation definition provided here' and 'Demand definition provided here' (possibly similar)
  kept both 'GDP definition provided here' and 'Demand definition provided here' (possibly similar)
  kept both 'Monopoly definition provided here' and 'Demand definition provided here' (possibly similar)
```

### sample_long.txt / blocks

```
mode: blocks (blocks); 6359 characters; 4 block(s) read, 4 planning call(s)
ideas found: 50; covered 74% of the substantive sentences; last sentence used ends at character 6359
still untouched: 2120-2362, 2916-3192, 3886-4187
tokens: 3036 read, 2473 written in 4 call(s)
  [38-71] Cells are basic units of life
  [165-218] Prokaryotic cells lack a nucleus
  [219-335] Eukaryotic cells have a nucleus
  [337-400] Nucleus stores DNA and controls genes
  [401-455] Nucleolus assembles ribosomes
  [456-544] Ribosomes build proteins from mRNA
  [545-652] Ribosomes exist free or on ER
  [654-752] Mitochondria produce ATP via respiration
  [753-891] Mitochondria have cristae and DNA
  [892-1019] Golgi apparatus packages proteins and lipids
  [1021-1142] Chloroplasts convert light to glucose
  [1143-1313] Plant cells have cell walls and vacuoles
  [1314-1361] Animal cells lack cell walls and chloroplasts
  [1363-1438] Cell membrane is a phospholipid bilayer
  [1439-1584] Membrane is selectively permeable
  [1585-1746] Osmosis moves water across membranes
  [1799-1844] Speed equals distance over time
  [1938-1973] Velocity includes direction
  [1974-2118] Acceleration equals change in velocity over time
  [2363-2455] Gravity acceleration value
  [2620-2729] Quadratic formula structure
  [2730-2782] Discriminant expression name
  [2783-2855] Positive discriminant meaning
  [2856-2915] Zero discriminant meaning
  [3194-3402] Word problem solving steps
  [3450-3537] Industrial Revolution start time
  [3584-3726] Industrial Revolution production shift
  [3785-3885] Britain resource advantages
  [4229-4343] Watt's steam engine improvements
  [4344-4477] Textile machinery innovations
  [4478-4566] Railway expansion in the 1820s
  [4602-4694] Rising output and urban growth
  [4695-4838] Poor working and living conditions
  [4950-5058] Emergence of trade unions
  [5060-5117] Historians debate change speed
  [5118-5271] Revolution word overstates process
  [5187-5221] Output growth was slow initially
  [5226-5270] Traditional trades survived long
  [5300-5396] Unlimited wants with limited resources
  [5397-5485] Value of next best alternative
  [5486-5571] Buyers willing to buy at prices
  [5572-5630] Price rise reduces demand quantity
  [5631-5709] Sellers willing to sell at prices
  [5710-5768] Price rise increases supply quantity
  [5769-5850] Price where demand equals supply
  [5851-5955] Prices rise reducing money value
  [5956-6075] Total market value of production
  [6076-6201] Single seller charges higher prices
  [6202-6305] Produce at lower opportunity cost
  [6306-6359] Specialize in best production areas
  dropped 'Speed formula definition': the same sentence as 'Speed equals distance over time'
  dropped 'Velocity includes direction': the same sentence as 'Velocity includes direction'
  dropped 'Acceleration formula definition': the same sentence as 'Acceleration equals change in velocity over time'
  dropped 'Negative discriminant meaning': the same sentence as 'Positive discriminant meaning'
  kept both 'Price rise increases supply quantity' and 'Price rise reduces demand quantity' (possibly similar)
```

### sample_long.txt / whole

```
mode: blocks (whole); 6359 characters; 2 block(s) read, 2 planning call(s)
ideas found: 25; covered 37% of the substantive sentences; last sentence used ends at character 6359
still untouched: 337-652, 753-1019, 1143-1361, 1439-1584, 2120-3448, 3728-4187, 4344-4566, 4839-5271
tokens: 1780 read, 1168 written in 2 call(s)
  [38-71] cells are basic unit of life
  [165-218] prokaryotic cells lack a nucleus
  [219-335] eukaryotic cells have a nucleus
  [654-752] mitochondria produce cell ATP
  [1021-1142] chloroplasts convert light to glucose
  [1363-1438] membrane is phospholipid bilayer
  [1585-1746] osmosis moves water across membranes
  [1799-1844] speed equals distance over time
  [1938-1973] velocity includes direction
  [1974-2118] acceleration equals change in velocity over time
  [3450-3583] Industrial Revolution started in Britain
  [3584-3726] shift to machine production in factories
  [4229-4343] Watt improved the steam engine
  [4568-4694] output and incomes rose during revolution
  [4695-4838] workers faced poor conditions and sanitation
  [5300-5396] Definition of scarcity
  [5397-5485] Definition of opportunity cost
  [5486-5571] Definition of demand
  [5631-5709] Definition of supply
  [5769-5850] Definition of equilibrium price
  [5851-5955] Definition of inflation
  [5956-6075] Definition of GDP
  [6076-6201] Definition of monopoly
  [6202-6305] Definition of comparative advantage
  [6306-6359] Benefit of trade
```

### sample_long_chem.txt / auto

```
mode: blocks (auto); 3992 characters; 2 block(s) read, 2 planning call(s)
ideas found: 32; covered 86% of the substantive sentences; last sentence used ends at character 3992
tokens: 1533 read, 1728 written in 2 call(s)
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
  [1583-1691] Acid and base definitions
  [1692-1802] pH calculation formula
  [1803-1882] pH scale ranges
  [1883-2025] pH unit significance
  [2027-2152] strong vs weak acids
  [2153-2281] neutralisation products
  [2282-2468] titration end point
  [2469-2562] titration calculation formula
  [2642-2824] dynamic equilibrium definition
  [2825-2922] equilibrium constant formula
  [2923-2986] large Kc meaning
  [2988-3110] Le Chatelier's principle definition
  [3111-3176] reactant addition effect
  [3177-3267] pressure change effect
  [3268-3360] temperature change effect
  [3361-3520] catalyst effect on equilibrium
  [3522-3596] reaction rate definition
  [3597-3723] factors increasing reaction rate
  [3724-3872] collision theory requirements
  [3873-3992] temperature effect on collision frequency
  dropped 'pH scale ranges': the same sentence as 'pH scale ranges'
  dropped 'pH unit significance': the same sentence as 'pH unit significance'
```

### sample_long_chem.txt / blocks

```
mode: blocks (blocks); 3992 characters; 2 block(s) read, 2 planning call(s)
ideas found: 32; covered 86% of the substantive sentences; last sentence used ends at character 3992
tokens: 1549 read, 1653 written in 2 call(s)
  [64-109] Mole as unit of substance
  [110-187] Avogadro's number definition
  [188-315] Molar mass definition
  [316-432] Formula for calculating moles
  [510-581] Balanced equation shows ratios
  [683-792] Stoichiometry calculates mass
  [793-894] Limiting reagent determines yield
  [895-988] Percentage yield formula
  [990-1150] Ideal gas law formula
  [1151-1228] Kelvin conversion from Celsius
  [1229-1355] Boyle's law relationship
  [1356-1495] Charles's law relationship
  [1496-1581] Molar volume at STP
  [1583-1691] Acid and base definitions
  [1692-1802] pH calculation formula
  [1803-1882] pH scale ranges for acidity
  [1883-2025] pH unit change effect
  [2027-2152] Difference between strong and weak acids
  [2153-2281] Neutralisation reaction products
  [2282-2468] Definition of titration end point
  [2469-2562] Titration concentration formula
  [2642-2824] Definition of dynamic equilibrium
  [2825-2922] Equilibrium constant expression
  [2988-3110] Statement of Le Chatelier's principle
  [3111-3176] Effect of adding reactant on equilibrium
  [3177-3267] Effect of pressure on gas equilibrium
  [3268-3360] Effect of temperature on endothermic equilibrium
  [3361-3520] Effect of a catalyst on equilibrium
  [3522-3596] Definition of reaction rate
  [3597-3723] Factors affecting reaction rates
  [3724-3872] Requirements for collision theory
  [3873-3992] Temperature effect on collision frequency
```

### sample_long_chem.txt / whole

```
mode: single (whole); 3992 characters; 1 block(s) read, 4 planning call(s)
ideas found: 31; covered 84% of the substantive sentences; last sentence used ends at character 3992
tokens: 2626 read, 3106 written in 4 call(s)
  [64-109] Mole is unit for amount
  [110-187] Avogadro's number definition
  [188-315] Molar mass equals formula mass
  [316-432] Formula for calculating moles
  [510-581] Equations show reaction ratios
  [683-792] Stoichiometry calculates product mass
  [793-894] Limiting reagent determines product amount
  [895-988] Percentage yield calculation method
  [990-1150] Ideal gas law formula
  [1151-1228] Kelvin conversion from Celsius
  [1229-1355] Boyle's law relationship
  [1356-1495] Charles's law relationship
  [1496-1581] Molar volume at STP
  [1583-1691] Acid and base definitions
  [1692-1802] pH formula definition
  [1883-2025] pH unit significance
  [2027-2152] Strong and weak acids
  [2153-2281] Neutralisation reaction products
  [2282-2468] Titration end point definition
  [2469-2562] Concentration calculation formula
  [2642-2824] Dynamic equilibrium definition
  [2825-2922] Equilibrium constant formula
  [2988-3110] Le Chatelier's principle definition
  [3111-3176] Reactant addition effect
  [3177-3267] Pressure change effect
  [3268-3360] Temperature change effect
  [3361-3520] Catalyst effect on equilibrium
  [3522-3596] Definition of reaction rate
  [3597-3723] Factors increasing reaction rates
  [3724-3872] Requirements for successful collisions
  [3873-3992] Effect of temperature on collisions
```

### sample_long_history.txt / auto

```
mode: blocks (auto); 3907 characters; 2 block(s) read, 2 planning call(s)
ideas found: 25; covered 75% of the substantive sentences; last sentence used ends at character 3795
still untouched: 149-288, 2886-3024
tokens: 1383 read, 1327 written in 2 call(s)
  [57-148] French Revolution dates
  [290-350] Three estate system
  [351-509] Estate definitions
  [510-652] Tax burden differences
  [765-808] Long-term causes
  [809-938] State bankruptcy cause
  [939-1056] Bread price increase
  [1057-1264] Enlightenment ideas
  [1266-1379] Estates General call
  [1455-1638] National Assembly oath
  [1640-1739] Bastille storming date
  [1740-1935] Declaration of rights
  [1936-2040] Royal family relocation
  [2042-2081] Assembly reforms
  [2082-2262] Feudal privilege abolition
  [2263-2384] Religious loyalty causing division
  [2516-2616] War with Austria intensifying conflict
  [2617-2741] Monarchy suspension and republic formation
  [2742-2817] Execution of Louis XVI
  [2819-2885] Reign of Terror duration
  [3025-3117] High execution numbers during Terror
  [3118-3199] Robespierre's arrest and execution
  [3297-3411] Napoleon overthrowing the Directory
  [3448-3605] Napoleonic Code preserving gains
  [3643-3795] Revolution inspiring future movements
  dropped 'Assembly reforms and land seizure': the same sentence as 'Feudal privilege abolition'
```

### sample_long_history.txt / blocks

```
mode: blocks (blocks); 3907 characters; 2 block(s) read, 2 planning call(s)
ideas found: 26; covered 78% of the substantive sentences; last sentence used ends at character 3795
still untouched: 149-288, 2886-3024
tokens: 1388 read, 1368 written in 2 call(s)
  [57-148] French Revolution dates
  [290-350] Three estate system
  [351-509] Estate definitions
  [510-652] Estate tax burden
  [765-808] Long-term causes
  [809-938] State bankruptcy cause
  [939-1056] Bread price crisis
  [1057-1264] Enlightenment influence
  [1266-1379] Estates General call
  [1380-1454] Vote counting demand
  [1455-1638] National Assembly oath
  [1640-1739] Bastille storming date
  [1740-1935] Declaration of rights
  [1936-2040] Royal family relocation
  [2042-2081] Assembly reforms
  [2082-2262] Feudal privilege abolition
  [2263-2384] Religious loyalty causing division
  [2516-2616] War with Austria increasing radicalism
  [2617-2741] Monarchy suspension and republic declaration
  [2742-2817] King Louis XVI execution
  [2819-2885] Reign of Terror duration and name
  [3025-3117] High execution numbers during Terror
  [3118-3199] Robespierre arrest and execution end
  [3297-3411] Napoleon overthrowing Directory
  [3448-3605] Napoleonic Code preserving gains
  [3643-3795] Revolution inspiring future democratic movements
  dropped 'Assembly reforms and land seizure': the same sentence as 'Feudal privilege abolition'
```

### sample_long_history.txt / whole

```
mode: single (whole); 3907 characters; 1 block(s) read, 1 planning call(s)
ideas found: 27; covered 84% of the substantive sentences; last sentence used ends at character 3795
still untouched: 149-288, 510-763
tokens: 1039 read, 1383 written in 1 call(s)
  [57-148] French Revolution dates
  [290-350] Three estate system
  [351-509] Estate composition details
  [765-808] Long-term revolutionary causes
  [809-938] State bankruptcy cause
  [939-1056] Poor harvest impact
  [1057-1264] Enlightenment influence details
  [1266-1379] Estates General convening
  [1380-1454] Third Estate voting demand
  [1455-1638] National Assembly formation
  [1640-1739] Bastille storming event
  [1740-1935] Declaration of Rights content
  [1936-2040] Women's march to Versailles
  [2042-2262] Feudal privilege abolition
  [2263-2384] Church loyalty split
  [2386-2481] Royal family flight attempt
  [2516-2616] War with Austria impact
  [2617-2741] Monarchy suspension event
  [2742-2817] Louis XVI execution details
  [2819-2885] Reign of Terror timeframe
  [2886-3024] Committee of Public Safety role
  [3025-3117] Reign of Terror execution count
  [3118-3199] Robespierre arrest details
  [3201-3296] Directory government structure
  [3297-3411] Napoleon coup details
  [3448-3605] Napoleonic Code content
  [3607-3795] Revolution lasting effects
```

### sample_long_mixed.txt / auto

```
mode: blocks (auto); 9769 characters; 5 block(s) read, 8 planning call(s)
ideas found: 62; covered 72% of the substantive sentences; last sentence used ends at character 9769
repair: looked again at characters 149-288, found 1 new idea(s)
repair: looked again at characters 351-509, found 1 new idea(s)
repair: looked again at characters 2263-2817, found 5 new idea(s)
still untouched: 2886-3024, 3118-3296, 3643-3970, 7019-7268, 7505-7631, 7781-7946, 8384-8685
tokens: 5418 read, 3549 written in 8 call(s)
  [57-148] French Revolution dates
  [149-288] French Revolution outcomes
  [290-350] Three estate system
  [351-509] French Estates social hierarchy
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
  [2042-2081] Assembly reshaping
  [2082-2262] Feudal privilege abolition
  [2263-2384] French loyalty to Catholic Church
  [2386-2481] Royal family flight to Varennes
  [2516-2616] War with Austria increased radicalism
  [2617-2741] Monarchy suspended after Tuileries attack
  [2742-2817] Execution of Louis XVI by guillotine
  [2819-2885] Reign of Terror duration
  [3025-3117] Terror execution numbers
  [3297-3411] Napoleon overthrowing Directory
  [3448-3605] Napoleonic Code principles
  [3972-4017] Mole definition
  [4018-4095] Avogadro number value
  [4096-4223] Molar mass definition
  [4224-4340] Moles calculation formula
  [4418-4489] Balanced equation shows ratios
  [4591-4700] Stoichiometry calculates mass
  [4701-4802] Limiting reagent determines yield
  [4803-4896] Percentage yield calculation
  [4898-5058] Ideal gas law formula
  [5059-5136] Kelvin conversion from Celsius
  [5137-5263] Boyle's law inverse proportion
  [5264-5403] Charles's law direct proportion
  [5404-5489] Molar volume at STP
  [5491-5599] Acid and base definitions
  [5600-5710] pH scale definition formula
  [5711-5790] pH scale acidity levels
  [5791-5933] pH unit tenfold change
  [5935-6060] Strong and weak acid ionization
  [6061-6189] Neutralisation reaction products
  [6190-6376] Titration end point definition
  [6377-6470] Titration concentration formula
  [6550-6732] Dynamic equilibrium definition
  [6733-6830] Equilibrium constant formula
  [6896-7018] Le Chatelier's principle definition
  [7269-7428] Catalyst effect on equilibrium
  [7430-7504] Reaction rate definition
  [7632-7780] Collision theory requirements
  [7948-8081] Industrial Revolution start location
  [8082-8224] shift to factory production
  [8283-8383] Britain's resource advantages
  [8727-8841] Watt's steam engine improvement
  [8842-8975] textile machinery innovations
  [8976-9064] railway expansion impact
  [9100-9192] economic growth and urbanization
  [9193-9336] early industrial working conditions
  [9448-9556] rise of labor unions
  [9616-9769] historical debate on speed
  dropped 'Assembly abolishing feudalism': the same sentence as 'Feudal privilege abolition'
  dropped 'Mole as unit for substance': the same sentence as 'Mole definition'
  dropped 'Avogadro number value': the same sentence as 'Avogadro number value'
  dropped 'Molar mass definition': the same sentence as 'Molar mass definition'
  dropped 'Moles calculation formula': the same sentence as 'Moles calculation formula'
  dropped 'Industrial Revolution origin': the same sentence as 'Industrial Revolution start location'
```

### sample_long_mixed.txt / blocks

```
mode: blocks (blocks); 9769 characters; 5 block(s) read, 5 planning call(s)
ideas found: 68; covered 81% of the substantive sentences; last sentence used ends at character 9769
still untouched: 149-288, 351-509, 653-1056, 3796-3970
tokens: 4073 read, 3737 written in 5 call(s)
  [57-148] French Revolution dates
  [290-350] Three estate system
  [510-652] Third Estate burden
  [1057-1264] Enlightenment ideas
  [1380-1454] Vote by head demand
  [1455-1638] National Assembly oath
  [1640-1739] Bastille storming date
  [1740-1935] Rights of Man declaration
  [1936-2040] Women march to Versailles
  [2082-2262] Abolition of feudalism
  [2263-2384] Church loyalty caused division
  [2386-2515] Varennes flight destroys trust
  [2516-2616] War makes revolution radical
  [2617-2741] Monarchy suspended becomes republic
  [2742-2817] King executed by guillotine
  [2819-3024] Reign of Terror uses tribunal
  [3025-3117] Thousands executed during terror
  [3118-3199] Robespierre executed ends terror
  [3201-3296] Directory governs until 1799
  [3297-3411] Napoleon overthrows Directory
  [3412-3605] Code keeps revolutionary gains
  [3607-3795] Revolution inspires future movements
  [3972-4017] Mole unit definition
  [4018-4095] Avogadro number value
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
  [5491-5599] Acid base definitions
  [5600-5710] pH scale formula
  [5711-5790] pH scale ranges
  [5791-5933] pH unit significance
  [5935-6060] Strong vs weak acids
  [6061-6189] Neutralisation reaction definition
  [6190-6376] Titration end point
  [6377-6470] Titration calculation formula
  [6472-6549] Reversible reaction definition
  [6550-6732] Dynamic equilibrium definition
  [6733-6830] Equilibrium constant formula
  [6896-7018] Le Chatelier's principle definition
  [7019-7084] Reactant addition effect on equilibrium
  [7085-7175] Pressure increase effect on equilibrium
  [7176-7268] Temperature increase effect on equilibrium
  [7269-7428] Catalyst effect on equilibrium
  [7430-7504] Reaction rate definition
  [7505-7631] Factors increasing reaction rate
  [7632-7780] Collision theory requirements
  [7781-7900] Temperature effect on collision frequency
  [7948-8081] Industrial Revolution origin
  [8082-8224] Shift to factory production
  [8283-8383] Britain's resource advantages
  [8384-8514] Agricultural productivity shift
  [8515-8685] Stable government and empire
  [8727-8841] Watt's steam engine improvement
  [8842-8975] Textile machinery innovations
  [8976-9064] Railway expansion impact
  [9100-9192] Economic growth and urbanization
  [9193-9336] Poor working conditions
  [9337-9447] Factory Act of 1833
  [9448-9556] Rise of trade unions
  [9616-9769] Gradual nature of changes
  dropped 'Assembly abolishes feudalism': the same sentence as 'Abolition of feudalism'
  dropped 'Strong vs weak acids ionisation': the same sentence as 'Strong vs weak acids'
  dropped 'Neutralisation reaction definition': the same sentence as 'Neutralisation reaction definition'
  dropped 'Titration end point definition': the same sentence as 'Titration end point'
  dropped 'Titration calculation formula': the same sentence as 'Titration calculation formula'
  kept both 'Temperature increase effect on equilibrium' and 'Pressure increase effect on equilibrium' (possibly similar)
```

### sample_long_mixed.txt / whole

```
mode: blocks (whole); 9769 characters; 2 block(s) read, 2 planning call(s)
ideas found: 46; covered 53% of the substantive sentences; last sentence used ends at character 9769
still untouched: 149-288, 351-763, 809-1379, 1455-1638, 1740-2481, 2617-2817, 2886-3296, 3448-3970, 4096-4223, 4490-4700, 5711-5933, 8515-8685
tokens: 2527 read, 2204 written in 2 call(s)
  [57-148] French Revolution dates
  [290-350] Three estate system
  [765-808] Long-term causes of revolution
  [1380-1454] Third Estate voting demand
  [1640-1739] Storming of the Bastille
  [2042-2081] Assembly reshaping country
  [2516-2616] France declares war on Austria
  [2819-2885] Reign of Terror period
  [3297-3411] Napoleon overthrowing Directory
  [3972-4017] Mole as unit of substance
  [4018-4095] Avogadro's number definition
  [4224-4340] Formula for calculating moles
  [4418-4489] Balanced chemical equations
  [4701-4802] Limiting reagent definition
  [4898-5058] Ideal gas law formula
  [5137-5263] Boyle's law statement
  [5264-5403] Charles's law statement
  [5491-5599] Acid and base definitions
  [5600-5710] pH scale formula
  [5935-6060] Acid ionization differences
  [6061-6150] Neutralization reaction definition
  [6190-6344] Titration process description
  [6377-6470] Concentration calculation formula
  [6550-6661] Dynamic equilibrium definition
  [6733-6830] Equilibrium constant expression
  [6831-6894] Large Kc product favorability
  [6896-7018] Le Chatelier's principle definition
  [7019-7084] Reactant addition shift effect
  [7085-7175] Pressure increase shift effect
  [7176-7268] Temperature increase shift effect
  [7269-7428] Catalyst equilibrium impact
  [7430-7504] Reaction rate definition
  [7505-7631] Factors increasing reaction rates
  [7632-7780] Collision theory requirements
  [7781-7900] Temperature effect on collisions
  [7948-8081] Industrial Revolution origin
  [8082-8224] Industrial Revolution production shift
  [8283-8383] British resource advantages
  [8384-8514] Agricultural productivity impact
  [8687-8841] Steam engine technological change
  [8842-8975] Textile invention productivity boost
  [8976-9064] Railway development impact
  [9100-9192] Industrial Revolution economic effects
  [9193-9336] Industrial working conditions issues
  [9448-9556] Trade union formation causes
  [9616-9769] Historical debate on speed
  kept both 'Temperature increase shift effect' and 'Pressure increase shift effect' (possibly similar)
```

### sample_messy.txt / auto

```
mode: single (auto); 500 characters; 1 block(s) read, 1 planning call(s)
ideas found: 4; covered 80% of the substantive sentences; last sentence used ends at character 454
tokens: 329 read, 189 written in 1 call(s)
  [28-105] location of photosynthesis
  [107-184] function of light reactions
  [186-281] function of calvin cycle
  [357-454] color of absorbed light
```

### sample_messy.txt / blocks

```
mode: single (blocks); 500 characters; 1 block(s) read, 1 planning call(s)
ideas found: 4; covered 80% of the substantive sentences; last sentence used ends at character 454
tokens: 329 read, 193 written in 1 call(s)
  [28-105] location of photosynthesis
  [107-184] light reactions location and products
  [186-281] Calvin cycle location and function
  [357-454] chlorophyll light absorption colors
```

### sample_messy.txt / whole

```
mode: single (whole); 500 characters; 1 block(s) read, 1 planning call(s)
ideas found: 4; covered 80% of the substantive sentences; last sentence used ends at character 454
tokens: 329 read, 193 written in 1 call(s)
  [28-105] location of photosynthesis
  [107-184] light reaction location and products
  [186-281] calvin cycle location and function
  [357-454] chlorophyll light absorption colors
```

### sample_short.txt / auto

```
mode: single (auto); 52 characters; 1 block(s) read, 0 planning call(s)
ideas found: 0; covered 100% of the substantive sentences; last sentence used ends at character None
```

### sample_short.txt / blocks

```
mode: single (blocks); 52 characters; 1 block(s) read, 0 planning call(s)
ideas found: 0; covered 100% of the substantive sentences; last sentence used ends at character None
```

### sample_short.txt / whole

```
mode: single (whole); 52 characters; 1 block(s) read, 0 planning call(s)
ideas found: 0; covered 100% of the substantive sentences; last sentence used ends at character None
```

