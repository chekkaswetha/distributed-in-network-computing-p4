import os
import re


def read_p4_file(p4_file):
    with open(p4_file, 'r') as f:
        return f.readlines()


def detect_tables(lines):
    tables = {}
    current_table = None
    buffer = []

    for line in lines:
        if "table" in line:
            if current_table:
                tables[current_table] = buffer
                buffer = []
            current_table = line.split()[1]
        if current_table:
            buffer.append(line)

    if current_table:
        tables[current_table] = buffer

    return tables


def detect_apply_sequence(lines):
    apply_tables = []

    apply_block = False

    for line in lines:
        if "apply" in line and "{" in line:
            apply_block = True
            continue

        if apply_block:
            if "}" in line:
                break

            match = re.search(r'(\w+)\.apply', line)
            if match:
                apply_tables.append(match.group(1))

    return apply_tables


def create_slices(tables, apply_order, output_dir):

    if not os.path.exists(output_dir):
        os.makedirs(output_dir)

    slices = []

    for idx, table_name in enumerate(apply_order):

        if table_name in tables:
            slice_file = os.path.join(output_dir, f"E{idx}_control.p4")

            with open(slice_file, "w") as f:
                f.writelines(tables[table_name])

            slices.append(slice_file)

    return slices


def automatic_slice(p4_file, output_dir):

    print("Reading P4 file...")
    lines = read_p4_file(p4_file)

    print("Detecting tables...")
    tables = detect_tables(lines)

    print("Tables found:", list(tables.keys()))

    print("Detecting apply order...")
    apply_order = detect_apply_sequence(lines)

    print("Apply sequence:", apply_order)

    print("Generating slices...")
    slices = create_slices(tables, apply_order, output_dir)

    print("Slices created:")
    for s in slices:
        print(s)

    return slices


if __name__ == "__main__":

    p4_file = "../../sample/Planter_DT/DT_performance_Iris.p4"
    output_dir = "../../temp/P4"

    automatic_slice(p4_file, output_dir)
