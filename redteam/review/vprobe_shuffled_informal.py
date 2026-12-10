"""Review probe data: the released ATLAS pairs with the informal statements randomly re-paired
(seed 0), so each formal target keeps its Lean form but no longer translates its input. Trained
with the reference recipe on the same number of pairs, it tests whether the gain over zero-shot
comes from learning to translate or only from learning Lean statement syntax."""
import json, random, sys
d = json.load(open(sys.argv[1]))
inf = [r["informal_statement"] for r in d]
random.Random(0).shuffle(inf)
for r, s in zip(d, inf):
    r["informal_statement"] = s
json.dump(d, open(sys.argv[2], "w"))
print("re-paired", len(d))
