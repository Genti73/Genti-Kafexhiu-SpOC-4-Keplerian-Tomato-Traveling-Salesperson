import json, sys
from submission_helper import create_submission
x = json.load(open(sys.argv[1]))["x"]
create_submission("spoc-4-keplerian-tomato-traveling-salesperson", "large", x,
                  "submission_large.json", "Genti Kafexhiu", "Lazy beam search with plane-sweep rules + fine time refinement")
print("U krijua submission_large.json")
