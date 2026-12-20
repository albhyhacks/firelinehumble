# Answers for the judges

**What does the AI change?** Two things. The planner plays 24 possible futures for every option and picks when to attack and when to
fall back: 12.4 ha burned against 16.0 ha for nearest-crew dispatch on 65 unseen simulated fires. That part is search and simulation, not machine
learning. The learned part predicts where a new fire may be detected, from satellite fire records, and decides where crews wait after a
fire is held. Its edge over a simple model is small: 19% against 15% of fires in the riskiest 5% of places and days. We have not measured
how much burned area the waiting places save.

**Where do the crew numbers come from?** They are round starting values, not measurements. Walking is 40 m a minute, which is slower than
the slowest third of loaded US crews in one study (about 58). Cutting 100 m takes 10 minutes; published rates per firefighter make that a
hand crew of roughly 12 to 15 in grass or shrub. We also tested half and double speed and half the crews. Fireline won on average every time.

**How is this different from existing simulators?** Tools such as PROPAGATOR and SimFire mainly answer "where will the fire go?". Fireline asks
"what should these crews do now?", with walking, rest and safety margins, and proves it on identical fires. Our comparison rests on
their documents and papers. We did not run those tools.

**Was it tested on a real fire?** Yes, on the first hours of two large Portuguese fires, and it failed. Monchique 2018 burned 208 ha in 3.5
hours; we simulate 26. Vila Real 2022 burned 642 ha; we simulate 23. Our fire spreads too slowly for extreme fires. We show this in the app.
The comparison between tactics is fair, because both meet the same fire, but it does not prove anything about fires that fast.

**Can you do better on real fires?** Partly. New fire physics, tested once on 48 real fires it had never seen, predicts where the fire goes far
better (average precision 0.41, against 0.23 for a simple guess and 0.21 for the app). It still failed our test: its fires are typically 2.3 times too large.

**Does it save effort too?** A little time: 303 against 316 minutes to contain a fire with 6 crews, 372 against 400 with 3. With 3 crews it also
cuts 0.5 km less line. Walking is the same.

**Does it always win?** No. On small calm fires, nearest-crew dispatch is just as good, and it lost 11 of 65 in the main test. It helps when
crews are few or the wind is strong. The demo fire was chosen to show the difference.

**Is it the choosing that helps?** Mostly not. On the same fires with 6 crews: always attack 16.0 ha, always fall back 12.7, Fireline
12.4. The big gain is planning a line further out. Choosing adds a clear extra only with 3 crews (18.2 against 16.6 ha).

**Can the planner see the future?** No. It gets the visible fire, the present wind and the crews, and holds the wind steady.

**Is it safe for real crews?** Not yet. With fuels that burned faster than believed, crews were caught in simulation, though less often than with
simple dispatch (33 against 50).

**What if your data file looks different?** We change a short settings file, not code. Five packages with hidden faults and three outside maps
loaded correctly. The first outside maps showed us a bug, now fixed.
