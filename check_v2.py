"""Check the files added in version 2 using only their own and the older ones: python check_v2.py

Standard library only. This checks that
  - the letters read by the edition (certain, uncertain or above the line, one of the 24) are 1,764: 1,571 in letters.csv, the
    other 193 in missing_letters.csv, none in both;
  - every box of missing_letters.csv is a box on a segment that shows its line, and none of them covers another letter's box;
  - every blank window is a square of the size given in missing_summary.json, touches no letter box (drawn or predicted) of its
    segment, and has at most 10% of its area in common with another blank; there are at most 2,000.
  - the counts of data/two_maps_blind_summary.json and data/legibility_summary.json come out of their csv files;
  - so do those of data/placed_summary.json (the table of docs/place-text.md), with the distances measured again from letters.csv;
  - data/agents_blind.csv gives the counts of the two agents in docs/reading.md;
  - data/taught_reader.csv and data/found_letters.csv give the counts of data/taught_reader_summary.json (docs/teach.md);
  - data/planted_errors.csv gives the shares of wrong letters found and right ones blamed in docs/place-text.md;
  - the page in viewer/ shows the text of the edition and every box of letters.csv in its place.
Prints a short report. Exits 1 if something is wrong."""
import csv
import json
import sys
from collections import defaultdict
from pathlib import Path
from statistics import median

DATA = Path(__file__).resolve().parent / "data"
MM = 2.399e-3                                       # one pixel of the official map, in mm
GREEK = set("ΑΒΓΔΕΖΗΘΙΚΛΜΝΞΟΠΡΣΤΥΦΧΨΩ")
READ = ("certain", "uncertain", "above_line")
BOX = ("box_x0", "box_y0", "box_x1", "box_y1")
errors = []


def rows(name):
    return list(csv.DictReader(open(DATA / name, encoding="utf-8")))


def box(r):
    return [float(r[k]) for k in BOX] if r["box_x0"] else None


def gap(a, b):
    """Distance in pixels between two boxes, 0 if they touch or overlap"""
    return (max(a[0] - b[2], b[0] - a[2], 0) ** 2 + max(a[1] - b[3], b[1] - a[3], 0) ** 2) ** .5


def overlap(a, b):
    return min(a[2], b[2]) > max(a[0], b[0]) and min(a[3], b[3]) > max(a[1], b[1])


def key(r):
    return int(r["column"]), int(r["line"]), int(r["index"])


read = {(e["column"], e["line"], i) for e in json.load(open(DATA / "edition_lines.json", encoding="utf-8"))
        for i, (c, s) in enumerate(zip(e["letters"], e["states"])) if s in READ and c in GREEK}
letters, missing, blanks = rows("letters.csv"), rows("missing_letters.csv"), rows("blanks.csv")
placed, lost = {key(r) for r in letters} & read, {key(r) for r in missing}
print(f"letters read {len(read)}, in letters.csv {len(placed)}, in missing_letters.csv {len(lost)}")
if placed | lost != read or placed & lost:
    errors.append("letters.csv and missing_letters.csv do not split the letters read exactly")
summary = json.load(open(DATA / "missing_summary.json"))
if (summary["letters_read"], summary["missing_letters"], summary["blanks"]) != (len(read), len(lost), len(blanks)):
    errors.append("missing_summary.json disagrees with the csv files")

drawn, predicted = defaultdict(list), defaultdict(list)
for r in letters:
    drawn[r["segment"]].append(box(r))
for r in missing:
    if box(r):
        predicted[r["segment"]].append(box(r))
print(f"predicted boxes {sum(map(len, predicted.values()))}, without a place {sum(1 for r in missing if not box(r))} rows")
for r in missing:
    if box(r) and any(overlap(box(r), b) and min((b[2] - b[0]) * (b[3] - b[1]), (box(r)[2] - box(r)[0]) * (box(r)[3] - box(r)[1])) * .5 <
                      (min(box(r)[2], b[2]) - max(box(r)[0], b[0])) * (min(box(r)[3], b[3]) - max(box(r)[1], b[1])) for b in drawn[r["segment"]]):
        errors.append(f"predicted box covers a drawn box: column {r['column']} line {r['line']} index {r['index']}")

side = summary["window_mm"] / MM                   # MM is the size of one map pixel in mm
near, by_segment, most = [], defaultdict(list), 0.
for r in blanks:
    b = box(r)
    if abs(b[2] - b[0] - side) > 1 or abs(b[3] - b[1] - side) > 1:
        errors.append(f"a blank is not a window of {summary['window_mm']} mm on {r['segment']}")
    by_segment[r["segment"]].append(b)
for s, boxes in by_segment.items():
    for i, b in enumerate(boxes):
        near += [gap(b, o) * MM for o in drawn[s] + predicted[s]]
        errors += [f"a blank touches a letter box on {s}" for o in drawn[s] + predicted[s] if overlap(b, o)]
        for o in boxes[:i]:
            if overlap(b, o):
                common = (min(b[2], o[2]) - max(b[0], o[0])) * (min(b[3], o[3]) - max(b[1], o[1])) / ((b[2] - b[0]) * (b[3] - b[1]))
                most = max(most, common)
print(f"blanks {len(blanks)}, nearest letter box (drawn or predicted) {min(near):.3f} mm, largest common area {most:.1%}")
if most > 0.10 or len(blanks) > 2000:
    errors.append("blanks overlap by more than 10%, or there are more than 2,000")

blind, told = rows("two_maps_blind.csv"), json.load(open(DATA / "two_maps_blind_summary.json", encoding="utf-8"))
for j, d in told["judges"].items():
    for m, n in d["right"].items():
        if sum(r[f"{j}_{m}"] == r["letter"] for r in blind) != n:
            errors.append(f"two_maps_blind: {j} on {m} does not give {n}")
points = [100 * sum((r[f"{j}_1.129um"] == r["letter"]) - (r[f"{j}_2.399um"] == r["letter"]) for j in told["judges"] for r in blind) / len(blind) / len(told["judges"])]
if len(blind) != told["letters"] or abs(points[0] - told["mean_of_the_two_difference_points"]["mean"]) > .06:
    errors.append("two_maps_blind_summary.json disagrees with its csv")
legible, counts = rows("legibility.csv"), json.load(open(DATA / "legibility_summary.json", encoding="utf-8"))
for name, field in (("letterclass", "letterclass_recognised"), ("judge2", "judge2_recognised")):
    if sum(r[field] == "yes" for r in legible) != counts[name]["all"]["recognised"]:
        errors.append(f"legibility.csv disagrees with its summary on {name}")
print(f"two maps, blind: {len(blind)} letters, finer minus coarser {points[0]:+.1f} points; legibility: {len(legible)} letters")

at = {(r["segment"], *key(r)): ((box(r)[0] + box(r)[2]) / 2 * MM, (box(r)[1] + box(r)[3]) / 2 * MM) for r in letters if r["state"] in READ and r["ink"] != "none"}
put, table = rows("placed_letters.csv"), json.load(open(DATA / "placed_summary.json", encoding="utf-8"))["maps"]
for um, said in table.items():
    mine, columns = [r for r in put if r["map_um"] == um], defaultdict(list)
    for r in mine:
        k = r["segment"], *key(r)
        d = ((float(r["x_mm"]) - at[k][0]) ** 2 + (float(r["y_mm"]) - at[k][1]) ** 2) ** .5 if k in at else None
        if (d is None) != (r["drawn_mm"] == "") or d is not None and abs(d - float(r["drawn_mm"])) > .01:
            errors.append(f"placed_letters.csv: wrong distance for {k}")
        columns[k[:2]].append((d, k[1]))
    far = [q for v in columns.values() for q in v if q[0] is not None]
    even = [d for d, c in far if c % 2 == 0]
    share = lambda v, mm: sum(d <= mm for d in v) / len(v)
    right = sum(median(d for d, _ in v if d is not None) < 2 for v in columns.values() if any(d is not None for d, _ in v))
    all_of_them = [d for d, _ in far]
    got = (len(columns), right, len(mine), sum(r["on_map"] == "1" for r in mine), len(far), median(all_of_them), share(all_of_them, 1), share(all_of_them, 2), median(even), share(even, 1))
    want = (*(said[k] for k in ("columns_placed", "in_the_right_place", "letters", "on_papyrus", "compared", "median_mm", "within_1_mm", "within_2_mm")), *said["even_columns"].values())
    if any(abs(a - b) > .0051 for a, b in zip(got, want)):
        errors.append(f"placed_summary.json disagrees with placed_letters.csv on the {um} um maps: {got} {want}")
    print(f"placed by place_text.py on the {um} um maps: {got[0]} columns, {got[1]} in the right place; {got[4]} letters to compare, median {got[5]:.2f} mm, within 1 mm {got[6]:.0%}")

agents = [r for r in rows("agents_blind.csv") if r["counted"] == "yes"]
for test, kind, sure, want in (("first", "text", 2, (192, 204)), ("first", "text", 3, (76, 78)), ("final", "text", 2, (83, 91)), ("final", "text", 3, (35, 36)), ("first", "shuffled", 2, (55, 59))):
    mine = [r for r in agents if r["test"] == test and r["kind"] == kind and int(r["sure"]) >= sure and r["state"] == "certain"]
    if (sum(r["both_models"] == r["edition"] for r in mine), len(mine)) != want:
        errors.append(f"agents_blind.csv does not give {want[0]} of {want[1]} ({test} test, {kind}, {sure} or surer)")
if any(r["kind"] == "blank" for r in agents):
    errors.append("agents_blind.csv: a letter on blank papyrus")
print(f"two agents, blind: {len(agents)} letters on which both agreed")

lesson, told = rows("taught_reader.csv"), json.load(open(DATA / "taught_reader_summary.json", encoding="utf-8"))
test = [r for r in lesson if int(r["column"]) <= 12]
hits = lambda field: sum(r[field] == r["letter"] for r in test)
if [key(r) for r in lesson] != [key(r) for r in letters if r["state"] in READ and r["letter"] in GREEK and r["ink"] in ("clear", "damaged")]:
    errors.append("taught_reader.csv does not hold the letters with visible ink of letters.csv, in their order")
if (len(test), *(hits(k) for k in ("plain", "corrected", "recalibrated", "taught", "plain_1129", "recalibrated_1129", "taught_1129", "taught_both"))) != (
        told["rows"], *(told["map_2399um"][k] for k in ("plain", "corrected", "recalibrated", "taught")), *(told["map_1129um"][k] for k in ("plain", "recalibrated", "taught")), told["both_maps_averaged"]["taught"]):
    errors.append("taught_reader_summary.json disagrees with taught_reader.csv on columns 5 to 12")
for field, name in (("plain", "plain"), ("left_out", "left_out")):
    right, said = {key(r) for r in lesson if r[field] == r["letter"]}, told["one_column_left_out_all_letters_of_the_edition"][name]
    full = [c for c in {k[0] for k in read} if sum(k[0] == c for k in right) >= .7 * sum(k[0] == c for k in read)]
    if len(right) != said["recognised"] or sorted(full) != said["columns_at_70"]:
        errors.append(f"taught_reader_summary.json disagrees with taught_reader.csv on all the letters ({name})")
boxes_of = defaultdict(list)
for r in letters:
    if r["state"] in READ and r["letter"] in GREEK:
        boxes_of[r["segment"]].append(((box(r)[0] + box(r)[2]) / 2 * MM, (box(r)[1] + box(r)[3]) / 2 * MM, r["letter"]))
for um, name in (("2.399", "map_2399um"), ("1.129", "map_1129um")):
    said = told["without_places"][name]
    for reader in ("as_it_is", "taught", "taught_with_no_letter"):
        found = [r for r in rows("found_letters.csv") if r["map_um"] == um and r["reader"] == reader]
        for r in found:
            d, letter = min((((x - float(r["x_mm"])) ** 2 + (y - float(r["y_mm"])) ** 2) ** .5, c) for x, y, c in boxes_of[r["segment"]])
            if (d <= 1.85) != (r["drawn"] != "") and abs(d - 1.85) > .02 or r["drawn"] and r["drawn"] != letter:
                errors.append(f"found_letters.csv: wrong neighbour at {r['segment'][15:19]} {r['x_mm']} {r['y_mm']}")
        right = [sum(r["letter"] == r["drawn"] for r in found if (r["column"] != "") == known) for known in (True, False)]
        if (sum(r["column"] != "" for r in found), right[0]) != (said["answers"], said[reader]["right"]):
            errors.append(f"taught_reader_summary.json disagrees with found_letters.csv on {reader}, {um} um")
    away = said["answers_away_from_the_known_lines"]
    if (sum(r["column"] == "" for r in found), right[1]) != (away["answers"], away["matching_a_drawn_box"]):
        errors.append(f"taught_reader_summary.json disagrees with found_letters.csv away from the known lines, {um} um")
    print(f"letters found along the lines, {um} um: {said['answers']} surest answers, right {', '.join(str(said[k]['right']) for k in ('as_it_is', 'taught', 'taught_with_no_letter'))}")
phrases = rows("phrases_139.csv")
if [sum(r["reader"] == k and r["place_of_the_right_winding"] == "1" for r in phrases) for k in ("plain", "taught")] != [2, 3] or any((r["winding"] == r["best_winding"]) != (r["place_of_the_right_winding"] == "1") for r in phrases):
    errors.append("phrases_139.csv does not give two phrases before and three after")
shown = rows("phrases_139_letters.csv")
if [(r["phrase"], r["winding"]) for r in shown if r["place"] == "1"] != [(r["phrase"], r["winding"]) for p in ("ΚΑΙΠΑΝΤΑΧΩΡΙΣΠΟΝΩΝ", "ΝΟΕΡΟΝ", "ΚΑΙΤΟΚΑΤΑΦΥΣΙΝ", "ΧΩΡΙΣΠΡΟΝΟΙΑΣ", "ΑΟΡΑΤΑ") for r in phrases if r["reader"] == "plain" and r["phrase"] == p] or any(r["phrase"][int(r["place"]) - 1] != r["letter"] for r in shown):
    errors.append("phrases_139_letters.csv does not spell the phrases of phrases_139.csv")
if (len(shown), *(sum(r[k] == r["letter"] for r in shown) for k in ("plain", "taught"))) != (57, 24, 33):
    errors.append("phrases_139_letters.csv does not give 24 and 33 letters of 57")
longest = []
for c in ("10", "11", "12"):
    lines = {}
    for r in test:
        if r["column"] == c:
            lines.setdefault((int(r["line"]), r["segment"]), []).append(r)
    longest += [r for k in sorted(lines, key=lambda k: (-len(lines[k]), k))[:2] for r in lines[k]]
if (len(longest), *(sum(r[k] == r["letter"] for r in longest) for k in ("plain", "taught"))) != (83, 29, 41):
    errors.append("taught_reader.csv does not give 29 and 41 letters of 83 on the lines of before-after.png")
print(f"taught reader: {hits('plain')} -> {hits('taught')} of {len(test)} rows of columns 5 to 12; all letters, one column left out at a time: {told['one_column_left_out_all_letters_of_the_edition']['left_out']['recognised']} of {len(read)}")

# letters changed on purpose: the shares of docs/place-text.md come out of the rows
planted = json.loads((DATA / "planted_errors_summary.json").read_text(encoding="utf-8"))
for name in ("taught", "plain"):
    for kind in ("lookalike", "any"):
        want, part = planted[f"{name}, {kind}"], [r for r in rows("planted_errors.csv") if r["reader"] == name and r["kind"] == kind]
        wrong, right = ([r for r in part if r["letter_is"] == w and r["state"] == "certain"] for w in ("planted", "right"))
        share = lambda q: sum(int(r["blamed"]) for r in q) / sum(int(r["judged"]) for r in q)
        if len(wrong) != want["planted"] or abs(share(wrong) - want["found"]) > 1e-4 or any(r["written"] == r["letter"] for r in wrong) or any((float(r["times"]) >= planted["limit"][name]) != (r["blamed"] == "1") for r in wrong):
            errors.append(f"planted_errors.csv: the changed letters of {name}, {kind} do not give the numbers of the summary")
        if right and (sum(int(r["judged"]) for r in right) != want["right_judged"] or abs(share(right) - want["blamed"]) > 1e-4):
            errors.append(f"planted_errors.csv: the right letters of {name}, {kind} do not give the numbers of the summary")
june, want = rows("revised_letters.csv"), planted["june text, taught"]
if [sum(r["november"] in GREEK for r in june), sum(r["november"] in "·-" for r in june), sum(r["judged"] == "1" for r in june), sum(r["blamed"] == "1" for r in june)] != [want[k] for k in ("changed", "withdrawn", "judged", "blamed")]:
    errors.append("revised_letters.csv does not give the numbers of the summary")
small = {n: [[int(r["blamed"]) for r in rows("planted_errors_139.csv") if r["reader"] == n and (r["written"] == r["letter"]) == same] for same in (False, True)] for n in ("plain", "taught")}
if {n: [(sum(v), len(v)) for v in q] for n, q in small.items()} != {"plain": [(27, 114), (4, 57)], "taught": [(53, 114), (6, 57)]}:
    errors.append("planted_errors_139.csv does not give the numbers of docs/place-text.md")
print(f"letters changed on purpose: found {planted['plain, lookalike']['found']:.1%} by the plain reader, {planted['taught, lookalike']['found']:.1%} by the taught one; right ones blamed {planted['plain, lookalike']['blamed']:.1%} and {planted['taught, lookalike']['blamed']:.1%}")

# the page that shows the text next to the papyrus: the same letters, in the same places
text = {(e["column"], e["line"]): e["letters"] for e in json.loads((DATA / "edition_lines.json").read_text(encoding="utf-8"))}
page = json.loads((DATA.parent / "viewer/data.js").read_text(encoding="utf-8").removeprefix("window.DATA = ").rstrip().rstrip(";"))
drawn = {(r["segment"], int(r["column"]), int(r["line"]), int(r["index"])): r for r in letters}
shown = 0
for c in page["columns"]:
    for t in c["lines"]:
        if t["l"] != text[c["n"], t["n"]]:
            errors.append(f"viewer: the text of column {c['n']}, line {t['n']} is not the one of the edition")
    for v in c["views"]:
        origin = None
        for m in v["maps"]:
            if not (DATA.parent / "viewer" / m[1]).is_file():
                errors.append(f"viewer: {m[1]} is missing")
        for w in v["rows"]:
            r = drawn.get((v["segment"], c["n"], w[0], w[1]))
            if r is None or (r["x"] and [round(float(r[k])) for k in "xyz"] != w[7:10]):
                errors.append(f"viewer: column {c['n']}, line {w[0]}, letter {w[1]} is not in letters.csv")
                continue
            shown += 1
            here = [float(r[k]) / 16 - q for k, q in zip(("box_x0", "box_y0", "box_x1", "box_y1"), w[2:6])]
            origin = origin or (here[0], here[1])
            if max(abs(here[0] - origin[0]), abs(here[2] - origin[0]), abs(here[1] - origin[1]), abs(here[3] - origin[1])) > 1.01:
                errors.append(f"viewer: the box of column {c['n']}, line {w[0]}, letter {w[1]} is not where letters.csv has it")
if shown != len(drawn):
    errors.append(f"viewer: {shown} boxes, {len(drawn)} in letters.csv")

for r in rows("doubtful_lines.csv"):
    k = r["segment"], int(r["column"]), int(r["line"])
    here = {(q["segment"], *key(q)): box(q) for q in letters if (q["segment"], *key(q)[:2]) == k}
    there = {int(q["index"]): float(q["x_mm"]) for q in put if (q["segment"], *key(q)[:2]) == k and q["map_um"] == r["map_um"]}
    if any(abs((here[(*k, int(i))][0] + here[(*k, int(i))][2]) / 2 * MM - there[int(i)]) <= 1.5 for i in r["index"].split()):
        errors.append(f"doubtful_lines.csv: the letters of {k} are not 1.5 mm apart")

for e in errors[:20]:
    print("ERROR:", e)
# other scrolls: the table of docs/teach.md comes out of the rows, and so does the comparison with the scroll's own text
others, by_scroll = rows("other_scrolls.csv"), {}
for r in others:
    if r["sure"] == "1":
        by_scroll.setdefault(r["scroll"], []).append(r)
small = [r for v in by_scroll.values() if len(v) < 30 for r in v]
if (len(small), *(sum(int(r[k]) for r in small) for k in ("plain", "text_of_1667", "letters_of_others"))) != (101, 62, 67, 68):
    errors.append("other_scrolls.csv does not give 62, 67 and 68 of 101 on the small scrolls")
by_scroll = {s: v for s, v in by_scroll.items() if len(v) >= 30 and len({r["line_group"] for r in v}) >= 5}
means = [100 * sum(sum(int(r[k]) for r in v) / len(v) for v in by_scroll.values()) / len(by_scroll) for k in ("plain", "text_of_1667", "letters_of_others")]
if (len(by_scroll), sum(map(len, by_scroll.values())), *(round(v, 1) for v in means)) != (9, 1242, 72.8, 77.1, 82.6):
    errors.append("other_scrolls.csv does not give the means of docs/teach.md")
controls = json.loads((DATA / "other_scrolls_controls.json").read_text(encoding="utf-8"))
if any(abs(c - 100 * sum(int(r["text_of_1667"]) - int(r["plain"]) for r in by_scroll[s]) / len(by_scroll[s])) > .01 for s, c in zip(controls["scrolls"], controls["the lesson"])) or round(sum(controls["its usual mistakes and the frequencies alone"]) / 9, 1) != 3.1:
    errors.append("other_scrolls_controls.json disagrees with other_scrolls.csv or with docs/teach.md")
studied = [r for r in rows("taught_reader.csv") if r["left_out"]]
if (len(studied), *(sum(r[k] == r["letter"] for r in studied) for k in ("plain", "other_scrolls", "left_out"))) != (1627, 781, 865, 938):
    errors.append("taught_reader.csv does not give 781, 865 and 938 of 1,627")
print(f"nine other scrolls, mean: {means[0]:.1f}% -> {means[1]:.1f}% after the text of PHerc. 1667; this scroll: 781 -> 865 after letters of others, 938 after its own text, of {len(studied)}")
# the stronger reader: the shares of the pages come out of the counts
strong = json.loads((DATA / "stronger_reader.json").read_text(encoding="utf-8"))
part, check = strong["columns 5-12, lesson from columns 13-21"], strong["check of a reading, even columns"]
if (part["shown_where"]["letters"], part["by_itself"]["as_it_is"]["letters_read"]) != (len(test), sum(1 for k in read if 5 <= int(k[0]) <= 12)):
    errors.append("stronger_reader.json counts other letters than the edition in columns 5 to 12")
if [round(100 * check[k]["found"] / check[k]["wrong"]) for k in ("letterclass_taught", "as_it_is", "after_the_lesson")] != [55, 64, 72] or any(check[k]["wrong"] != 670 or check[k]["right"] != 12900 for k in ("as_it_is", "after_the_lesson")):
    errors.append("stronger_reader.json: the check of a reading does not give 55, 64 and 72%")
found = {}
for r in rows("tuned_reader.csv"):
    found.setdefault(r["studied"], []).append(r)
count = {k: (len(v), sum(r["right"] == "1" for r in v)) for k, v in found.items()}
if count != {"as_it_is": (1149, 671), "text_of_13_21": (333, 162), "text_of_13_21_again": (333, 167), "its_own_names": (324, 124), "names_shuffled": (231, 32), "text_of_other_columns": (1303, 865)}:
    errors.append("tuned_reader.csv does not give the table of docs/teach.md")
if (sum(int(r["column"]) <= 12 for r in found["as_it_is"]), sum(r["right"] == "1" for r in found["as_it_is"] if int(r["column"]) <= 12)) != (272, 119):
    errors.append("tuned_reader.csv does not give 119 of 272 answers in columns 5 to 12 for the network as it is")
letters_of = {(str(e["column"]), str(e["line"]), str(i)): c for e in json.loads((DATA / "edition_lines.json").read_text(encoding="utf-8")) for i, c in enumerate(e["letters"])}
if any(r["right"] == "1" and letters_of.get((r["column"], r["line"], r["index"])) != r["answer"] for v in found.values() for r in v):
    errors.append("tuned_reader.csv: an answer marked as right is not the letter of the edition")
print(f"its whole network, by itself, after studying the text: {count['as_it_is'][1]} -> {count['text_of_other_columns'][1]} of {len(read)} letters, every column left out of its lesson")
print(f"a stronger reader, before and after the lesson: {part['shown_where']['as_it_is']} -> {part['shown_where']['after_the_lesson']} of {len(test)}; wrong letters found {check['as_it_is']['found']} -> {check['after_the_lesson']['found']} of 670")
print("OK: no errors." if not errors else f"{len(errors)} errors.")
sys.exit(1 if errors else 0)
