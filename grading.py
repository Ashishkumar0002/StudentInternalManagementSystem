"""One consistent weighted percentage for unequal mark maxima."""

def weighted_percentage(marks):
    rows = list(marks)
    maximum = sum(row.total_marks for row in rows)
    return sum(row.marks for row in rows) / maximum * 100 if maximum > 0 else 0
