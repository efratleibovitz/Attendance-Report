from .parser_a import ParserA
from .parser_b import ParserB

class ParserFactory:
    @staticmethod
    def get_parser(raw_text: str):
        # Type_A = גליליון (מכיל "125%" או "מקום")
        # Type_B = הנשר (מכיל "הנשר" או "כרטיס עובד")
        if "125%" in raw_text or "מקום" in raw_text:
            return ParserA()
        elif "הנשר" in raw_text or "כרטיס עובד" in raw_text or "מחיר לשעה" in raw_text:
            return ParserB()
        else:
            # fallback — ננסה ParserA
            return ParserA()
