class TransformationError(Exception):
    """נזרקת כשוולידציה על שורה מומרת נכשלת."""
    pass


class ParseError(Exception):
    """נזרקת כשפרסור הטקסט נכשל."""
    pass


class ClassificationError(Exception):
    """נזרקת כשלא ניתן לסווג את סוג הדוח."""
    pass
