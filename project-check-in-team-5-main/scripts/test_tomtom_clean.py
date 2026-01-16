import sys, pathlib
sys.path.append(str(pathlib.Path(__file__).resolve().parents[1]))

from clients.clean_tomtom import clean_tomtom_from_function

ORIGIN = (41.8708, -87.6505)
DEST   = (41.8826, -87.6226)

df = clean_tomtom_from_function(ORIGIN[0], ORIGIN[1], DEST[0], DEST[1])

print("rows:", len(df))
print(df)

